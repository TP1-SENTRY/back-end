import cv2
import asyncio
import base64
import os
import uuid
import traceback
import time
from fastapi import WebSocket
from ultralytics import YOLO
from datetime import datetime, timedelta

from app.core.database import SessionLocal
from app.reports.application.services import ReportService
from app.notifications.application.services import NotificationService
from app.notifications.infrastructure.schemas import NotificationCreateSchema
from app.metrics.service import metrics_service

# Model path for weapon detection (YOLOv8 sentry.pt)
MODEL_PATH = r"app/cameras/model/sentry.pt"

model = None

# Populated at model load time from model.names.
# When non-empty, every class detected by the model is considered a weapon
# (because the new model was trained exclusively on weapons).
_model_classes: set = set()
_model_is_weapon_specific: bool = False

# Load a face detector to suppress false positives where the model fires on faces
try:
    haarcascade_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
    if not haarcascade_dir:
        raise AttributeError("cv2.data.haarcascades not available")
    FACE_CASCADE = cv2.CascadeClassifier(haarcascade_dir + 'haarcascade_frontalface_default.xml')
    if FACE_CASCADE.empty():
        FACE_CASCADE = None
        print('⚠️ Warning: failed to load Haar cascade for face detection')
    else:
        print('✔ Face cascade loaded for face-suppression of detections')
except Exception as e:
    FACE_CASCADE = None
    print('⚠️ Exception loading face cascade:', e)

def _init_model_classes(m) -> None:
    """Read class names from the loaded model and decide if it's weapon-specific."""
    global _model_classes, _model_is_weapon_specific
    try:
        raw = getattr(m, 'names', None)
        if isinstance(raw, dict):
            names = {v.lower() for v in raw.values()}
        elif isinstance(raw, (list, tuple)):
            names = {n.lower() for n in raw}
        else:
            names = set()

        _model_classes = names

        # If the model has more than 1 class and none of them is 'person' or generic
        # objects (car, cat, …) it's a weapon-specific model — all detections are weapons.
        generic = {'person', 'car', 'cat', 'dog', 'chair', 'bottle', 'truck'}
        _model_is_weapon_specific = bool(names) and not (names & generic)

        print(f"✔ Clases del modelo ({len(names)}): {sorted(names)}")
        print(f"✔ Modelo específico de armas: {_model_is_weapon_specific}")
    except Exception as e:
        print(f"⚠️ No se pudieron leer las clases del modelo: {e}")


def get_model():
    """Lazily load the YOLO model. Returns the model or None on failure."""
    global model
    if model is not None:
        return model

    try:
        print("🚀 Cargando modelo YOLO...")
        if not os.path.exists(MODEL_PATH):
            print(f"⚠ Modelo no encontrado en {MODEL_PATH}.")
            return None
        print(f"📂 USANDO MODELO: {os.path.abspath(MODEL_PATH)}")
        m = YOLO(MODEL_PATH)
        model = m
        _init_model_classes(m)
        return model
    except Exception as e:
        print("❌ Error cargando el modelo YOLO:", e)
        return None

# Inference threshold — model runs on everything above this.
CONF_THRESHOLD = 0.25

# Alert threshold — only trigger reports/notifications above this.
# Lowered from 0.58 to 0.35 to detect weapons earlier while keeping false positives low.
WEAPON_MIN_CONF = 0.35

# Fallback label set for the original SentryNetQ1 model.
# When the new weapon-specific model is loaded, _model_is_weapon_specific=True
# and ALL detections above WEAPON_MIN_CONF are treated as weapons.
_FALLBACK_WEAPON_LABELS = frozenset({
    'handgun', 'rifle', 'shotgun', 'launcher', 'knife',
    'gun', 'pistol', 'weapon', 'firearm',
    'revolver', 'sniper', 'machine_gun', 'submachine_gun', 'smg',
    'grenade', 'sword', 'blade', 'ak47', 'ak-47', 'ar15',
    'pistols', 'grenades', 'arms',
})

# Display-friendly Spanish names for every possible label the model may return.
# Fallback: canon.replace('_', ' ').title()
DISPLAY_NAMES = {
    # Pistolas / handguns
    'handgun': 'Pistola',
    'pistol': 'Pistola',
    'gun': 'Arma de fuego',
    'firearm': 'Arma de fuego',
    'revolver': 'Revólver',
    'glock': 'Pistola Glock',
    'beretta': 'Beretta',
    'usp': 'Pistola USP',
    'p250': 'Pistola P250',
    # Rifles / assault rifles
    'rifle': 'Rifle',
    'assault_rifle': 'Rifle de asalto',
    'assault rifle': 'Rifle de asalto',
    'ak47': 'AK-47',
    'ak-47': 'AK-47',
    'ak': 'AK-47',
    'ar15': 'AR-15',
    'ar-15': 'AR-15',
    'm4': 'M4',
    'm4a1': 'M4A1',
    'm4a1-s': 'M4A1-S',
    'galil': 'Galil',
    'famas': 'FAMAS',
    'carbine': 'Carabina',
    # Escopetas
    'shotgun': 'Escopeta',
    # Francotiradores
    'sniper': 'Rifle francotirador',
    'sniper_rifle': 'Rifle francotirador',
    'awp': 'AWP (Francotirador)',
    'ssg08': 'SSG 08',
    # Subametralladoras
    'submachine_gun': 'Subametralladora',
    'smg': 'Subametralladora',
    'mp5': 'MP5',
    'mp9': 'MP9',
    'mac10': 'MAC-10',
    'p90': 'P90',
    'uzi': 'Uzi',
    # Ametralladoras
    'machine_gun': 'Ametralladora',
    'machinegun': 'Ametralladora',
    # Lanzadores
    'launcher': 'Lanzador',
    'rocket_launcher': 'Lanzacohetes',
    'rpg': 'RPG',
    # Armas blancas
    'knife': 'Cuchillo',
    'blade': 'Arma blanca',
    'sword': 'Espada',
    'machete': 'Machete',
    'dagger': 'Daga',
    # Explosivos
    'grenade': 'Granada',
    # Genérico
    'weapon': 'Arma detectada',
    'gun': 'Arma de fuego',
    'pistols': 'Pistola',
    'grenades': 'Granada',
    'arms': 'Arma',
    'explosive': 'Explosivo',
}


def _is_weapon_detection(label: str, score: float) -> bool:
    """Return True if this detection should trigger a weapon alert."""
    if score < WEAPON_MIN_CONF:
        return False
    if _model_is_weapon_specific:
        # New model only detects weapons — every detection above threshold counts.
        return True
    return label.lower() in _FALLBACK_WEAPON_LABELS


def canonical_label(name: str) -> str:
    """Return the label as-is (lowercased). No remapping for the new model."""
    return (name or '').lower()


def _bbox_overlap(a, b):
    """Return intersection area / area(a). a and b are [x1,y1,x2,y2]"""
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    a_area = max(0.0, (ax2 - ax1)) * max(0.0, (ay2 - ay1))
    if a_area <= 0:
        return 0.0
    return inter / a_area
# Throttle alerts per camera (seconds)
ALERT_THROTTLE_SECONDS = 30
# In-memory last alert times per camera IP
_last_alert_time = {}


async def detection_stream(websocket: WebSocket, camera_ip: str):
    """
    WebSocket oficial para detección en tiempo real.
    Flutter se conecta así:

    ws://TU-PC:8000/ws/detect?camera_ip=192.168.X.X
    """

    await websocket.accept()

    # Soporte para distintos tipos de fuentes:
    # - URL completa (http://..., https://...)
    # - ip:port (e.g. 192.168.1.10:8080)
    # - ip simple (e.g. 192.168.1.10) -> asume :8080/video
    # - índice de cámara local ("0", "1", ...) o la palabra "local" -> usa la cámara del equipo
    cap = None
    try:
        if camera_ip is None:
            camera_ip = ''

        if camera_ip.startswith("http://") or camera_ip.startswith("https://"):
            source = camera_ip
            print(f"📡 Cámara conectada (URL) → {source}")
            cap = cv2.VideoCapture(source)
        elif camera_ip.isdigit() or camera_ip.lower() == 'local':
            # abrir cámara local por índice
            idx = int(camera_ip) if camera_ip.isdigit() else 0
            print(f"📡 Usando cámara local index {idx}")
            cap = cv2.VideoCapture(idx)
        else:
            # tratar como ip o ip:port
            if ":" in camera_ip:
                source = f"http://{camera_ip}/video"
            else:
                source = f"http://{camera_ip}:8080/video"
            print(f"📡 Cámara conectada (IP) → {source}")
            cap = cv2.VideoCapture(source)

        # Add timeout for network cameras to prevent indefinite hangs
        if cap is not None:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize buffer to reduce lag
            cap.set(cv2.CAP_PROP_FPS, 30)

    except Exception as e:
        print("❌ Error creando VideoCapture:", e)
        cap = None

    if cap is None or not cap.isOpened():
        await websocket.send_json({"error": "Cannot open camera"})
        await websocket.close()
        return

    try:
        # Try to load model once when websocket starts
        _m = get_model()
        if _m is None:
            print("⚠ YOLO model not available — detection disabled for this WS connection.")

        frame_count = 0
        consecutive_failures = 0
        max_consecutive_failures = 50  # Allow 50 consecutive failures (~1.5s at 30ms/attempt) before giving up

        while True:

            ret, frame = cap.read()
            if not ret:
                consecutive_failures += 1
                backoff = min(0.5, 0.03 * consecutive_failures)  # Exponential backoff: 30ms → 500ms max
                print(f"⚠ No se pudo leer frame (attempt {consecutive_failures}/{max_consecutive_failures}, wait {backoff:.3f}s)")
                if consecutive_failures >= max_consecutive_failures:
                    print("❌ Camera source exhausted — closing connection")
                    break
                await asyncio.sleep(backoff)
                continue

            consecutive_failures = 0  # Reset on successful read
            detections = []
            inference_latency_ms = 0
            # 🔥 Ejecutar YOLO (rápido y preciso) si está disponible
            if _m is not None:
                try:
                    # ultralytics may expect RGB arrays; convert from BGR
                    try:
                        img_for_model = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    except Exception:
                        img_for_model = frame

                    # Measure inference time
                    inference_start = time.time()
                    results = _m(img_for_model, imgsz=640, conf=CONF_THRESHOLD)[0]
                    inference_latency_ms = (time.time() - inference_start) * 1000
                    
                    for box in results.boxes:
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        # guard for names
                        name = _m.names[cls] if hasattr(_m, 'names') and cls in _m.names else str(cls)
                        canon = canonical_label(str(name))
                        is_weapon = _is_weapon_detection(canon, conf)
                        display = DISPLAY_NAMES.get(canon, canon.replace('_', ' ').title())
                        detections.append({
                            "bbox": [x1, y1, x2, y2],
                            "class": name,
                            "label": canon,
                            "display_name": display,
                            "score": round(conf, 3),
                            "is_weapon": is_weapon,
                        })
                except Exception as e:
                    print("❌ Error during model inference:", e)
                    # disable model for this session to avoid repeated errors
                    _m = None

            # Debug logging: every 20 frames, print detection summary to help debugging
            frame_count += 1
            if frame_count % 20 == 0:
                try:
                    print(f"[detection_ws] frame={frame_count} detections={len(detections)}")
                    if detections:
                        for d in detections:
                            print(f" - class={d.get('class')} score={d.get('score')}")
                except Exception:
                    pass
            
            # Record inference metrics
            try:
                confidence_scores = [d.get('score', 0) for d in detections]
                estimated_fps = 1000 / max(inference_latency_ms, 1)  # Rough FPS estimate
                metrics_service.record_inference(
                    latency_ms=inference_latency_ms,
                    fps=estimated_fps,
                    detections_count=len(detections),
                    confidence_scores=confidence_scores
                )
            except Exception as e:
                print(f"Warning recording inference metrics: {e}")

            # Convertimos frame a JPG -> Base64
            _, jpeg = cv2.imencode(".jpg", frame)
            frame_bytes = jpeg.tobytes()
            frame64 = base64.b64encode(frame_bytes).decode()

            # Save a periodic sample frame (every 50 frames) for debugging so you can inspect what model sees
            try:
                if frame_count % 50 == 0:
                    sample_dir = os.path.join(os.getcwd(), 'uploads', 'samples')
                    os.makedirs(sample_dir, exist_ok=True)
                    sample_name = f"sample_frame_{camera_ip.replace(':','_').replace('.', '_')}_{frame_count}.jpg"
                    sample_path = os.path.join(sample_dir, sample_name)
                    with open(sample_path, 'wb') as sf:
                        sf.write(frame_bytes)
                    print(f"[detection_ws] Saved sample frame to {sample_path}")
            except Exception as e:
                print("Warning saving sample frame:", e)

            # Face-suppression: if we can detect faces, drop weapon detections that overlap faces
            if FACE_CASCADE is not None and len(detections) > 0:
                try:
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
                    face_bboxes = []
                    for (fx, fy, fwf, fhf) in faces:
                        face_bboxes.append([float(fx), float(fy), float(fx + fwf), float(fy + fhf)])
                    # filter out detections that overlap a face by >30%
                    filtered = []
                    for d in detections:
                        try:
                            bb = list(map(float, d.get('bbox', [0,0,0,0])))
                            overlap = 0.0
                            for fb in face_bboxes:
                                overlap = max(overlap, _bbox_overlap(bb, fb))
                            if overlap < 0.30:
                                filtered.append(d)
                        except Exception:
                            filtered.append(d)
                    detections = filtered
                except Exception as e:
                    # don't fail on face detection errors
                    print('Warning: face suppression failed:', e)

            # 🚀 Enviamos al cliente Flutter
            # include frame dimensions so clients can correctly scale boxes
            fh, fw = frame.shape[0], frame.shape[1]
            await websocket.send_json({
                "timestamp": datetime.utcnow().isoformat(),
                "frame": frame64,
                "frame_width": fw,
                "frame_height": fh,
                "detections": detections
            })

            # Weapon alert — uses is_weapon flag set at detection time
            detected_weapon = None
            detected_weapon_display = None
            for d in detections:
                if d.get('is_weapon'):
                    detected_weapon = d.get('label', 'weapon')
                    detected_weapon_display = d.get('display_name', detected_weapon)
                    break

            if detected_weapon:
                now = datetime.utcnow()
                last = _last_alert_time.get(camera_ip)
                if last is None or (now - last) > timedelta(seconds=ALERT_THROTTLE_SECONDS):
                    _last_alert_time[camera_ip] = now
                    alert_start = time.time()
                    # save frame to uploads folder
                    uploads_dir = os.path.join(os.getcwd(), "uploads")
                    os.makedirs(uploads_dir, exist_ok=True)
                    filename = f"cam_{camera_ip.replace('.', '_')}_{uuid.uuid4().hex}.jpg"
                    filepath = os.path.join(uploads_dir, filename)
                    with open(filepath, "wb") as f:
                        f.write(frame_bytes)
                    file_url = f"/uploads/static/{filename}"

                    print(f"[detection_ws] Detected weapon='{detected_weapon}' -> saved frame {filepath}")

                    # create DB entries (report and notification)
                    persisted = False
                    db = None
                    try:
                        db = SessionLocal()
                        report_service = ReportService(db)
                        notif_service = NotificationService(db)

                        # create a basic report
                        from app.reports.domain.entities import Report

                        title_str = f"Arma detectada: {detected_weapon_display}"
                        body_str = f"{detected_weapon_display} detectada por cámara {camera_ip}"

                        report = Report(
                            id=None,
                            title=title_str,
                            description=body_str,
                            weapon_type=detected_weapon,
                            status="PENDING",
                            timestamp=now.isoformat(),
                            location=f"Camera {camera_ip}",
                            latitude=None,
                            longitude=None,
                            image_url=file_url,
                            reported_by="system",
                            assigned_to=None,
                        )
                        db_report = report_service.create_report(report)
                        persisted = True

                        notif_payload = NotificationCreateSchema(
                            report_id=str(db_report.id),
                            source_type="camera",
                            source_id=camera_ip,
                            title=title_str,
                            body=body_str,
                            weapon_type=detected_weapon,
                            latitude=None,
                            longitude=None,
                        )

                        notif_service.create_notification(notif_payload)
                        try:
                            notif_service.send_topic_notification(
                                "admins", title_str, body_str,
                                data={"report_id": str(db_report.id)},
                            )
                        except Exception as e:
                            print("Warning: failed to send FCM notification:", e)

                    except Exception as e:
                        try:
                            if db is not None:
                                db.rollback()
                        except Exception:
                            pass
                        print("Error creating report/notification:", e)
                        traceback.print_exc()
                    finally:
                        try:
                            if db is not None:
                                db.close()
                        except Exception:
                            pass

                    alert_latency_ms = (time.time() - alert_start) * 1000
                    
                    # Record detection metrics
                    try:
                        weapon_score = next((d.get('score', 0) for d in detections if d.get('label') == detected_weapon), 0)
                        metrics_service.record_detection(
                            weapon_detected=True,
                            weapon_type=detected_weapon,
                            confidence=weapon_score,
                            persisted=persisted,
                            alert_latency_ms=alert_latency_ms,
                        )
                    except Exception as e:
                        print(f"Warning recording detection metrics: {e}")

            # 🔥 ritmo real-time (20–25 fps)
            await asyncio.sleep(0.02)

    except Exception as e:
        print("❌ Error en WebSocket:", e)

    finally:
        if cap is not None:
            cap.release()
        await websocket.close()
        print(f"🔌 WS cerrado para cámara {camera_ip}")

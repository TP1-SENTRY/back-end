import cv2
import asyncio
import base64
import os
import uuid
import traceback
import time
import urllib.request
from fastapi import WebSocket
from ultralytics import YOLO
from datetime import datetime, timedelta

from app.core.database import SessionLocal
from app.core.config import Settings
from app.utils.s3 import upload_file as s3_upload
from app.reports.application.services import ReportService
from app.notifications.application.services import NotificationService
from app.notifications.infrastructure.schemas import NotificationCreateSchema
from app.metrics.service import metrics_service

settings = Settings()

# Model path for weapon detection (YOLOv8 best1.pt)
MODEL_PATH = r"app/cameras/model/best1.pt"
# Optional: set MODEL_URL env var in Railway/Docker to auto-download the model on startup
MODEL_URL = os.environ.get("MODEL_URL", "")

model = None


def _download_model_if_needed() -> bool:
    """Download model from MODEL_URL if file not found locally. Returns True if model is available."""
    if os.path.exists(MODEL_PATH):
        return True
    if not MODEL_URL:
        print(f"⚠ Model not found at {MODEL_PATH} and MODEL_URL is not set.")
        print("  Set MODEL_URL env var to download the model automatically (e.g. from HuggingFace).")
        return False
    print(f"⬇️  Downloading model from {MODEL_URL} → {MODEL_PATH} ...")
    try:
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        size_mb = os.path.getsize(MODEL_PATH) / 1024 / 1024
        print(f"✔ Model downloaded successfully ({size_mb:.1f} MB)")
        return True
    except Exception as e:
        print(f"❌ Failed to download model: {e}")
        return False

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

def get_model():
    """Lazily load the YOLO model. Returns the model or None on failure."""
    global model
    if model is not None:
        return model

    try:
        print("🚀 Cargando modelo YOLOv8...")
        if not _download_model_if_needed():
            return None
        print(f"📂 USANDO MODELO: {os.path.abspath(MODEL_PATH)}")
        m = YOLO(MODEL_PATH)
        model = m
        try:
            names = getattr(m, 'names', None)
            print(f"✔ Modelo cargado exitosamente. Path: {os.path.abspath(MODEL_PATH)} | Clases: {names}")
        except Exception:
            print(f"✔ Modelo cargado exitosamente. Path: {os.path.abspath(MODEL_PATH)}")
        return model
    except Exception as e:
        print("❌ Error cargando el modelo YOLO:", e)
        print("Revisa https://docs.ultralytics.com/quickstart/#ultralytics-settings para configuración y dependencias.")
        return None

CONF_THRESHOLD = 0.35
WEAPON_MIN_CONF = 0.45
MIN_BBOX_AREA_RATIO = 0.002
MAX_BBOX_AREA_RATIO = 0.85

# Canonical weapon labels that trigger alerts
WEAPON_KEYWORDS = ["gun", "knife"]

# Map model class names (lowercased) → canonical label used by the app
LABEL_MAP = {
    'gun': 'gun',
    'pistol': 'gun',
    'pistola': 'gun',
    'rifle': 'gun',
    'shotgun': 'gun',   # model class Shotgun → gun type
    'grenade': 'gun',   # model class Grenade → gun type
    'ak': 'gun',
    'glock': 'gun',
    'weapon': 'gun',
    'revolver': 'gun',
    'knife': 'knife',
    'cuchillo': 'knife',
    'blade': 'knife',
}


def canonical_label(name: str) -> str:
    """Return canonical label ('gun'|'knife' or original lowercased)"""
    if not name:
        return name
    n = name.lower()
    return LABEL_MAP.get(n, n)


def _bbox_overlap(a, b):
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


def _filter_by_bbox_size(detections: list, frame_w: int, frame_h: int) -> list:
    frame_area = frame_w * frame_h
    if frame_area <= 0:
        return detections
    filtered = []
    for d in detections:
        try:
            x1, y1, x2, y2 = d.get('bbox', [0, 0, 0, 0])
            bbox_area = max(0, x2 - x1) * max(0, y2 - y1)
            ratio = bbox_area / frame_area
            if MIN_BBOX_AREA_RATIO <= ratio <= MAX_BBOX_AREA_RATIO:
                filtered.append(d)
        except Exception:
            filtered.append(d)
    return filtered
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

        while True:

            ret, frame = cap.read()
            if not ret:
                print("⚠ No se pudo leer frame")
                await asyncio.sleep(0.03)
                continue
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
                    results = _m(img_for_model, imgsz=480, conf=CONF_THRESHOLD)[0]
                    inference_latency_ms = (time.time() - inference_start) * 1000
                    
                    for box in results.boxes:
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        # guard for names
                        name = _m.names[cls] if hasattr(_m, 'names') and cls in _m.names else str(cls)
                        canon = canonical_label(str(name))
                        detections.append({
                            "bbox": [x1, y1, x2, y2],
                            "class": name,
                            "label": canon,
                            "score": round(conf, 3)
                        })
                except Exception as e:
                    print("❌ Error during model inference:", e)
                    # disable model for this session to avoid repeated errors
                    _m = None

            fh_pre, fw_pre = frame.shape[0], frame.shape[1]
            detections = _filter_by_bbox_size(detections, fw_pre, fh_pre)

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
                    sample_name = f"sample_frame_{camera_ip.replace(':','_').replace('.', '_')}_{frame_count}.jpg"
                    if settings.use_s3:
                        s3_upload(f"samples/{sample_name}", frame_bytes, "image/jpeg")
                    else:
                        sample_dir = os.path.join(os.getcwd(), 'uploads', 'samples')
                        os.makedirs(sample_dir, exist_ok=True)
                        sample_path = os.path.join(sample_dir, sample_name)
                        with open(sample_path, 'wb') as sf:
                            sf.write(frame_bytes)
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

            # Si detectamos un arma (revisando etiqueta canónica y score) -> generar reporte y notificación (throttled)
            detected_weapon = None
            for d in detections:
                lab = (d.get('label') or '').lower()
                score = float(d.get('score') or 0)
                # consider both 'gun' and 'knife' as report-worthy (require min confidence)
                if lab in ['gun', 'knife'] and score >= WEAPON_MIN_CONF:
                    detected_weapon = lab
                    break

            if detected_weapon:
                now = datetime.utcnow()
                last = _last_alert_time.get(camera_ip)
                if last is None or (now - last) > timedelta(seconds=ALERT_THROTTLE_SECONDS):
                    _last_alert_time[camera_ip] = now
                    alert_start = time.time()
                    # Draw bounding boxes on a copy of the frame so the report image clearly shows the weapon
                    frame_annotated = frame.copy()
                    for d in detections:
                        if (d.get('label') or '').lower() in WEAPON_KEYWORDS:
                            try:
                                x1, y1, x2, y2 = [int(v) for v in d.get('bbox', [0, 0, 0, 0])]
                                cv2.rectangle(frame_annotated, (x1, y1), (x2, y2), (0, 0, 255), 2)
                                lbl_text = f"{d.get('class', 'weapon')} {d.get('score', 0):.2f}"
                                cv2.putText(frame_annotated, lbl_text, (x1, max(y1 - 8, 16)),
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
                            except Exception:
                                pass
                    _, ann_jpeg = cv2.imencode(".jpg", frame_annotated)
                    annotated_bytes = ann_jpeg.tobytes()
                    # save annotated frame to S3 or local uploads folder
                    filename = f"cam_{camera_ip.replace('.', '_')}_{uuid.uuid4().hex}.jpg"
                    if settings.use_s3:
                        s3_key = f"detections/{filename}"
                        public_url = s3_upload(s3_key, annotated_bytes, "image/jpeg")
                        file_url = public_url or f"/uploads/static/{filename}"
                    else:
                        uploads_dir = os.path.join(os.getcwd(), "uploads")
                        os.makedirs(uploads_dir, exist_ok=True)
                        filepath = os.path.join(uploads_dir, filename)
                        with open(filepath, "wb") as f:
                            f.write(annotated_bytes)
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

                        report = Report(
                            id=None,
                            title=f"Weapon detected: {detected_weapon}",
                            description=f"Detected {detected_weapon} on camera {camera_ip}",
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
                        persisted = True  # Successfully persisted

                        # create notification DB record
                        notif_payload = NotificationCreateSchema(
                            report_id=str(db_report.id),
                            source_type="camera",
                            source_id=camera_ip,
                            title=f"Weapon detected: {detected_weapon}",
                            body=f"{detected_weapon} detected by camera {camera_ip}",
                            weapon_type=detected_weapon,
                            latitude=None,
                            longitude=None,
                        )

                        notif_service.create_notification(notif_payload)
                        # try sending FCM topic notification to 'admins'
                        try:
                            notif_service.send_topic_notification("admins", f"Weapon detected: {detected_weapon}", f"{detected_weapon} detected by camera {camera_ip}", data={"report_id": str(db_report.id)})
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

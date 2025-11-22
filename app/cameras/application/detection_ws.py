import cv2
import asyncio
import base64
import os
import uuid
from fastapi import WebSocket
from ultralytics import YOLO
from datetime import datetime, timedelta

from app.core.database import SessionLocal
from app.reports.application.services import ReportService
from app.notifications.application.services import NotificationService

MODEL_PATH = r"app/cameras/model/best.pt"

model = None

def get_model():
    """Lazily load the YOLO model. Returns the model or None on failure."""
    global model
    if model is not None:
        return model

    try:
        print("🚀 Cargando modelo YOLOv8...")
        if not os.path.exists(MODEL_PATH):
            print(f"⚠ Modelo no encontrado en {MODEL_PATH}. Coloca tu archivo 'best.pt' en app/cameras/model/")
            return None
        m = YOLO(MODEL_PATH)
        model = m
        try:
            names = getattr(m, 'names', None)
            print("✔ Modelo cargado exitosamente. Clases:", names)
        except Exception:
            print("✔ Modelo cargado exitosamente.")
        return model
    except Exception as e:
        print("❌ Error cargando el modelo YOLO:", e)
        print("Revisa https://docs.ultralytics.com/quickstart/#ultralytics-settings para configuración y dependencias.")
        return None

# Simple keyword matcher for weapon classes; tweak to your model labels
# Confidence threshold used for inference (lower for debugging, raise for production)
CONF_THRESHOLD = 0.15

# Simple keyword matcher for weapon classes; tweak to your model labels
# Added English + common Spanish labels for robustness during testing
WEAPON_KEYWORDS = [
    "gun", "pistol", "rifle", "ak", "glock", "weapon", "knife",
    "pistola", "rifle", "arma", "cuchillo", "revolver",
]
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

    if not cap.isOpened():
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
            # 🔥 Ejecutar YOLO (rápido y preciso) si está disponible
            if _m is not None:
                try:
                    # ultralytics may expect RGB arrays; convert from BGR
                    try:
                        img_for_model = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    except Exception:
                        img_for_model = frame

                    results = _m(img_for_model, imgsz=480, conf=CONF_THRESHOLD)[0]
                    for box in results.boxes:
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        # guard for names
                        name = _m.names[cls] if hasattr(_m, 'names') and cls in _m.names else str(cls)
                        detections.append({
                            "bbox": [x1, y1, x2, y2],
                            "class": name,
                            "score": round(conf, 3)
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

            # 🚀 Enviamos al cliente Flutter
            await websocket.send_json({
                "timestamp": datetime.utcnow().isoformat(),
                "frame": frame64,
                "detections": detections
            })

            # Si detectamos un arma -> generar reporte y notificación (throttled)
            detected_weapon = None
            for d in detections:
                cls = d.get("class", "").lower()
                if any(k in cls for k in WEAPON_KEYWORDS):
                    detected_weapon = cls
                    break

            if detected_weapon:
                now = datetime.utcnow()
                last = _last_alert_time.get(camera_ip)
                if last is None or (now - last) > timedelta(seconds=ALERT_THROTTLE_SECONDS):
                    _last_alert_time[camera_ip] = now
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

                        # create notification DB record
                        notif_payload = type("P", (), {})()
                        # create a simple object with attributes expected by schema
                        setattr(notif_payload, "report_id", db_report.id)
                        setattr(notif_payload, "source_type", "camera")
                        setattr(notif_payload, "source_id", camera_ip)
                        setattr(notif_payload, "title", f"Weapon detected: {detected_weapon}")
                        setattr(notif_payload, "body", f"{detected_weapon} detected by camera {camera_ip}")
                        setattr(notif_payload, "weapon_type", detected_weapon)
                        setattr(notif_payload, "latitude", None)
                        setattr(notif_payload, "longitude", None)

                        notif_service.create_notification(notif_payload)
                        # try sending FCM topic notification to 'admins'
                        try:
                            notif_service.send_topic_notification("admins", f"Weapon detected: {detected_weapon}", f"{detected_weapon} detected by camera {camera_ip}", data={"report_id": str(db_report.id)})
                        except Exception as e:
                            print("Warning: failed to send FCM notification:", e)

                    except Exception as e:
                        print("Error creating report/notification:", e)
                    finally:
                        try:
                            db.close()
                        except Exception:
                            pass

            # 🔥 ritmo real-time (20–25 fps)
            await asyncio.sleep(0.02)

    except Exception as e:
        print("❌ Error en WebSocket:", e)

    finally:
        cap.release()
        await websocket.close()
        print(f"🔌 WS cerrado para cámara {camera_ip}")

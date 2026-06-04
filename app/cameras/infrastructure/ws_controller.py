from fastapi import APIRouter, WebSocket, Query, Body, HTTPException, status
from pydantic import BaseModel
import base64
import cv2
import numpy as np
import os
import uuid
from datetime import datetime, timedelta

from app.cameras.application.detection_ws import (
    detection_stream, get_model, CONF_THRESHOLD, canonical_label,
    WEAPON_MIN_CONF, DISPLAY_NAMES, _is_weapon_detection,
    FACE_CASCADE, _bbox_overlap,
)
from app.core.database import SessionLocal
from app.reports.application.services import ReportService
from app.notifications.application.services import NotificationService


class FramePayload(BaseModel):
    frame: str
    camera_id: str | None = None


router = APIRouter()

@router.websocket("/ws/detect")
async def ws_detect(websocket: WebSocket, camera_ip: str = Query(...)):
    """
    Endpoint oficial WebSocket:
    ws://<SERVER-IP>:8000/ws/detect?camera_ip=192.168.0.X
    """
    await detection_stream(websocket, camera_ip)


@router.post('/detect-frame')
async def detect_frame(payload: FramePayload = Body(...)):
    """Accept a single base64-encoded JPEG frame (from client camera) and run detection.

    Request JSON: { "frame": "<base64-jpg>", "camera_id": "optional-id" }
    Response: { frame_width, frame_height, detections: [ {bbox:[x1,y1,x2,y2], class, score}, ... ] }
    """
    try:
        data = payload.frame
        b = base64.b64decode(data)
        arr = np.frombuffer(b, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid image')

        # run model if available
        m = get_model()
        detections = []
        if m is not None:
            try:
                img_for_model = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            except Exception:
                img_for_model = img
            res = m(img_for_model, imgsz=640, conf=CONF_THRESHOLD)[0]
            for box in res.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                name = m.names[cls] if hasattr(m, 'names') and cls in m.names else str(cls)
                canon = canonical_label(str(name))
                is_weapon = _is_weapon_detection(canon, conf)
                display = DISPLAY_NAMES.get(canon, canon.replace('_', ' ').title())
                detections.append({
                    'bbox': [x1, y1, x2, y2],
                    'class': name,
                    'label': canon,
                    'display_name': display,
                    'score': round(conf, 3),
                    'is_weapon': is_weapon,
                })

        # Face suppression for client-upload frames: if face detector available, remove detections that overlap faces
        try:
            if FACE_CASCADE is not None and len(detections) > 0:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
                face_bboxes = [[float(x), float(y), float(x+w), float(y+h)] for (x,y,w,h) in faces]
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
            print('Warning: face suppression failed on client frame:', e)

        h, w = img.shape[0], img.shape[1]

        # If any detection is a weapon (based on canonical label AND score), create a report + notification
        detected = next((d for d in detections if d.get('is_weapon')), None)

        if detected:
            detected_weapon = detected.get('label', 'weapon')
            display_name = detected.get('display_name', detected_weapon)
            try:
                uploads_dir = os.path.join(os.getcwd(), 'uploads')
                os.makedirs(uploads_dir, exist_ok=True)
                filename = f"client_{(payload.camera_id or 'client')}_{uuid.uuid4().hex}.jpg"
                filepath = os.path.join(uploads_dir, filename)
                with open(filepath, 'wb') as f:
                    f.write(b)
                file_url = f"/uploads/static/{filename}"

                db = SessionLocal()
                report_service = ReportService(db)
                notif_service = NotificationService(db)

                from app.reports.domain.entities import Report

                now = datetime.utcnow()
                title_str = f"Arma detectada: {display_name}"
                body_str = f"{display_name} detectada en frame de cliente"
                report = Report(
                    id=None,
                    title=title_str,
                    description=body_str,
                    weapon_type=detected_weapon,
                    status="PENDING",
                    timestamp=now.isoformat(),
                    location="Client upload",
                    latitude=None,
                    longitude=None,
                    image_url=file_url,
                    reported_by="system",
                    assigned_to=None,
                )
                db_report = report_service.create_report(report)

                from app.notifications.infrastructure.schemas import NotificationCreateSchema
                notif_payload = NotificationCreateSchema(
                    report_id=str(db_report.id),
                    source_type='client_frame',
                    source_id=payload.camera_id or 'client',
                    title=title_str,
                    body=body_str,
                    weapon_type=detected_weapon,
                    latitude=None,
                    longitude=None,
                )
                notif_service.create_notification(notif_payload)
                try:
                    notif_service.send_topic_notification(
                        'admins', title_str, body_str,
                        data={'report_id': str(db_report.id)},
                    )
                except Exception:
                    pass

            except Exception as e:
                print('Error creating client frame report/notification:', e)
            finally:
                try:
                    db.close()
                except Exception:
                    pass

        return {'frame_width': w, 'frame_height': h, 'detections': detections}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

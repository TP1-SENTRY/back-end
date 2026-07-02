from fastapi import APIRouter, WebSocket, Query, Body, HTTPException, status
from pydantic import BaseModel
import base64
import cv2
import numpy as np
import os
import uuid
from datetime import datetime, timedelta

from app.cameras.application.detection_ws import detection_stream, get_model, CONF_THRESHOLD, canonical_label, WEAPON_KEYWORDS, WEAPON_MIN_CONF
from app.cameras.application.detection_ws import FACE_CASCADE, _bbox_overlap, _filter_by_bbox_size
from app.core.database import SessionLocal
from app.core.config import Settings
from app.utils.s3 import upload_file as s3_upload
from app.reports.application.services import ReportService
from app.notifications.application.services import NotificationService

settings = Settings()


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
            res = m(img_for_model, imgsz=480, conf=CONF_THRESHOLD)[0]
            for box in res.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                name = m.names[cls] if hasattr(m, 'names') and cls in m.names else str(cls)
                canon = canonical_label(str(name))
                detections.append({
                    'bbox': [x1, y1, x2, y2],
                    'class': name,
                    'label': canon,
                    'score': round(conf, 3)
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
        detections = _filter_by_bbox_size(detections, w, h)

        # If any detection is a weapon (based on canonical label AND score), create a report + notification
        detected_weapon = None
        for d in detections:
            lab = (d.get('label') or '').lower()
            score = float(d.get('score') or 0)
            # create reports for both 'gun' and 'knife' when confidence threshold met
            if lab in ['gun', 'knife'] and score >= WEAPON_MIN_CONF:
                detected_weapon = lab
                break

        if detected_weapon:
            try:
                # Draw bounding boxes on a copy so the report image clearly shows the weapon
                img_annotated = img.copy()
                for d in detections:
                    if (d.get('label') or '').lower() in WEAPON_KEYWORDS:
                        try:
                            x1, y1, x2, y2 = [int(v) for v in d.get('bbox', [0, 0, 0, 0])]
                            cv2.rectangle(img_annotated, (x1, y1), (x2, y2), (0, 0, 255), 2)
                            lbl_text = f"{d.get('class', 'weapon')} {d.get('score', 0):.2f}"
                            cv2.putText(img_annotated, lbl_text, (x1, max(y1 - 8, 16)),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
                        except Exception:
                            pass
                _, ann_jpeg = cv2.imencode('.jpg', img_annotated)
                annotated_bytes = ann_jpeg.tobytes()
                filename = f"client_{(payload.camera_id or 'client')}_{uuid.uuid4().hex}.jpg"
                if settings.use_s3:
                    s3_key = f"detections/{filename}"
                    public_url = s3_upload(s3_key, annotated_bytes, "image/jpeg")
                    file_url = public_url or f"/uploads/static/{filename}"
                else:
                    uploads_dir = os.path.join(os.getcwd(), 'uploads')
                    os.makedirs(uploads_dir, exist_ok=True)
                    filepath = os.path.join(uploads_dir, filename)
                    with open(filepath, 'wb') as f:
                        f.write(annotated_bytes)
                    file_url = f"/uploads/static/{filename}"

                db = SessionLocal()
                report_service = ReportService(db)
                notif_service = NotificationService(db)

                from app.reports.domain.entities import Report

                now = datetime.utcnow()
                report = Report(
                    id=None,
                    title=f"Weapon detected: {detected_weapon}",
                    description=f"Detected {detected_weapon} from client frame",
                    weapon_type=detected_weapon,
                    status="PENDING",
                    timestamp=now.isoformat(),
                    location=f"Client upload",
                    latitude=None,
                    longitude=None,
                    image_url=file_url,
                    reported_by="system",
                    assigned_to=None,
                )
                db_report = report_service.create_report(report)

                notif_payload = type('P', (), {})()
                setattr(notif_payload, 'report_id', db_report.id)
                setattr(notif_payload, 'source_type', 'client_frame')
                setattr(notif_payload, 'source_id', payload.camera_id or 'client')
                setattr(notif_payload, 'title', f"Weapon detected: {detected_weapon}")
                setattr(notif_payload, 'body', f"{detected_weapon} detected by client frame")
                setattr(notif_payload, 'weapon_type', detected_weapon)
                setattr(notif_payload, 'latitude', None)
                setattr(notif_payload, 'longitude', None)

                notif_service.create_notification(notif_payload)
                try:
                    notif_service.send_topic_notification('admins', f"Weapon detected: {detected_weapon}", f"{detected_weapon} detected by client frame", data={'report_id': str(db_report.id)})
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

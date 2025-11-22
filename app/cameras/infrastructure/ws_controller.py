from fastapi import APIRouter, WebSocket, Query
from app.cameras.application.detection_ws import detection_stream

router = APIRouter()

@router.websocket("/ws/detect")
async def ws_detect(websocket: WebSocket, camera_ip: str = Query(...)):
    """
    Endpoint oficial WebSocket:
    ws://<SERVER-IP>:8000/ws/detect?camera_ip=192.168.0.X
    """
    await detection_stream(websocket, camera_ip)

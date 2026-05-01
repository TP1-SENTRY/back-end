from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import Settings
from app.core.database import engine, Base, get_session

# Import routers
from app.users.infrastructure.controllers import router as users_router
from app.reports.infrastructure.controllers import router as reports_router
from app.cameras.infrastructure.controllers import router as cameras_router
from app.maps.infrastructure.controllers import router as maps_router
from app.analytics.infrastructure.controllers import router as analytics_router
from app.notifications.infrastructure.controllers import router as notifications_router
from app.auth.controllers import router as auth_router
from app.uploads.controllers import router as uploads_router
from app.cameras.infrastructure.ws_controller import router as cameras_ws_router
from app.metrics.controllers import router as metrics_router
from fastapi.staticfiles import StaticFiles
import os
from app.cameras.application.detection_ws import MODEL_PATH
from app.utils.model_loader import load_model_on_startup, get_model_info
import threading
from sqlalchemy import inspect, text

settings = Settings()

app = FastAPI(title="Sentry - Weapon Detection Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include module routers
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(reports_router, prefix="/reports", tags=["reports"])
app.include_router(cameras_router, prefix="/cameras", tags=["cameras"])
app.include_router(maps_router, prefix="/maps", tags=["maps"])
app.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
app.include_router(notifications_router, prefix="/notifications", tags=["notifications"])
app.include_router(metrics_router, prefix="/metrics", tags=["metrics"])
app.include_router(auth_router)
app.include_router(uploads_router, prefix="/uploads", tags=["uploads"])
# WebSocket routes for camera detection (ws://<host>:8000/ws/detect)
app.include_router(cameras_ws_router)

# Serve uploaded files from ./uploads at /uploads/static/
uploads_path = "uploads"
if not os.path.exists(uploads_path):
    os.makedirs(uploads_path, exist_ok=True)
app.mount("/uploads/static", StaticFiles(directory=uploads_path), name="uploads_static")


def _ensure_reports_schema_columns():
    """Add missing report columns for existing databases created with old schema."""
    try:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        if "reports" not in table_names:
            return

        cols = {c.get("name") for c in inspector.get_columns("reports")}
        to_add = []
        if "title" not in cols:
            to_add.append("ALTER TABLE reports ADD COLUMN title TEXT")
        if "description" not in cols:
            to_add.append("ALTER TABLE reports ADD COLUMN description TEXT")

        if not to_add:
            return

        with engine.begin() as conn:
            for stmt in to_add:
                conn.execute(text(stmt))
        print(f"✔ reports schema migrated. Added columns: {to_add}")
    except Exception as e:
        print(f"⚠ Could not migrate reports schema automatically: {e}")


@app.on_event("startup")
async def on_startup():
    # Create DB tables
    Base.metadata.create_all(bind=engine)
    _ensure_reports_schema_columns()
    
    # Load YOLO model (download from Hugging Face if MODEL_URL is set)
    # Run in background to avoid blocking app readiness while downloading large model
    model_url = os.getenv("MODEL_URL", "")
    if model_url:
        threading.Thread(target=load_model_on_startup, args=(model_url,), daemon=True).start()
    else:
        # If no MODEL_URL, try to verify local model asynchronously as well
        threading.Thread(target=load_model_on_startup, args=(None,), daemon=True).start()


@app.get("/health")
async def health():
    return {"status": "ok", "app": "sentry-backend", "env": settings.env}


@app.get("/model-info")
async def model_info():
    """Get information about which model is currently in use"""
    info = get_model_info()
    # Merge with MODEL_PATH data for backwards compatibility
    info.update({
        "model_path_resolved": os.path.abspath(MODEL_PATH) if MODEL_PATH else None,
        "model_name": os.path.basename(MODEL_PATH) if MODEL_PATH else None,
    })
    return info

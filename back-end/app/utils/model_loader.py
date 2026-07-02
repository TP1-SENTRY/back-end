"""
Model loader for downloading YOLO model from Hugging Face on startup.
Used in Railway deployment where models don't persist across restarts.
"""
import os
import sys
from pathlib import Path
import requests


MODEL_CACHE_DIR = Path("app/cameras/model")
LOCAL_MODEL_PATH = MODEL_CACHE_DIR / "best1.pt"
MODEL_READY = False


def ensure_model_directory():
    """Create model directory if it doesn't exist."""
    MODEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✔ Model directory ready: {MODEL_CACHE_DIR.absolute()}")


def download_model_from_url(model_url: str) -> bool:
    """
    Download model from URL (Hugging Face or other source).
    Returns True if successful, False otherwise.
    """
    if not model_url:
        print("⚠️  MODEL_URL environment variable not set. Using local model.")
        return False

    # Skip download if local model already exists
    if LOCAL_MODEL_PATH.exists():
        size_mb = LOCAL_MODEL_PATH.stat().st_size / (1024 * 1024)
        print(f"✔ Model already cached locally: {LOCAL_MODEL_PATH} ({size_mb:.1f} MB)")
        return True

    print(f"🚀 Downloading model from: {model_url}")
    try:
        response = requests.get(model_url, stream=True, timeout=300)
        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0

        with open(LOCAL_MODEL_PATH, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size:
                        progress = (downloaded / total_size) * 100
                        print(f"  ↓ {progress:.1f}% ({downloaded / (1024*1024):.1f} MB)", end='\r')

        size_mb = LOCAL_MODEL_PATH.stat().st_size / (1024 * 1024)
        print(f"\n✔ Model downloaded successfully: {size_mb:.1f} MB")
        return True

    except requests.RequestException as e:
        print(f"❌ Failed to download model: {e}")
        return False
    except IOError as e:
        print(f"❌ Failed to save model: {e}")
        return False


def verify_model():
    """Verify model exists and is valid."""
    if not LOCAL_MODEL_PATH.exists():
        print(f"❌ Model not found at {LOCAL_MODEL_PATH}")
        return False

    size_mb = LOCAL_MODEL_PATH.stat().st_size / (1024 * 1024)
    if size_mb < 10:  # best1.pt should be ~22MB
        print(f"⚠️  Model file seems too small: {size_mb:.1f} MB")
        return False

    print(f"✔ Model verified: {LOCAL_MODEL_PATH} ({size_mb:.1f} MB)")
    return True


def load_model_on_startup(model_url: str = None) -> bool:
    """
    Main function to load model on startup.
    Called from app/main.py during FastAPI startup event.
    
    Args:
        model_url: URL to download model from (usually from MODEL_URL env var)
    
    Returns:
        True if model is ready, False otherwise
    """
    ensure_model_directory()

    global MODEL_READY
    # Try to download from URL if provided
    if model_url:
        download_model_from_url(model_url)

    # Verify model exists
    if verify_model():
        MODEL_READY = True
        print("✔ Model ready for detection")
        return True
    else:
        MODEL_READY = False
        print("❌ Model not ready - detection will fail")
        return False


def is_model_ready() -> bool:
    return bool(MODEL_READY)


def get_model_info() -> dict:
    """Return dict with model status for /model-info endpoint."""
    info = {
        "model_ready": bool(MODEL_READY),
        "model_path": str(LOCAL_MODEL_PATH),
        "model_exists": LOCAL_MODEL_PATH.exists(),
        "model_size_mb": None,
    }
    if info["model_exists"]:
        try:
            info["model_size_mb"] = round(LOCAL_MODEL_PATH.stat().st_size / (1024 * 1024), 2)
        except Exception:
            info["model_size_mb"] = None
    return info

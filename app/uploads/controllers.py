from fastapi import APIRouter, UploadFile, File, Request, HTTPException
from pathlib import Path
import uuid
import os

router = APIRouter()


@router.post("/", status_code=201)
async def upload_file(request: Request, file: UploadFile = File(...)):
    """Receive multipart file and save it to ./uploads/, returning a public file_url."""
    try:
        uploads_dir = Path("uploads")
        uploads_dir.mkdir(parents=True, exist_ok=True)

        suffix = Path(file.filename).suffix or ""
        filename = f"{uuid.uuid4()}{suffix}"
        dest = uploads_dir / filename

        contents = await file.read()
        with open(dest, "wb") as f:
            f.write(contents)

        # Build a public URL using the request base URL and the static mount we'll expose
        base = str(request.base_url).rstrip('/')
        file_url = f"{base}/uploads/static/{filename}"
        return {"file_url": file_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {e}")

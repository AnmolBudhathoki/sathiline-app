import io
import os
import uuid
from fastapi import HTTPException, UploadFile
from PIL import Image

from app.core.config import settings

ALLOWED_IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


async def save_validated_image(file: UploadFile, subfolder: str) -> str:
    raw = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if not raw or len(raw) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Image must be non-empty and under {settings.MAX_UPLOAD_MB} MB",
        )

    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()
        fmt = (img.format or "").upper()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or corrupted image file")

    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, and WEBP images are allowed")

    ext = ALLOWED_IMAGE_FORMATS[fmt]
    filename = f"{uuid.uuid4().hex}{ext}"
    target_dir = os.path.join(settings.UPLOAD_DIR, subfolder)
    os.makedirs(target_dir, exist_ok=True)
    full_path = os.path.join(target_dir, filename)

    with open(full_path, "wb") as f:
        f.write(raw)

    return f"/uploads/{subfolder}/{filename}"

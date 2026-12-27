import uuid
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from fastapi import UploadFile, HTTPException

from app.config import settings


UPLOAD_DIR = Path(settings.upload_dir)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp"
}


async def save_image(file: UploadFile) -> str:
    content = await file.read()

    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Image is too large"
        )

    try:
        from io import BytesIO

        image = Image.open(BytesIO(content))
        image.verify()

        image = Image.open(BytesIO(content))

        if image.format not in ALLOWED_FORMATS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported image format"
            )

        extension = ".jpg"
        filename = f"{uuid.uuid4().hex}{extension}"

        path = UPLOAD_DIR / filename

        image.thumbnail((1600, 1600))
        
        if image.mode in ("RGBA", "LA") or "transparency" in image.info:
            image = image.convert("RGBA")

            background = Image.new("RGB", image.size, (255, 255, 255))
            background.paste(image, mask=image.getchannel("A"))

            image = background
        else:
            image = image.convert("RGB")

        image.save(
            path,
            format="JPEG",
            quality=85
        )

        return filename

    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=400,
            detail="Invalid image"
        )
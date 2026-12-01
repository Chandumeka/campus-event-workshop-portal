from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB


def validate_profile_image(upload):
    """Validate extension, size and the *actual* image content (via Pillow)."""
    extension = Path(upload.name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError("Unsupported file type. Please upload a JPG, JPEG, PNG or WEBP image.")

    if upload.size > MAX_IMAGE_SIZE:
        size_mb = upload.size / (1024 * 1024)
        raise ValidationError(f"The image is {size_mb:.1f} MB. The maximum allowed size is 2 MB.")

    try:
        upload.seek(0)
        with Image.open(upload) as image:
            image.verify()
            detected_format = image.format
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise ValidationError("This file is not a valid image. Please upload a real JPG, PNG or WEBP photo.")
    finally:
        upload.seek(0)

    if detected_format not in ALLOWED_FORMATS:
        raise ValidationError("The image content must be JPEG, PNG or WEBP.")

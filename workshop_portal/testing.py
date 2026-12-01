"""Helpers shared by the test modules."""
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image


def make_image(name="photo.png", fmt="PNG", size=(40, 40), content_type="image/png"):
    buffer = io.BytesIO()
    Image.new("RGB", size, (47, 107, 255)).save(buffer, fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)

"""Determine image type from file bytes, including downloaded .img files."""
from PIL import Image


def image_mime(path):
    with Image.open(path) as image:
        mime = Image.MIME.get(image.format)
    if not mime or not mime.startswith("image/"):
        raise ValueError("Unsupported image format")
    return mime

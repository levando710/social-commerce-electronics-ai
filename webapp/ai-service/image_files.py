import asyncio
import os
import re
from io import BytesIO
from time import monotonic
from urllib.parse import urlsplit

import httpx


HTTP_TIMEOUT_SECONDS = 1.5
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 12_000_000
IMAGE_FORMATS = ("JPEG", "PNG", "WEBP")
IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
PATH_SEGMENT = re.compile(r"[A-Za-z0-9._~-]+")
WEBP_DIMENSION_MASK = (1 << 14) - 1
WEBP_FRAME_SIGNATURE = b"\x9d\x01\x2a"
WEBP_LOSSLESS_SIGNATURE = b"\x2f"


def _safe_path(path: str) -> bool:
    return all(
        PATH_SEGMENT.fullmatch(segment) and segment not in {".", ".."}
        for segment in path.split("/")
    )


def _validate_base(base: str) -> str:
    base = base.rstrip("/")
    parsed = urlsplit(base)
    if (
        parsed.scheme not in {"http", "https"} or not parsed.hostname
        or parsed.username is not None or parsed.password is not None
        or parsed.port == 0 or parsed.query or parsed.fragment
        or not _safe_path(parsed.path.removeprefix("/"))
        or any(char.isspace() or ord(char) < 32 or char in "\\%?#" for char in base)
    ):
        raise ValueError("Invalid file base URL")
    return base


class ImageFetcher:
    def __init__(self, public_base: str, internal_base: str):
        self.public_prefix = _validate_base(public_base) + "/"
        self.internal_prefix = _validate_base(internal_base) + "/"

    @classmethod
    def from_environment(cls):
        public = os.environ.get("AI_FILES_PUBLIC_BASE")
        internal = os.environ.get("AI_FILES_INTERNAL_BASE")
        return cls(public, internal) if public and internal else None

    def internal_url(self, url: str) -> str | None:
        # LocalStorageService generates plain ASCII keys. Requiring those path
        # characters also rejects encoded separators and repeated escaping.
        if url.startswith(self.public_prefix):
            suffix = url[len(self.public_prefix):]
            if _safe_path(suffix):
                return self.internal_prefix + suffix
        return None

    def fetch(self, url: str, deadline: float) -> bytes:
        internal = self.internal_url(url)
        remaining = deadline - monotonic()
        if internal is None or remaining <= 0:
            raise ValueError("Image URL is outside the file route or the deadline expired")

        timeout = min(HTTP_TIMEOUT_SECONDS, remaining)
        return asyncio.run(self._fetch_with_timeout(internal, timeout))

    async def _fetch_with_timeout(self, url: str, timeout: float) -> bytes:
        return await asyncio.wait_for(self._download(url, timeout), timeout)

    async def _download(self, url: str, timeout: float) -> bytes:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, trust_env=False) as client:
            async with client.stream("GET", url, headers={"Accept-Encoding": "identity"}) as response:
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
                if content_type not in IMAGE_CONTENT_TYPES:
                    raise ValueError("Unsupported image content type")
                if response.headers.get("content-encoding", "identity").lower() != "identity":
                    raise ValueError("Unexpected image content encoding")
                length = response.headers.get("content-length")
                if length is not None and not 0 <= int(length) <= MAX_IMAGE_BYTES:
                    raise ValueError("Image exceeds byte limit")
                data = bytearray()
                async for chunk in response.aiter_raw():
                    if len(data) + len(chunk) > MAX_IMAGE_BYTES:
                        raise ValueError("Image exceeds byte limit")
                    data.extend(chunk)
                return bytes(data)


def _webp_size(data: bytes) -> tuple[int, int]:
    # RIFF container (12 bytes), then the chunk type and length (8 bytes).
    chunk, header = data[12:16], data[20:30]
    if chunk == b"VP8X" and len(header) == 10:
        return int.from_bytes(header[4:7], "little") + 1, int.from_bytes(header[7:10], "little") + 1
    if chunk == b"VP8 " and len(header) == 10 and header[3:6] == WEBP_FRAME_SIGNATURE:
        return (
            int.from_bytes(header[6:8], "little") & WEBP_DIMENSION_MASK,
            int.from_bytes(header[8:10], "little") & WEBP_DIMENSION_MASK,
        )
    if chunk == b"VP8L" and len(header) >= 5 and header[:1] == WEBP_LOSSLESS_SIGNATURE:
        dimensions = int.from_bytes(header[1:5], "little")
        return (dimensions & WEBP_DIMENSION_MASK) + 1, ((dimensions >> 14) & WEBP_DIMENSION_MASK) + 1
    raise ValueError("Invalid WebP dimensions")


def open_image(data: bytes):
    from PIL import Image

    # Pillow's WebP decoder allocates canvases while opening the image.
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        width, height = _webp_size(data)
        if not width or not height or width * height > MAX_IMAGE_PIXELS:
            raise ValueError("Image exceeds pixel limit or has invalid dimensions")
    with Image.open(BytesIO(data), formats=IMAGE_FORMATS) as image:
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise ValueError("Image exceeds pixel limit")
        return image.convert("RGB")

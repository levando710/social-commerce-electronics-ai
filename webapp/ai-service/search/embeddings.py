import logging
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError
from hashlib import sha256
from threading import Lock
from time import monotonic
from typing import Callable

from search.encoders import Encoder, EncoderConfig, LocalEncoder
from search.image_files import ImageFetcher
from search.spec_text import spec_line
from store import Store


LOGGER = logging.getLogger(__name__)
CATEGORY_NAMES = {
    "dien-thoai": "Điện thoại",
    "laptop": "Laptop",
    "tai-nghe": "Tai nghe",
}
DOCUMENT_FIELDS = ("title", "brand", "model")


def document_text(post: dict) -> str:
    """The spec line goes before the description: the encoder reads only the first words of a long text."""
    slug = post.get("categorySlug") or ""
    category = CATEGORY_NAMES.get(slug, slug.replace("-", " "))
    fields = [post.get(field) for field in DOCUMENT_FIELDS]
    fields.extend((spec_line(post), post.get("description"), category))
    return "\n".join(value for value in fields if value)


class Embeddings:
    def __init__(
        self, config: EncoderConfig, encoder: Encoder | None, fetcher: ImageFetcher | None,
        load: Callable[[], None] | None = None,
    ):
        self.config = config
        self.encoder = encoder
        self.fetcher = fetcher
        self._load = load
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ai-encoder") if encoder else None
        self._busy = Lock()
        self._startup: Future | None = None
        self._start_lock = Lock()

    @classmethod
    def create(cls, config: EncoderConfig, mode: str, fetcher: ImageFetcher | None):
        if mode != "local":
            return cls(config, None, None)
        encoder = LocalEncoder(config.models)
        return cls(config, encoder, fetcher, encoder.load)

    def close(self):
        if self._pool:
            self._pool.shutdown(wait=False, cancel_futures=True)

    def status(self) -> str:
        if self.encoder is None:
            return "off"
        if self._load is None:
            return "ready"
        with self._start_lock:
            if self._startup is None:
                self._startup = self._pool.submit(self._load_models)
        if not self._startup.done():
            return "loading"
        return "error" if self._startup.exception() else "ready"

    def _load_models(self):
        try:
            self._load()
        except Exception:
            LOGGER.exception("Local model loading failed")
            raise

    def _run(self, job, deadline: float):
        state = self.status()
        if state == "loading":
            try:
                self._startup.result(timeout=max(0, deadline - monotonic()))
            except Exception:
                return None
        elif state != "ready":
            return None
        if not self._busy.acquire(timeout=max(0, deadline - monotonic())):
            return None
        if monotonic() >= deadline:
            self._busy.release()
            return None
        future = self._pool.submit(job)
        future.add_done_callback(lambda _: self._busy.release())
        try:
            return future.result(timeout=max(0, deadline - monotonic()))
        except TimeoutError:
            return None

    def model_keys(self) -> dict[str, str]:
        models = self.encoder.models if self.encoder else self.config.models
        return {channel: models[channel].key for channel in ("text", "image")}

    def put_post(self, store: Store, post_id: int, post: dict) -> None:
        deadline = monotonic() + self.config.index_budget
        text = document_text(post)
        models = self.model_keys()
        urls = list(dict.fromkeys(post.get("imageUrls", [])))[:self.config.max_images]
        keys = []
        if text:
            keys.append(("text", models["text"], sha256(text.encode("utf-8")).hexdigest()))
        keys.extend(("image", models["image"], url) for url in urls)
        version, missing = store.put_post(post_id, post, tuple(keys))
        if not self.encoder or not missing:
            return

        def index():
            for key in missing:
                if monotonic() >= deadline:
                    return False
                channel, _, source = key
                if channel == "image" and (not self.fetcher or not self.fetcher.internal_url(source)):
                    continue
                try:
                    if channel == "text":
                        vector = self.encoder.embed_document(text)
                    else:
                        vector = self.encoder.embed_image(self.fetcher.fetch(source, deadline))
                    if monotonic() >= deadline:
                        return False
                    if not store.put_vector(post_id, version, key, vector.astype("<f4", copy=False).tobytes()):
                        break
                except Exception:
                    LOGGER.warning("Could not index %s vector for post %s", channel, post_id, exc_info=True)
            return True

        if not self._run(index, deadline):
            LOGGER.warning("Vector indexing unavailable or out of time for post %s", post_id)

    def embed_photo(self, data: bytes, deadline: float):
        """The vector of a picture the shopper sent, in the same space as the vectors of listing photos."""
        if self.encoder is None:
            return None
        try:
            return self._run(lambda: self.encoder.embed_image(data), deadline)
        except Exception:
            LOGGER.warning("Could not embed the shopper's photo", exc_info=True)
            return None

    def embed_query(self, channel: str, query: str, deadline: float):
        if not query.strip() or self.encoder is None:
            return None
        method = self.encoder.embed_query if channel == "text" else self.encoder.embed_image_query
        try:
            return self._run(lambda: method(query), deadline)
        except Exception:
            LOGGER.warning("Could not embed query in %s space", channel, exc_info=True)
            return None

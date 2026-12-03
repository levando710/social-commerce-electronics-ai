import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from numpy.typing import NDArray
    from numpy import float32

CPU_THREADS = 2


@dataclass(frozen=True)
class ModelId:
    name: str
    revision: str | None

    @property
    def key(self) -> str:
        return json.dumps((self.name, self.revision))


@dataclass(frozen=True)
class EncoderConfig:
    models: dict[str, ModelId]
    max_images: int
    index_budget: float
    query_budget: float

    @classmethod
    def load(cls):
        path = Path(__file__).resolve().parents[1] / "config" / "encoders.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            {role: ModelId(**model) for role, model in data["models"].items()},
            data["maxImagesPerPost"], data["indexBudgetSeconds"], data["queryBudgetSeconds"],
        )


class Encoder(Protocol):
    models: dict[str, ModelId]

    def embed_document(self, text: str) -> "NDArray[float32]": ...
    def embed_query(self, text: str) -> "NDArray[float32]": ...
    def embed_image(self, data: bytes) -> "NDArray[float32]": ...
    def embed_image_query(self, text: str) -> "NDArray[float32]": ...


class LocalEncoder:
    def __init__(self, models: dict[str, ModelId]):
        self.models = models
        self._loaded = {}

    def load(self) -> None:
        import torch
        from download_models import IGNORE_PATTERNS
        from huggingface_hub import snapshot_download
        from sentence_transformers import SentenceTransformer

        torch.set_num_threads(CPU_THREADS)
        self._loaded = {
            role: SentenceTransformer(
                snapshot_download(model.name, revision=model.revision, local_files_only=True,
                                  ignore_patterns=IGNORE_PATTERNS),
                device="cpu", local_files_only=True, trust_remote_code=False,
            )
            for role, model in self.models.items()
        }

    def _embed(self, role, value):
        import numpy as np

        vector = np.asarray(self._loaded[role].encode(
            [value], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False,
        )[0], dtype=np.float32)
        if not np.all(np.isfinite(vector)) or not np.any(vector):
            raise ValueError("Encoder returned an invalid vector")
        return vector

    def embed_document(self, text):
        return self._embed("text", text)

    def embed_query(self, text):
        return self._embed("text", text)

    def embed_image(self, data):
        from search.image_files import open_image

        with open_image(data) as image:
            return self._embed("image", image)

    def embed_image_query(self, text):
        return self._embed("imageQuery", text)

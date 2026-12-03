"""The experimental "graph model" mode of recommendations.

A mapping exported from the trained graph recommender (proposal C3, see export_web_graph_mapping in the research code)
turns a listing's text and image vectors into the item space that model learned. The model never saw this site's
listings or users, so a user is taken to be the mean of the mapped listings they showed interest in. In the offline
study this construction was not better than the content profile; it exists to show the trained model running.
"""
import json
from pathlib import Path


MAPPING_PATH = Path(__file__).resolve().parents[1] / "config" / "graph_mapping.npz"


class GraphMapping:
    def __init__(self, weights, record: dict | None = None):
        self.weights = weights
        self.record = record or {}

    @classmethod
    def load(cls, path: Path = MAPPING_PATH) -> "GraphMapping | None":
        if not path.is_file():
            return None
        import numpy as np

        with np.load(path, allow_pickle=False) as stored:
            return cls(stored["weights"], json.loads(str(stored["record"])))

    def item_vectors(self, vectors: dict) -> dict:
        """post_id -> mapped vector, for listings with a text vector of the expected size. Images are optional."""
        import numpy as np

        def unit(vector):
            length = np.linalg.norm(vector)
            return vector / length if length > 0 else vector

        parts = {"text": {}, "image": {}}
        for channel, found in parts.items():
            for post_id, _, data in vectors.get(channel, ()):
                found.setdefault(post_id, []).append(unit(np.frombuffer(data, dtype="<f4")))
        text, image = parts["text"], parts["image"]
        if not text:
            return {}
        text_size = len(next(iter(text.values()))[0])
        # inputs are: text vector, image vector, has-image flag, intercept
        image_size = self.weights.shape[0] - text_size - 2
        result = {}
        for post_id, rows in text.items():
            pictures = [row for row in image.get(post_id, ()) if len(row) == image_size]
            picture = unit(np.mean(pictures, axis=0)) if pictures else np.zeros(image_size, dtype=np.float32)
            inputs = np.concatenate([rows[0], picture, [1.0 if pictures else 0.0, 1.0]]).astype(np.float32)
            result[post_id] = inputs @ self.weights
        return result

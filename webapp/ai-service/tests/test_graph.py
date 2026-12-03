import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from recommend.recommender import REASON_BASIS, ContentRecommender
from settings import RecommendationConfig
from recommend.graph_model import GraphMapping
from main import create_app
from store import Store
from test_api import HEADERS, POST


MODELS = {"text": "text-model", "image": "image-model"}
USER = 7
# 2 text + 2 image + flag + intercept -> 2 numbers; the mapping simply swaps the two text components.
SWAP = GraphMapping(np.array([[0, 1], [1, 0], [0, 0], [0, 0], [0, 0], [0, 0]], dtype=np.float32))


class GraphModeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(str(Path(directory.name) / "graph.sqlite3"))

    def put(self, post_id, text):
        version, _ = self.store.put_post(
            post_id, {"title": f"Bài {post_id}", "categorySlug": "laptop", "specs": {},
                      "updatedAt": f"2026-11-26T10:{post_id:02d}:00Z"}, (("text", MODELS["text"], "t"),))
        if text:
            self.store.put_vector(post_id, version, ("text", MODELS["text"], "t"),
                                  np.array(text, dtype="<f4").tobytes())

    def recommend(self, graph):
        return ContentRecommender(self.store, MODELS, RecommendationConfig()).recommend(USER, 10, graph)

    def test_scores_come_from_the_mapped_vectors_only(self):
        self.put(1, [1, 0])
        self.put(2, [1, 0])
        self.put(3, [0, 1])
        self.put(4, None)
        self.store.record_event(USER, 1, "VIEW")
        rows = self.recommend(SWAP)
        self.assertEqual([post_id for post_id, _, _ in rows], [2, 3])
        self.assertEqual([score for _, score, _ in rows], [1.0, 0.0])
        self.assertTrue(all("thử nghiệm" in reason for _, _, reason in rows))

    def test_without_history_the_newest_listings_are_shown(self):
        self.put(1, [1, 0])
        self.put(2, [0, 1])
        rows = self.recommend(SWAP)
        self.assertEqual([post_id for post_id, _, _ in rows], [2, 1])
        self.assertIn("chưa có lịch sử", rows[0][2])

    def test_only_a_ranking_by_the_graph_model_has_the_graph_basis(self):
        self.put(1, None)
        self.put(2, [0, 1])
        self.put(3, [1, 0])
        self.store.record_event(USER, 1, "VIEW")
        # the viewed listing has no vector, so the model has nothing to go on
        self.assertEqual({REASON_BASIS[reason] for _, _, reason in self.recommend(SWAP)}, {"newest"})
        self.store.record_event(USER, 2, "VIEW")
        self.assertEqual({REASON_BASIS[reason] for _, _, reason in self.recommend(SWAP)}, {"graph"})

    def test_the_shipped_mapping_matches_the_encoders(self):
        mapping = GraphMapping.load()
        self.assertEqual(mapping.weights.shape, (384 + 512 + 2, 128))
        self.assertEqual(mapping.record["encoders"]["clip"]["model"], "sentence-transformers/clip-ViT-B-32")
        self.assertIsNone(GraphMapping.load(Path("missing.npz")))


class GraphModeApiTests(unittest.TestCase):
    def test_the_mode_actually_used_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = {"AI_DB_PATH": str(Path(directory) / "api.sqlite3"), "AI_SERVICE_TOKEN": "test-token"}
            with patch.dict("os.environ", environment, clear=True), TestClient(create_app(), headers=HEADERS) as client:
                client.put("/v1/posts/1", json=POST)
                for query, mode in (("", "content"), ("&mode=graph", "graph"), ("&mode=content", "content")):
                    reply = client.get(f"/v1/recommendations?userId=7{query}")
                    self.assertEqual((reply.status_code, reply.json()["mode"]), (200, mode))
                self.assertEqual(client.get("/v1/recommendations?userId=7&mode=other").status_code, 422)


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from search.constraints import parse_constraints, removed_constraints
from recommend.recommender import REASON_BASIS, ContentRecommender
from settings import RecommendationConfig
from main import create_app
from store import Store
from test_api import HEADERS, POST, sse_events


MODELS = {"text": "text-model", "image": "image-model"}
USER = 7


class ContentRecommenderTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(str(Path(directory.name) / "recommend.sqlite3"))

    def post(self, post_id, text=None, image=None, **fields):
        payload = {"title": f"Bài {post_id}", "categorySlug": "laptop", "brand": "Dell",
                   "updatedAt": f"2026-11-26T10:{post_id:02d}:00Z", **fields}
        keys = tuple((channel, MODELS[channel], channel)
                     for channel, vector in (("text", text), ("image", image)) if vector)
        version, _ = self.store.put_post(post_id, payload, keys)
        for channel, vector in (("text", text), ("image", image)):
            if vector:
                key = (channel, MODELS[channel], channel)
                self.store.put_vector(post_id, version, key, np.array(vector, dtype="<f4").tobytes())

    def ids(self, limit=10, **config):
        recommender = ContentRecommender(self.store, MODELS, RecommendationConfig(**config))
        return [post_id for post_id, _, _ in recommender.recommend(USER, limit)]

    def test_view_history_gives_a_similar_basis(self):
        self.post(1, text=[1, 0])
        self.post(2, text=[0.9, 0.1], brand="HP")
        self.store.record_event(USER, 1, "VIEW")
        results = ContentRecommender(self.store, MODELS).recommend(USER, 10)
        self.assertEqual([(post_id, REASON_BASIS[reason]) for post_id, _, reason in results], [(2, "similar")])

    def test_listings_added_or_deleted_after_a_request_are_seen_by_the_next(self):
        self.post(1, text=[1, 0])
        self.post(2, text=[0, 1], brand="HP")
        self.post(3, text=[0.8, 0.2], brand="HP")
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [3, 2])  # fills the cache of joined vectors
        self.post(4, text=[1, 0], brand="HP")
        self.assertEqual(self.ids(), [4, 3, 2])
        self.store.delete_post(3)
        self.assertEqual(self.ids(), [4, 2])

    def test_closest_content_wins_over_a_shared_brand(self):
        self.post(1, text=[1, 0], brand="Dell")
        self.post(2, text=[0, 1], brand="Dell")
        self.post(3, text=[0.9, 0.1], brand="HP")
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [3, 2])

    def test_seen_and_own_posts_are_not_recommended(self):
        for post_id in (1, 2):
            self.post(post_id, text=[1, 0])
        self.post(3, text=[1, 0], authorId=USER)
        self.assertEqual(self.ids(), [2, 1])
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [2])

    def test_a_saved_post_counts_more_than_a_viewed_one(self):
        self.post(1, text=[1, 0])
        self.post(2, text=[0, 1])
        self.post(3, text=[1, 0], title="a")
        self.post(4, text=[0, 1], title="b")
        self.store.record_event(USER, 2, "VIEW")
        self.store.record_event(USER, 1, "SAVE")
        self.assertEqual(self.ids(), [3, 4])
        self.store.record_event(USER, 1, "UNSAVE")
        self.store.record_event(USER, 2, "SAVE")
        # post 1 was only saved, so after the unsave it is no longer history and may be recommended again
        self.assertEqual(self.ids(), [4, 3, 1])

    def test_a_heart_counts_between_a_view_and_a_save(self):
        self.post(1, text=[1, 0])
        self.post(2, text=[0, 1])
        self.post(3, text=[1, 0], title="a")
        self.post(4, text=[0, 1], title="b")
        self.store.record_event(USER, 2, "VIEW")
        self.store.record_event(USER, 1, "LIKE")
        self.assertEqual(self.ids(), [3, 4])
        self.store.record_event(USER, 2, "SAVE")
        self.assertEqual(self.ids(), [4, 3])
        self.store.record_event(USER, 1, "UNLIKE")
        # post 1 only had the heart, so without it the post is no longer history
        self.assertEqual(self.ids(), [4, 3, 1])

    def test_images_take_part_in_the_score(self):
        self.post(1, text=[1, 0], image=[1, 0])
        self.post(2, text=[1, 0], image=[1, 0], title="a")
        self.post(3, text=[1, 0], image=[0, 1], title="b")
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [2, 3])
        # with text only the two tie and the newer listing comes first
        self.assertEqual(self.ids(text_weight=1.0), [3, 2])

    def test_further_listings_of_one_product_go_to_the_end(self):
        self.post(1, text=[1, 0])
        self.post(2, text=[0.9, 0.1], model="XPS 13")
        self.post(3, text=[0.9, 0.1], model="xps 13")
        self.post(4, text=[0.5, 0.5], model="Latitude")
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [3, 4, 2])
        self.assertEqual(self.ids(limit=2), [3, 4])

    def test_without_vectors_category_and_brand_decide(self):
        self.post(1)
        self.post(2, brand="Sony", categorySlug="tai-nghe")
        self.post(3, title="khác")
        self.post(4, brand="Sony", categorySlug="tai-nghe", title="nữa")
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [3, 4, 2])

    def test_a_listing_without_a_vector_follows_those_with_one(self):
        self.post(1, text=[1, 0])
        self.post(2, text=[0, 1])
        self.post(3, title="khác")
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [2, 3])


class PhrasingTests(unittest.TestCase):
    def parsed(self, query):
        return [(item["name"], item["operator"], item["value"]) for item in parse_constraints(query)]

    def test_spoken_amounts(self):
        for query, amount in (("laptop 15 củ", 15_000_000), ("điện thoại không quá 5tr5", 5_500_000),
                              ("laptop dưới 1tr250", 1_250_000), ("laptop 5 củ 5", 5_000_000)):
            with self.subTest(query=query):
                self.assertEqual(self.parsed(query)[-1], ("price", "lte", amount))
        # "cũ" means used, not a million
        self.assertEqual(self.parsed("laptop 2015 cũ"), [("category", "eq", "laptop")])

    def test_phone_short_forms(self):
        self.assertEqual(self.parsed("đt xiaomi 8/128"), [
            ("category", "eq", "dien-thoai"), ("brand", "eq", "Xiaomi"),
            ("ramGb", "gte", 8), ("storageGb", "gte", 128),
        ])
        self.assertEqual(self.parsed("hỗ trợ 24/7"), [])

    def test_product_line_implies_the_kind_of_device_unless_it_names_an_accessory(self):
        self.assertEqual(self.parsed("macbook")[0], ("category", "eq", "laptop"))
        self.assertEqual(self.parsed("airpods")[0], ("category", "eq", "tai-nghe"))
        self.assertEqual(self.parsed("tai nghe cho iphone")[0], ("category", "eq", "tai-nghe"))
        self.assertNotIn(("category", "eq", "dien-thoai"), self.parsed("sạc cho iphone"))

    def test_taking_a_constraint_back(self):
        self.assertEqual(removed_constraints("bỏ giới hạn giá"), {"price"})
        self.assertEqual(removed_constraints("giá nào cũng được"), {"price"})
        self.assertEqual(removed_constraints("xóa hết điều kiện"), {"*"})
        self.assertEqual(removed_constraints("laptop giá 10 triệu"), set())


class ConversationTests(unittest.TestCase):
    def test_changing_the_kind_of_product_keeps_only_the_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = {"AI_DB_PATH": str(Path(directory) / "chat.sqlite3"), "AI_SERVICE_TOKEN": "test-token"}
            with patch.dict("os.environ", environment, clear=True), TestClient(create_app(), headers=HEADERS) as client:
                client.put("/v1/posts/1", json=POST)

                def say(message):
                    response = client.post("/v1/chat", json={"userId": USER, "sessionId": "s", "message": message})
                    return [item["name"] for item in sse_events(response)[0][1]]

                self.assertEqual(say("laptop Dell RAM 16GB dưới 20 triệu"), ["category", "brand", "ramGb", "price"])
                self.assertEqual(say("còn tai nghe chống ồn thì sao"), ["price", "category", "noiseCancelling"])
                self.assertEqual(say("bỏ giới hạn giá"), ["category", "noiseCancelling"])
                self.assertEqual(say("xóa hết điều kiện"), [])


if __name__ == "__main__":
    unittest.main()

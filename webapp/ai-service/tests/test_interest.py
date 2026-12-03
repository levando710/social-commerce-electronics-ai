import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from recommend.recommender import ContentRecommender
from settings import RecommendationConfig
from recommend.interest import Interest, chip_tier
from main import create_app
from store import Store
from test_api import HEADERS, POST


USER = 7
CATEGORY = {"name": "category", "operator": "eq", "value": "laptop"}
RAM_16 = {"name": "ramGb", "operator": "gte", "value": 16}


def laptop(ram=None, storage=None, cpu=None, price=10_000_000, **fields):
    specs = {key: value for key, value in (("ramGb", ram), ("storageGb", storage), ("cpu", cpu)) if value}
    return {"title": "Laptop", "categorySlug": "laptop", "price": price, "specs": specs, **fields}


class ChipTierTests(unittest.TestCase):
    def test_laptop_and_phone_chips(self):
        for cpu, tier in (("Core i3-1115G4", 2), ("Core i5-1135G7", 3), ("Intel Core i7-10750H", 4),
                          ("Intel Core i5-2520M", 2), ("i5 8350U", 3), ("AMD Ryzen 7", 4), ("Apple M1 8 nhân", 4),
                          ("Intel Celeron N4000", 1), ("Snapdragon 8 Gen 2", 5), ("Snapdragon 695", 2),
                          ("A15 Bionic", 5), ("Helio G99", 2), ("Chip lạ", None)):
            with self.subTest(cpu=cpu):
                self.assertEqual(chip_tier(laptop(cpu=cpu)), tier)

    def test_the_title_is_used_when_the_field_is_missing_and_headphones_have_no_chip(self):
        self.assertEqual(chip_tier(laptop(title="Dell i7-6600U 8GB")), 3)
        self.assertIsNone(chip_tier({"categorySlug": "tai-nghe", "title": "Sony i5"}))


class InterestTests(unittest.TestCase):
    def test_strong_machines_are_alike_and_weak_ones_are_not(self):
        interest = Interest([(laptop(16, 512, "i7-1185G7", 18_000_000), 1)], [])
        strong = interest.alike(laptop(16, 512, "i7-1165G7", 17_000_000))
        weak = interest.alike(laptop(4, 128, "Celeron N4000", 4_000_000))
        self.assertGreater(strong, 0.9)
        self.assertLess(weak, 0.2)
        self.assertLess(interest.alike(laptop(price=18_000_000)), 0.3)  # states nothing but the price

    def test_each_kind_of_device_is_compared_with_its_own_history(self):
        interest = Interest([(laptop(16, 512), 3), ({"categorySlug": "tai-nghe", "price": 500_000,
                                                     "specs": {"connectivity": "wireless"}}, 1)], [])
        self.assertEqual(interest.categories, {"laptop": 0.75, "tai-nghe": 0.25})
        wired = {"categorySlug": "tai-nghe", "price": 500_000, "specs": {"connectivity": "wired"}}
        self.assertEqual(interest.alike(wired), 0.5)
        self.assertEqual(interest.alike({"categorySlug": "dien-thoai", "price": 500_000, "specs": {}}), 0.0)

    def test_searches_count_conditions_and_keep_the_category_hard(self):
        interest = Interest([], [[CATEGORY, RAM_16]])
        self.assertEqual(interest.searched(laptop(16)), 1.0)
        self.assertEqual(interest.searched(laptop(8)), 0.5)
        self.assertEqual(interest.searched({"categorySlug": "dien-thoai", "specs": {"ramGb": 16}}), 0.0)


class RecommendationSignalTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(str(Path(directory.name) / "signals.sqlite3"))

    def put(self, post_id, post):
        self.store.put_post(post_id, {**post, "title": f"Bài {post_id}",
                                      "updatedAt": f"2026-11-26T10:{post_id:02d}:00Z"})

    def ids(self):
        recommender = ContentRecommender(self.store, {}, RecommendationConfig())
        return [post_id for post_id, _, _ in recommender.recommend(USER, 10)]

    def test_viewing_a_strong_machine_brings_strong_machines_first(self):
        self.put(1, laptop(16, 512, "i7-1185G7"))
        self.put(2, laptop(16, 512, "i7-1165G7"))
        self.put(3, laptop(4, 128, "Celeron N4000"))
        self.store.record_event(USER, 1, "VIEW")
        self.assertEqual(self.ids(), [2, 3])

    def test_a_search_alone_is_enough_to_rank(self):
        self.put(1, laptop(16))
        self.put(2, laptop(4))
        self.store.record_search(USER, [CATEGORY, RAM_16])
        self.assertEqual(self.ids(), [1, 2])

    def test_a_listing_asked_about_counts_as_history_and_more_than_a_view(self):
        self.put(1, {**laptop(16), "brand": "Dell"})
        self.put(2, {"categorySlug": "dien-thoai", "brand": "Apple", "specs": {}})
        self.put(3, {**laptop(16), "brand": "Dell"})
        self.put(4, {"categorySlug": "dien-thoai", "brand": "Apple", "specs": {}})
        self.store.record_event(USER, 1, "VIEW")
        self.store.record_event(USER, 2, "MESSAGE")
        self.assertEqual(self.ids(), [4, 3])

    def test_repeated_and_old_searches_are_bounded(self):
        for _ in range(3):
            self.store.record_search(USER, [CATEGORY])
        self.assertEqual(self.store.recent_searches(USER, 10), [[CATEGORY]])
        for ram in range(60):
            self.store.record_search(USER, [{**RAM_16, "value": ram}])
        self.assertEqual(len(self.store.recent_searches(USER, 100)), 50)
        self.assertEqual(self.store.recent_searches(USER, 1)[0][0]["value"], 59)


class SearchRecordingApiTests(unittest.TestCase):
    def test_keyword_assistant_and_chat_searches_are_recorded_without_the_words(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "api.sqlite3")
            environment = {"AI_DB_PATH": path, "AI_SERVICE_TOKEN": "test-token"}
            with patch.dict("os.environ", environment, clear=True), TestClient(create_app(), headers=HEADERS) as client:
                client.put("/v1/posts/1", json=POST)
                body = {"userId": USER, "query": "ram 16gb của Dell", "categorySlug": "laptop"}
                self.assertEqual(client.post("/v1/searches", json=body).status_code, 204)
                client.post("/v1/search", json={"userId": USER, "query": "tai nghe không dây"})
                client.post("/v1/search", json={"query": "điện thoại"})
                client.post("/v1/chat", json={"userId": USER, "sessionId": "s", "message": "macbook"})
                event = {"userId": USER, "postId": 1, "type": "MESSAGE"}
                self.assertEqual(client.post("/v1/events", json=event).status_code, 204)
            searches = Store(path).recent_searches(USER, 10)
            self.assertEqual([[item["name"] for item in search] for search in searches],
                             [["category", "brand", "ramGb"], ["category", "connectivity"], ["category", "brand"]])
            self.assertNotIn("của", str(searches))


if __name__ == "__main__":
    unittest.main()

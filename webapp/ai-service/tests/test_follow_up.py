import sqlite3
import tempfile
import unittest
from pathlib import Path

from search.embeddings import document_text
from search.retrieval import BM25Retriever
from search.follow_up import SessionText
from search.spec_text import spec_line
from store import Store


PRICE = {"name": "price", "operator": "lte", "value": 15_000_000}
PHONE = {"name": "category", "operator": "eq", "value": "dien-thoai"}
LAPTOP = {"name": "category", "operator": "eq", "value": "laptop"}


class SpecLineTests(unittest.TestCase):
    def test_known_fields_become_words(self):
        post = {"specs": {"ramGb": 12, "storageGb": 256.0, "color": "tím", "batteryHealth": 91, "screenInch": 6.1,
                          "noiseCancelling": True, "cpu": "Snapdragon 8 Gen 2", "flag": True, "empty": ""}}
        self.assertEqual(
            spec_line(post),
            "RAM 12GB, bộ nhớ 256GB, màn hình 6.1 inch, pin 91%, màu tím, chống ồn, cpu Snapdragon 8 Gen 2",
        )

    def test_no_specs_is_an_empty_line(self):
        self.assertEqual(spec_line({}), "")
        self.assertEqual(spec_line({"specs": None}), "")
        self.assertEqual(spec_line({"specs": {"ramGb": None, "noiseCancelling": False}}), "")

    def test_the_line_comes_before_the_description_in_the_encoded_text(self):
        post = {"title": "iPhone 14", "brand": "Apple", "model": "14", "description": "Máy đẹp",
                "categorySlug": "dien-thoai", "specs": {"ramGb": 6}}
        self.assertEqual(document_text(post), "iPhone 14\nApple\n14\nRAM 6GB\nMáy đẹp\nĐiện thoại")
        del post["specs"]
        self.assertEqual(document_text(post), "iPhone 14\nApple\n14\nMáy đẹp\nĐiện thoại")

    def test_keyword_search_reads_the_specs(self):
        posts = {
            1: {"title": "Điện thoại Samsung", "brand": "Samsung", "categorySlug": "dien-thoai",
                "specs": {"cpu": "Snapdragon"}, "updatedAt": "2026-11-01T00:00:00Z"},
            2: {"title": "Điện thoại Samsung", "brand": "Samsung", "categorySlug": "dien-thoai",
                "specs": {"cpu": "Exynos"}, "updatedAt": "2026-11-02T00:00:00Z"},
        }
        self.assertEqual([post_id for post_id, _ in BM25Retriever(posts).search("Snapdragon", 10)], [1])


class SessionTextTests(unittest.TestCase):
    def setUp(self):
        self.text = SessionText()

    def ask(self, message, new, merged, removed=frozenset(), user=1, session="s"):
        return self.text.query(user, session, message, new, removed, merged)

    def test_a_short_follow_up_keeps_the_description(self):
        self.assertEqual(self.ask("điện thoại màu tím chụp đẹp", [PHONE], [PHONE]), "điện thoại màu tím chụp đẹp")
        self.assertEqual(self.ask("dưới 15 triệu thôi", [PRICE], [PHONE, PRICE]),
                         "điện thoại màu tím chụp đẹp dưới 15 triệu thôi")
        # A second follow-up still carries the first description, not the first follow-up.
        self.assertEqual(self.ask("bỏ giới hạn giá", [], [PHONE], frozenset({"price"})),
                         "điện thoại màu tím chụp đẹp bỏ giới hạn giá")

    def test_a_new_description_replaces_the_old_one(self):
        self.ask("điện thoại màu tím chụp đẹp", [PHONE], [PHONE])
        self.assertEqual(self.ask("điện thoại pin trâu chơi game mượt", [PHONE], [PHONE]),
                         "điện thoại pin trâu chơi game mượt")
        self.assertEqual(self.ask("dưới 15 triệu", [PRICE], [PHONE, PRICE]), "điện thoại pin trâu chơi game mượt dưới 15 triệu")

    def test_another_category_starts_over(self):
        self.ask("điện thoại màu tím chụp đẹp", [PHONE], [PHONE])
        self.assertEqual(self.ask("laptop dưới 20 triệu", [LAPTOP, PRICE], [LAPTOP, PRICE]), "laptop dưới 20 triệu")

    def test_clearing_everything_starts_over(self):
        self.ask("điện thoại màu tím chụp đẹp", [PHONE], [PHONE])
        self.assertEqual(self.ask("bỏ hết điều kiện", [], [], frozenset({"*"})), "bỏ hết điều kiện")

    def test_a_message_with_no_constraint_is_a_new_description(self):
        self.ask("điện thoại màu tím chụp đẹp", [PHONE], [PHONE])
        self.assertEqual(self.ask("pin trâu", [], [PHONE]), "pin trâu")

    def test_sessions_do_not_mix_and_an_empty_message_is_left_alone(self):
        self.ask("điện thoại màu tím chụp đẹp", [PHONE], [PHONE])
        self.assertEqual(self.ask("dưới 15 triệu", [PRICE], [PRICE], session="other"), "dưới 15 triệu")
        self.assertEqual(self.ask("dưới 15 triệu", [PRICE], [PRICE], user=2), "dưới 15 triệu")
        self.assertEqual(self.ask("", [], [PHONE]), "")
        self.assertEqual(self.ask("dưới 15 triệu", [PRICE], [PHONE, PRICE]),
                         "điện thoại màu tím chụp đẹp dưới 15 triệu")

    def test_it_forgets_the_oldest_session_beyond_its_size(self):
        text = SessionText(size=2)
        for session in ("a", "b", "c"):
            text.query(1, session, "điện thoại màu tím chụp đẹp", [PHONE], frozenset(), [PHONE])
        self.assertEqual(text.query(1, "a", "dưới 15 triệu", [PRICE], frozenset(), [PHONE, PRICE]), "dưới 15 triệu")


class EventTimeTests(unittest.TestCase):
    def test_new_events_have_a_time_and_an_old_database_is_upgraded(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "old.sqlite3")
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE events (event_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, "
                           "post_id INTEGER NOT NULL, kind TEXT NOT NULL)")
                db.execute("INSERT INTO events (user_id, post_id, kind) VALUES (1, 2, 'VIEW')")
            store = Store(path)
            store.record_event(1, 3, "SAVE")
            Store(path)  # opening it again changes nothing
            with store.connection() as db:
                rows = db.execute("SELECT post_id, created_at FROM events ORDER BY event_id").fetchall()
            self.assertEqual(rows[0], (2, None))
            self.assertEqual(rows[1][0], 3)
            self.assertRegex(rows[1][1], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$")


class ChatFollowUpTests(unittest.TestCase):
    def test_the_chat_searches_a_follow_up_together_with_the_earlier_description(self):
        from unittest.mock import patch

        from fastapi.testclient import TestClient

        import main
        from test_api import HEADERS, POST

        with tempfile.TemporaryDirectory() as folder:
            environment = {"AI_DB_PATH": str(Path(folder) / "db.sqlite3"), "AI_SERVICE_TOKEN": "test-token",
                           "AI_PRICE_MODEL_DIR": folder}
            seen = []
            real = main._rank

            def spy(app, posts, vectors, query, *rest, **keywords):
                seen.append(query)
                return real(app, posts, vectors, query, *rest, **keywords)

            with patch.dict("os.environ", environment, clear=True), patch.object(main, "_rank", spy),                     TestClient(main.create_app()) as client:
                client.put("/v1/posts/1", headers=HEADERS, json=POST)
                for message in ("laptop Dell pin trâu", "dưới 8 triệu thôi", "xin chào"):
                    client.post("/v1/chat", headers=HEADERS, json={"userId": 1, "sessionId": "s", "message": message})
        self.assertEqual(seen, ["laptop Dell pin trâu", "laptop Dell pin trâu dưới 8 triệu thôi"])


if __name__ == "__main__":
    unittest.main()

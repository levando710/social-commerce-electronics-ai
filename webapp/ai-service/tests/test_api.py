import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from settings import RankingConfig
from main import create_app


HEADERS = {"X-AI-Token": "test-token"}
POST = {
    "title": "Laptop Dell cũ",
    "description": "Quảng cáo pin 100% và RAM 64GB",
    "categorySlug": "laptop",
    "brand": "Dell",
    "price": 7_000_000,
    "status": "AVAILABLE",
    "visibility": "PUBLIC",
    "updatedAt": "2026-11-26T10:00:00Z",
}


def sse_events(response):
    return [
        (event.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
        for event, data in (frame.splitlines() for frame in response.text.strip().split("\n\n"))
    ]


class ApiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.database_path = str(Path(temp.name) / "service.sqlite3")
        # No price models, whatever happens to be exported next to the sources.
        self.environment = {"AI_DB_PATH": self.database_path, "AI_SERVICE_TOKEN": "test-token",
                            "AI_PRICE_MODEL_DIR": temp.name}
        self.app = create_app()

    def test_authentication_and_ranking_version(self):
        version = RankingConfig.load().version
        with patch.dict("os.environ", self.environment, clear=True), TestClient(self.app) as client:
            health = client.get("/health")
            self.assertEqual(health.json(), {
                "status": "ok", "indexedPosts": 0, "mode": "template", "model": None, "priceCategories": [],
                "retrieval": {"channels": ["bm25"], "models": {}, "rankingVersion": version, "encoderStatus": "off"},
            })
            self.assertEqual(health.headers["X-Ranking-Version"], version)
            for headers in ({}, {"X-AI-Token": "wrong"}):
                response = client.post("/v1/search", headers=headers, json={"query": "Dell"})
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers["X-Ranking-Version"], version)
        with patch.dict("os.environ", {"AI_DB_PATH": self.database_path}, clear=True):
            with TestClient(self.app) as client:
                self.assertEqual(client.post("/v1/search", headers=HEADERS).status_code, 503)
                self.assertEqual(client.get("/health").status_code, 200)

    def test_authentication_with_a_proxy_path_prefix(self):
        with patch.dict("os.environ", self.environment, clear=True):
            with TestClient(self.app, root_path="/internal") as client:
                self.assertEqual(client.get("/internal/v1/recommendations?userId=1").status_code, 401)
                response = client.get("/internal/v1/recommendations?userId=1", headers=HEADERS)
                self.assertEqual(response.status_code, 200)

    def test_index_upserts_and_removes_ineligible_posts(self):
        with patch.dict("os.environ", self.environment, clear=True):
            with TestClient(self.app, headers=HEADERS) as client:
                self.assertEqual(client.put("/v1/posts/1", json=POST).status_code, 204)
                self.assertEqual(client.put("/v1/posts/1", json={**POST, "price": 8_000_000}).status_code, 204)
                self.assertEqual(client.get("/health").json()["indexedPosts"], 1)
                response = client.post("/v1/search", json={"query": "laptop dell RAM 16GB dưới 8tr"})
                self.assertEqual(response.status_code, 200)
                result = response.json()["results"][0]
                self.assertEqual(result["state"], "UNKNOWN")
                self.assertEqual(result["checks"][-1]["observed"], 8_000_000)
                for change in (
                    {"status": "SOLD"}, {"visibility": "FRIENDS"}, {"groupId": 3, "groupPrivacy": "PRIVATE"},
                    {"groupId": 3},
                ):
                    with self.subTest(change=change):
                        self.assertEqual(client.put("/v1/posts/1", json={**POST, **change}).status_code, 204)
                        self.assertEqual(client.post("/v1/search", json={"query": ""}).json()["results"], [])
                        self.assertEqual(client.put("/v1/posts/1", json=POST).status_code, 204)
                for _ in range(2):
                    self.assertEqual(client.delete("/v1/posts/1").status_code, 204)
                self.assertEqual(client.get("/health").json()["indexedPosts"], 0)

    def test_recommendations_use_views_and_saves_and_score_new_posts(self):
        with patch.dict("os.environ", self.environment, clear=True):
            with TestClient(self.app, headers=HEADERS) as client:
                client.put("/v1/posts/1", json=POST)
                client.put("/v1/posts/2", json={**POST, "updatedAt": "2026-11-26T11:00:00Z"})
                client.put("/v1/posts/3", json={
                    **POST, "categorySlug": "tai-nghe", "brand": "Sony", "updatedAt": "2026-11-26T12:00:00Z",
                })
                url = "/v1/recommendations?userId=7&limit=2"
                cold = client.get(url).json()["results"]
                self.assertEqual([entry["postId"] for entry in cold], [3, 2])
                self.assertIn("chưa có lịch sử", cold[0]["reason"])
                for kind in ("COMMENT", "SAVE"):
                    event = {"userId": 7, "postId": 1, "type": kind}
                    self.assertEqual(client.post("/v1/events", json=event).status_code, 204)
                self.assertEqual(client.get(url).json()["results"][0]["postId"], 2)
            with TestClient(create_app(), headers=HEADERS) as client:
                self.assertEqual(client.get(url).json()["results"][0]["postId"], 2)
                client.post("/v1/events", json={**event, "type": "UNSAVE"})
                self.assertEqual(client.get(url).json()["results"][0]["postId"], 3)
                client.post("/v1/events", json={**event, "type": "VIEW"})
                self.assertGreater(client.get(url).json()["results"][0]["score"], 0)

    def test_each_recommendation_names_the_basis_of_its_reason(self):
        with patch.dict("os.environ", self.environment, clear=True):
            with TestClient(self.app, headers=HEADERS) as client:
                client.put("/v1/posts/1", json=POST)
                client.put("/v1/posts/2", json={**POST, "updatedAt": "2026-11-26T11:00:00Z"})

                def bases(user_id):
                    reply = client.get(f"/v1/recommendations?userId={user_id}").json()
                    return {entry["postId"]: entry["basis"] for entry in reply["results"]}

                self.assertEqual(bases(7), {2: "newest", 1: "newest"})
                client.post("/v1/searches", json={"userId": 8, "query": "laptop dell"})
                self.assertEqual(bases(8), {2: "search", 1: "search"})

    def test_chat_evidence_session_restart_and_user_isolation(self):
        chat = {"userId": 7, "sessionId": "s", "message": "laptop Dell RAM 16GB từ 5 đến 8tr"}
        with patch.dict("os.environ", self.environment, clear=True):
            with TestClient(self.app, headers=HEADERS) as client:
                client.put("/v1/posts/1", json=POST)
                response = client.post("/v1/chat", json=chat)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["X-Ranking-Version"], RankingConfig.load().version)
                self.assertTrue(response.headers["Content-Type"].startswith("text/event-stream"))
                events = sse_events(response)
                self.assertEqual([event for event, _ in events[:2]], ["constraints", "results"])
                self.assertEqual([event for event, _ in events[-2:]], ["evidence", "done"])
                self.assertGreater(len(events[2:-2]), 1)
                self.assertTrue(all(event == "token" for event, _ in events[2:-2]))
                self.assertEqual(events[-1][1], {"mode": "template", "warnings": []})
                answer = "".join(data["text"] for _, data in events[2:-2])
                evidence = {entry["field"]: entry["value"] for entry in events[-2][1]}
                self.assertEqual(evidence["title"], POST["title"])
                self.assertEqual(evidence["price"], 7_000_000)
                self.assertIsNone(evidence["specs.ramGb"])
                self.assertIn("Tin đăng chưa ghi rõ RAM", answer)
                self.assertNotIn("64GB", answer)
                self.assertNotIn("100%", answer)
            with TestClient(create_app(), headers=HEADERS) as client:
                response = client.post("/v1/chat", json={**chat, "message": "under 9tr"})
                constraints, results = (data for _, data in sse_events(response)[:2])
                self.assertEqual([item for item in constraints if item["name"] == "price"], [
                    {"name": "price", "operator": "lte", "value": 9_000_000},
                ])
                self.assertEqual([item["name"] for item in constraints], ["category", "brand", "ramGb", "price"])
                self.assertEqual(results[0]["postId"], 1)
                other = client.post("/v1/chat", json={**chat, "message": "iPhone 13", "userId": 8})
                # another user does not inherit the session: only what this message says
                self.assertEqual([item["value"] for item in sse_events(other)[0][1]], ["dien-thoai", "Apple"])

    def test_concurrent_turns_keep_disjoint_constraints(self):
        with patch.dict("os.environ", self.environment, clear=True):
            with TestClient(self.app, headers=HEADERS) as client, ThreadPoolExecutor() as pool:
                def chat(message):
                    response = client.post("/v1/chat", json={"userId": 7, "sessionId": "s", "message": message})
                    self.assertEqual(response.status_code, 200)
                    return sse_events(response)[0][1]

                messages = ("laptop", "Dell", "RAM 16GB", "SSD 1TB", "pin trên 90%", "dưới 10tr")
                list(pool.map(chat, messages))
                self.assertEqual({item["name"] for item in chat("")}, {
                    "category", "brand", "ramGb", "storageGb", "batteryHealth", "price",
                })

    def test_key_without_model_keeps_template_mode(self):
        with patch.dict("os.environ", {**self.environment, "AI_LLM_API_KEY": "test"}, clear=True):
            with TestClient(self.app, headers=HEADERS) as client:
                self.assertEqual(client.get("/health").json()["mode"], "template")
                chat = {"userId": 7, "sessionId": "s", "message": ""}
                client.put("/v1/posts/1", json=POST)
                events = sse_events(client.post("/v1/chat", json=chat))
                self.assertEqual(events[-1], ("done", {"mode": "template", "warnings": []}))

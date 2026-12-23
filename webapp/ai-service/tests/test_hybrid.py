import base64
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from threading import Event
from time import monotonic
from unittest.mock import patch

import httpx
import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from search.embeddings import Embeddings
from search.ranking import rank_posts
from settings import RankingConfig
from search.encoders import EncoderConfig
from search.image_files import ImageFetcher, open_image
from search.retrieval import BM25Retriever
from listing.listing_warnings import listing_warnings
from main import create_app
from test_api import HEADERS, POST, sse_events


PUBLIC = "http://localhost:8080/files"
INTERNAL = "http://app:8080/files"
FRONT, BACK = f"{PUBLIC}/front.png", f"{PUBLIC}/back.png"
CONFIG = EncoderConfig.load()


class FakeEncoder:
    models = CONFIG.models

    def __init__(self):
        self.documents = []
        self.images = []

    def embed_document(self, text):
        self.documents.append(text)
        return self.vector("Dell" in text)

    def embed_query(self, query):
        return self.vector(True)

    def embed_image(self, data):
        self.images.append(data)
        return self.vector(data == BACK.encode())

    def embed_image_query(self, query):
        return self.vector(True)

    @staticmethod
    def vector(matches):
        return np.array([1, 0] if matches else [0, 1], dtype=np.float32)


class HybridTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = str(Path(directory.name) / "hybrid.sqlite3")
        self.environment = {"AI_DB_PATH": self.path, "AI_SERVICE_TOKEN": HEADERS["X-AI-Token"]}
        self.app = create_app()
        self.encoder = FakeEncoder()
        self.fetcher = ImageFetcher(PUBLIC, INTERNAL)

    def client(self, config=CONFIG, load=None):
        self.enter(patch.dict("os.environ", self.environment, clear=True))
        self.enter(patch.object(self.fetcher, "fetch", side_effect=lambda url, deadline: url.encode()))
        self.enter(patch(
            "main.Embeddings.create", return_value=Embeddings(config, self.encoder, self.fetcher, load),
        ))
        return self.enter(TestClient(self.app, headers=HEADERS))

    def enter(self, manager):
        value = manager.__enter__()
        self.addCleanup(manager.__exit__, None, None, None)
        return value

    def test_search_chat_reuse_and_remove_vectors(self):
        client = self.client()
        first = {**POST, "title": "Dell RAM 16GB", "specs": {"ramGb": 8}, "imageUrls": [FRONT, BACK]}
        self.assertEqual(client.put("/v1/posts/1", json=first).status_code, 204)
        client.put("/v1/posts/2", json={**POST, "title": "Acer", "brand": "Acer", "imageUrls": [FRONT]})
        client.put("/v1/posts/3", json={**first, "categorySlug": "dien-thoai"})
        with patch.object(self.encoder, "embed_image_query", wraps=self.encoder.embed_image_query) as image_query:
            hybrid = client.post("/v1/search", json={"query": "notebook"}).json()["results"]
        # The words are also matched against the listing photos, so a text-only question still cites a picture.
        image_query.assert_called_once_with("notebook")
        candidate = hybrid[0]
        self.assertEqual([item["postId"] for item in hybrid], [1, 2])
        self.assertEqual(candidate["channels"], {"bm25": None, "text": 1, "image": 1})
        # One satisfied requirement, plus the text and image share of the maximum RRF score at rank 1.
        self.assertAlmostEqual(candidate["score"], RankingConfig.load().a + 0.5 / 2.5)
        self.assertEqual(candidate["citedImage"], {"url": BACK})
        self.assertEqual([warning["field"] for warning in candidate["warnings"]], ["specs.ramGb"])
        health = client.get("/health").json()["retrieval"]
        self.assertEqual(health["channels"], ["bm25", "text", "image"])
        self.assertEqual(health["models"], {item.name: item.revision for item in CONFIG.models.values()})

        events = sse_events(client.post("/v1/chat", json={"userId": 3, "sessionId": "abc", "message": "notebook"}))
        self.assertEqual(events[1][1][0], candidate)
        answer = "".join(data["text"] for event, data in events if event == "token")
        self.assertIn("nên hỏi lại người bán", answer)
        self.assertNotIn(BACK, answer)

        client.put("/v1/posts/1", json={**first, "price": 8_000_000})
        self.assertEqual(len(self.encoder.documents), 3)
        self.assertEqual(len(self.encoder.images), 5)
        client.put("/v1/posts/1", json={**first, "title": "Đã sửa", "imageUrls": [FRONT]})
        self.assertEqual(len(self.encoder.documents), 4)
        self.assertEqual(len(self.encoder.images), 5)
        self.assertIn("Đã sửa", self.encoder.documents[-1])
        revised = client.post("/v1/search", json={"query": "notebook"}).json()["results"][0]
        self.assertEqual(revised["citedImage"], {"url": FRONT})
        self.assertEqual(revised["warnings"], [])
        client.delete("/v1/posts/1")
        _, vectors = self.app.state.store.search_data(self.app.state.embeddings.model_keys())
        self.assertTrue(all(post_id != 1 for rows in vectors.values() for post_id, _, _ in rows))

    def test_model_failure_falls_back_and_reports_health(self):
        def fail():
            raise RuntimeError("missing offline cache")

        client = self.client(load=fail)
        with self.assertLogs(level="WARNING"):
            self.assertEqual(client.put("/v1/posts/1", json=POST).status_code, 204)
        health = client.get("/health").json()["retrieval"]
        self.assertEqual(health["encoderStatus"], "error")
        self.assertEqual(health["channels"], ["bm25"])
        result = client.post("/v1/search", json={"query": "Dell"}).json()["results"][0]
        self.assertEqual(result["channels"], {"bm25": 1, "text": None, "image": None})
        self.assertIsNone(result["citedImage"])

    def test_chat_with_a_photo_searches_by_the_picture_as_its_own_channel(self):
        client = self.client()
        client.put("/v1/posts/1", json={**POST, "title": "Dell RAM 16GB", "imageUrls": [FRONT, BACK]})
        client.put("/v1/posts/2", json={**POST, "title": "Acer", "brand": "Acer", "imageUrls": [FRONT]})
        photo = base64.b64encode(BACK.encode()).decode()
        chat = {"userId": 3, "sessionId": "abc", "message": "", "image": photo}
        events = sse_events(client.post("/v1/chat", json=chat))
        first, second = events[1][1]
        # Only the picture asked: the words channels have no query. The best of a post's photos counts.
        self.assertEqual(first["postId"], 1)
        self.assertEqual(first["channels"], {"bm25": None, "text": None, "image": None, "photo": 1})
        self.assertEqual(second["channels"]["photo"], 2)
        self.assertEqual(first["citedImage"], {"url": BACK})
        self.assertEqual(events[-1], ("done", {"mode": "template", "warnings": []}))
        # Words and picture together: the words and the picture channels all give the leading listing a rank.
        both = sse_events(client.post("/v1/chat", json={**chat, "message": "notebook"}))[1][1][0]
        self.assertEqual(both["postId"], 1)
        self.assertEqual(both["channels"], {"bm25": None, "text": 1, "image": 1, "photo": 1})
        self.assertEqual(both["citedImage"], {"url": BACK})
        # A greeting with a picture is still a search.
        self.assertEqual(sse_events(client.post("/v1/chat", json={**chat, "message": "xin chào"}))[-1][1]["mode"],
                         "template")
        # With words alone, the words-to-image channel still ranks the listing.
        plain = sse_events(client.post("/v1/chat", json={**chat, "message": "notebook", "image": None}))[1][1][0]
        self.assertEqual(plain["channels"], {"bm25": None, "text": 1, "image": 1})

    def test_ranking_uses_constraints_when_all_available_weights_are_zero(self):
        posts = {1: POST}
        retriever = BM25Retriever(posts)
        config = RankingConfig.load().model_copy(update={"weights": {"bm25": 0}})
        constraints = [{"name": "category", "operator": "eq", "value": "laptop"}]
        with patch.object(retriever, "search", wraps=retriever.search) as search:
            result = rank_posts(posts, retriever, "Dell", constraints, 10, config)[0]
        search.assert_not_called()
        self.assertEqual(result["channels"], {"bm25": None, "text": None, "image": None})
        self.assertEqual(result["score"], config.a)

    def test_chat_rejects_a_photo_that_is_not_base64(self):
        client = self.client()
        chat = {"userId": 3, "sessionId": "abc", "message": "x"}
        for bad in ("not base64!", "", base64.b64encode(b"x" * (5 * 1024 * 1024 + 1)).decode()):
            with self.subTest(size=len(bad)):
                self.assertEqual(client.post("/v1/chat", json={**chat, "image": bad}).status_code, 422)

    def test_chat_with_a_photo_tells_when_the_picture_could_not_be_used(self):
        def fail():
            raise RuntimeError("missing offline cache")

        client = self.client(load=fail)
        with self.assertLogs(level="WARNING"):
            client.put("/v1/posts/1", json=POST)
        photo = base64.b64encode(b"picture").decode()
        events = sse_events(client.post("/v1/chat", json={"userId": 3, "sessionId": "a", "message": "Dell",
                                                          "image": photo}))
        self.assertEqual(events[-1][1]["warnings"], ["image_unavailable"])
        self.assertEqual(events[1][1][0]["channels"], {"bm25": 1, "text": None, "image": None})

    def test_image_cap_and_model_revision_invalidate_only_changed_vectors(self):
        client = self.client()
        urls = [f"{PUBLIC}/{index}.png" for index in range(5)]
        listing = {**POST, "imageUrls": urls}
        client.put("/v1/posts/1", json=listing)
        self.assertEqual(self.encoder.images, [url.encode() for url in urls[:4]])
        self.encoder.models = {**CONFIG.models, "text": replace(CONFIG.models["text"], revision="new-revision")}
        client.put("/v1/posts/1", json=listing)
        self.assertEqual(len(self.encoder.documents), 2)
        self.assertEqual(len(self.encoder.images), 4)
        _, previous = self.app.state.store.search_data({"text": CONFIG.models["text"].key})
        self.assertEqual(previous["text"], [])

    def test_late_embedding_cannot_overwrite_update_or_delete(self):
        client = self.client()
        for replacement in ({"status": "AVAILABLE", "visibility": "PUBLIC"}, None):
            with self.subTest(replacement=replacement), ThreadPoolExecutor() as pool:
                started, resume = Event(), Event()

                def blocked(text):
                    started.set()
                    resume.wait(5)
                    return self.encoder.vector(True)

                with patch.object(self.encoder, "embed_document", side_effect=blocked):
                    pending = pool.submit(client.put, "/v1/posts/1", json={**POST, "imageUrls": [BACK]})
                    try:
                        self.assertTrue(started.wait(5))
                        if replacement is None:
                            self.assertEqual(client.delete("/v1/posts/1").status_code, 204)
                        else:
                            self.assertEqual(client.put("/v1/posts/1", json=replacement).status_code, 204)
                    finally:
                        resume.set()
                    self.assertEqual(pending.result(5).status_code, 204)
                posts, vectors = self.app.state.store.search_data(self.app.state.embeddings.model_keys())
                self.assertEqual(1 in posts, replacement is not None)
                self.assertEqual(vectors, {"text": [], "image": []})

    def test_deadline_returns_while_inference_is_blocked(self):
        client = self.client(replace(CONFIG, index_budget=0.2))
        started, resume, finished = Event(), Event(), Event()

        def blocked(text):
            started.set()
            resume.wait(5)
            finished.set()
            return self.encoder.vector(True)

        with patch.object(self.encoder, "embed_document", side_effect=blocked), self.assertLogs(level="WARNING"):
            try:
                self.assertEqual(client.put("/v1/posts/1", json=POST).status_code, 204)
                self.assertTrue(started.is_set())
                self.assertFalse(finished.is_set())
                self.assertIn(1, self.app.state.store.posts())
            finally:
                resume.set()


class ImageAndWarningTests(unittest.TestCase):
    def test_urls_cannot_escape_file_route(self):
        fetcher = ImageFetcher(PUBLIC, INTERNAL)
        self.assertEqual(fetcher.internal_url(f"{PUBLIC}/2026/11/uuid.png"), f"{INTERNAL}/2026/11/uuid.png")
        for url in (
            f"{PUBLIC}/../foo.jpg", f"{PUBLIC}/%252e%252e/foo.jpg", f"{PUBLIC}/%2Ffoo.jpg",
            f"{PUBLIC}/x\\foo.jpg", f"{PUBLIC}//foo.jpg", f"{PUBLIC}/foo.jpg?redirect=1",
            f"{PUBLIC}2/foo.jpg", "http://localhost:8080@other/files/foo.jpg",
            "http://other/files/foo.jpg", "http://localhost:80/files/foo.jpg",
            "https://localhost:8080/files/foo.jpg",
        ):
            with self.subTest(url=url):
                self.assertIsNone(fetcher.internal_url(url))

    def test_only_uploaded_pictures_of_the_configured_cloud_are_allowed(self):
        cloud = "https://res.cloudinary.com/demo-cloud/image"
        picture = f"{cloud}/upload/v1/techswap/2026/12/uuid.jpg"
        fetcher = ImageFetcher(PUBLIC, INTERNAL, "demo-cloud")
        self.assertEqual(fetcher.internal_url(picture), picture)
        self.assertEqual(fetcher.internal_url(FRONT), f"{INTERNAL}/front.png")
        self.assertIsNone(ImageFetcher(PUBLIC, INTERNAL).internal_url(picture))
        for url in (
            f"{cloud}/fetch/http://app:8081/actuator", f"{cloud}/upload/../fetch/x.jpg",
            f"{cloud}/upload/v1/x.jpg?a=1", f"{cloud}/upload/v1/%2e%2e/x.jpg",
            "https://res.cloudinary.com/other/image/upload/v1/x.jpg",
            "https://res.cloudinary.com.evil.com/demo-cloud/image/upload/x.jpg",
            "http://res.cloudinary.com/demo-cloud/image/upload/v1/x.jpg",
        ):
            with self.subTest(url=url):
                self.assertIsNone(fetcher.internal_url(url))
        with self.assertRaises(ValueError):
            ImageFetcher(PUBLIC, INTERNAL, "demo/../other")

    def test_fetch_does_not_follow_redirects_or_accept_large_responses(self):
        fetcher = ImageFetcher(PUBLIC, INTERNAL)
        real_client = httpx.AsyncClient
        requests = []
        for response, error in (
            (httpx.Response(302, headers={"Location": "http://other/image.png"}), httpx.HTTPStatusError),
            (httpx.Response(200, headers={"Content-Type": "image/png", "Content-Length": "99999999"}), ValueError),
        ):
            def reply(request):
                requests.append(str(request.url))
                return response

            transport = httpx.MockTransport(reply)
            with patch("search.image_files.httpx.AsyncClient", side_effect=lambda **kw: real_client(transport=transport, **kw)):
                with self.assertRaises(error):
                    fetcher.fetch(FRONT, monotonic() + 2)
        self.assertEqual(requests, [f"{INTERNAL}/front.png"] * 2)

    def test_only_allowed_formats_and_pixel_cap(self):
        png = BytesIO()
        Image.new("RGB", (4, 4)).save(png, format="PNG")
        with open_image(png.getvalue()) as opened:
            self.assertEqual(opened.size, (4, 4))
        with patch("search.image_files.MAX_IMAGE_PIXELS", 15), self.assertRaises(ValueError):
            open_image(png.getvalue())
        gif = BytesIO()
        Image.new("RGB", (4, 4)).save(gif, format="GIF")
        with self.assertRaises(OSError):
            open_image(gif.getvalue())

    def test_webp_pixel_cap_is_checked_before_opening_decoder(self):
        for mode, options in (("RGB", {}), ("RGB", {"lossless": True}), ("RGBA", {})):
            with self.subTest(mode=mode, options=options):
                webp = BytesIO()
                Image.new(mode, (4, 4)).save(webp, format="WEBP", **options)
                with open_image(webp.getvalue()) as opened:
                    self.assertEqual(opened.size, (4, 4))
                with patch("search.image_files.MAX_IMAGE_PIXELS", 15), patch.object(Image, "open") as decoder:
                    with self.assertRaises(ValueError):
                        open_image(webp.getvalue())
                    decoder.assert_not_called()

    def test_warnings_are_conservative_and_listing_only(self):
        post = {
            "categorySlug": "dien-thoai", "condition": "LIKE_NEW", "price": 2_000_000,
            "specs": {"ramGb": 8, "storageGb": 512, "batteryHealth": 90, "screenInch": 6.1},
            "description": "RAM 96GB, 18 inch",
        }
        for title in ("8/256GB", "RAM 8GB SSD 512GB", "128GB / 256GB", "SSD 128GB, 256GB"):
            self.assertEqual(listing_warnings({**post, "title": title}), [])
        warnings = listing_warnings({**post, "condition": "NEW", "price": 20_000,
                                    "title": 'RAM 8GB SSD 256GB 6.7"'})
        self.assertEqual([warning["field"] for warning in warnings],
                         ["specs.storageGb", "specs.screenInch", "specs.batteryHealth", "price"])
        self.assertTrue(all("cần kiểm tra lại" in warning["message"] for warning in warnings))
        conflict = listing_warnings({**post, "title": "Điện thoại 128GB, giá 3 triệu"})
        self.assertEqual([warning["field"] for warning in conflict], ["specs.storageGb", "price"])
        impossible = listing_warnings({**post, "specs": {"ramGb": 100, "storageGb": 9999, "screenInch": 30}})
        self.assertEqual([warning["field"] for warning in impossible],
                         ["specs.ramGb", "specs.storageGb", "specs.screenInch"])

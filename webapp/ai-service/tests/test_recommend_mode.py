import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import create_app
from test_api import HEADERS, POST


class RecommendationModeTests(unittest.TestCase):
    def test_there_is_no_graph_model_so_every_request_is_answered_in_content_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = {"AI_DB_PATH": str(Path(directory) / "api.sqlite3"), "AI_SERVICE_TOKEN": "test-token"}
            with patch.dict("os.environ", environment, clear=True), TestClient(create_app(), headers=HEADERS) as client:
                client.put("/v1/posts/1", json=POST)
                # The web backend still asks for mode=graph; it must get a normal content answer, not an error.
                for query in ("", "&mode=graph", "&mode=content"):
                    reply = client.get(f"/v1/recommendations?userId=7{query}")
                    self.assertEqual((reply.status_code, reply.json()["mode"]), (200, "content"))
                self.assertEqual(client.get("/v1/recommendations?userId=7&mode=other").status_code, 422)


if __name__ == "__main__":
    unittest.main()

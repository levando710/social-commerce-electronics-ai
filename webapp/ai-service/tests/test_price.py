import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import create_app
from listing.price import PriceEstimator
from test_api import HEADERS


def write_model(directory, category="laptop"):
    """A median-of-similar-listings bundle, so the test needs no trained model."""
    folder = Path(directory) / category
    folder.mkdir(parents=True)
    meta = {
        "protocol": "test_prices", "baseline": {"dell|latitude|i5|8.0": [math.log(5_000_000), 30],
                                                "dell": [math.log(7_000_000), 300], "": [math.log(9_000_000), 900]},
        "brands": ["dell"], "lines": ["latitude"], "tokens": [], "features": ["brand", "line", "cpu_family", "ram_gb", "storage_gb"],
        "categorical": ["brand", "line", "cpu_family"], "range_log": [math.log(0.8), math.log(1.25)],
        "range_coverage": 0.6, "median_ape": 0.15, "support": {"dell|latitude": 30, "dell": 300}, "trained_rows": 900,
    }
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


class PriceEstimatorTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        write_model(self.directory.name)
        self.estimator = PriceEstimator.load(self.directory.name)

    def estimate(self, **post):
        return self.estimator.estimate({"categorySlug": "laptop", "title": "Dell Latitude i5 8GB", "brand": "Dell",
                                        "condition": "GOOD", **post})

    def test_price_range_and_support_of_a_known_line(self):
        result = self.estimate()
        self.assertEqual((result["price"], result["low"], result["high"]), (5_000_000, 4_000_000, 6_250_000))
        self.assertEqual((result["similarCount"], result["warnings"]), (30, []))
        self.assertEqual(result["missingSpecs"], ["storageGb"])

    def test_estimates_with_missing_brand_line_and_specs(self):
        result = self.estimate(title="Laptop cũ cần bán", brand="Khác")
        self.assertTrue(result["enough"])
        self.assertEqual(result["price"], 9_000_000)
        self.assertEqual(result["missingSpecs"], ["cpuFamily", "ramGb", "storageGb"])
        self.assertEqual(result["warnings"], ["unknown_brand", "unknown_model"])

    def test_specs_without_a_known_line_are_enough_and_said(self):
        result = self.estimate(title="Dell i5 8GB 256GB", condition="POOR")
        self.assertTrue(result["enough"])
        self.assertEqual((result["warnings"], result["similarCount"]), (["unknown_model", "poor_condition"], 0))

    def test_a_price_written_in_the_post_changes_nothing(self):
        self.assertEqual(self.estimate(description="bán 99 triệu, giá 99.000.000đ")["price"], 5_000_000)

    def test_a_weak_model_is_called_rough(self):
        path = Path(self.directory.name) / "laptop" / "meta.json"
        meta = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps({**meta, "median_ape": 0.33}), encoding="utf-8")
        result = PriceEstimator.load(self.directory.name).estimate(
            {"categorySlug": "laptop", "title": "Dell Latitude i5 8GB", "brand": "Dell"})
        self.assertEqual(result["warnings"], ["rough_category"])

    def test_a_category_without_a_model(self):
        self.assertEqual(self.estimate(categorySlug="tai-nghe"), {"available": False})


class PriceApiTests(unittest.TestCase):
    def test_endpoint_and_health(self):
        with tempfile.TemporaryDirectory() as directory:
            write_model(directory)
            environment = {"AI_DB_PATH": str(Path(directory) / "api.sqlite3"), "AI_SERVICE_TOKEN": "test-token",
                           "AI_PRICE_MODEL_DIR": directory}
            with patch.dict("os.environ", environment, clear=True), TestClient(create_app(), headers=HEADERS) as client:
                self.assertEqual(client.get("/health").json()["priceCategories"], ["laptop"])
                body = {"categorySlug": "laptop", "title": "Dell Latitude i5 8GB", "brand": "Dell", "specs": {}}
                self.assertTrue(client.post("/v1/price-estimate", json=body).json()["available"])
                sparse = {"categorySlug": "laptop", "title": "Laptop cũ cần bán"}
                result = client.post("/v1/price-estimate", json=sparse).json()
                self.assertTrue(result["enough"])
                self.assertEqual(result["price"], 9_000_000)
                self.assertEqual(client.post("/v1/price-estimate", json={**body, "title": ""}).status_code, 422)
                self.assertEqual(client.post("/v1/price-estimate", json=body, headers={"X-AI-Token": "no"}).status_code, 401)


if __name__ == "__main__":
    unittest.main()

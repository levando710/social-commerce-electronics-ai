import argparse
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from phone_assistant.features import build_group_features as module
from phone_assistant.recommendation.recsys_data import InteractionData, load_features, sha256


class FakeEncoder:
    def __init__(self, dimensions):
        self.dimensions = dimensions

    def encode(self, values, **_):
        return np.stack([np.eye(self.dimensions, dtype=np.float32)[len(str(v)) % self.dimensions] for v in values])


def fake_fetch(product):
    if product["parent_asin"] == "C":
        return {"item_id": "C", "status": "failed", "errors": ["gone"]}, None
    return {"item_id": product["parent_asin"], "status": "ok"}, "picture"


def write_split(folder):
    folder.mkdir()
    rows = {"train": [("u", "A")], "validation": [("u", "B")], "test": [("u", "C")]}
    for name, pairs in rows.items():
        (folder / f"{name}.jsonl").write_text(
            "".join(json.dumps({"user_id": u, "item_id": i}) + "\n" for u, i in pairs), encoding="utf-8")
    # file order differs from the item index order on purpose
    (folder / "products.jsonl").write_text("".join(
        json.dumps({"parent_asin": item, "title": f"item {item}", "details": {"Brand": "x"}, "price": 1}) + "\n"
        for item in ("C", "A", "B")), encoding="utf-8")
    (folder / "id_maps.json").write_text(json.dumps({"users": {"u": 0}, "items": {"A": 0, "B": 1, "C": 2}}), encoding="utf-8")
    names = [*(f"{n}.jsonl" for n in rows), "products.jsonl", "id_maps.json"]
    (folder / "manifest.json").write_text(
        json.dumps({"artifacts_sha256": {name: sha256(folder / name) for name in names}}), encoding="utf-8")


class GroupFeatureTest(unittest.TestCase):
    def test_sharded_build_is_resumable_and_accepted_by_the_loader(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            split, work, output = root / "split", root / "work", root / "features"
            write_split(split)
            work.mkdir()
            products = module.load_products(split)
            self.assertEqual([p["parent_asin"] for p in products], ["A", "B", "C"])
            self.assertNotIn("price", products[0])
            encoders = {"text": FakeEncoder(384), "clip": FakeEncoder(512)}
            args = argparse.Namespace(batch_size=2, workers=2, max_failed=1.0)
            module.build_shard(work, 0, products[:2], encoders, args, fake_fetch)
            self.assertTrue(module.shard_done(work, 0))
            self.assertFalse(module.shard_done(work, 1))
            module.build_shard(work, 1, products[2:], encoders, args, fake_fetch)
            contract = {"split_manifest_sha256": sha256(split / "manifest.json")}
            self.assertEqual(module.finalize(work, output, products, 2, contract)["images"], 2)
            arrays, _ = load_features(output, InteractionData(split))
            self.assertEqual(list(arrays["image_mask"]), [True, True, False])
            self.assertEqual(float(np.abs(arrays["image"][2]).sum()), 0.0)
            np.testing.assert_allclose(np.linalg.norm(arrays["text"], axis=1), 1, atol=1e-5)

    def test_a_shard_with_too_many_failed_images_is_not_saved(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary)
            encoders = {"text": FakeEncoder(384), "clip": FakeEncoder(512)}
            args = argparse.Namespace(batch_size=2, workers=2, max_failed=0.2)
            with self.assertRaises(RuntimeError):
                module.build_shard(work, 0, [{"parent_asin": "C", "title": "c"}], encoders, args, fake_fetch)
            self.assertFalse(module.shard_done(work, 0))

    def test_an_interrupted_finalize_can_be_repeated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            split, work, output = root / "split", root / "work", root / "features"
            write_split(split)
            work.mkdir()
            products = module.load_products(split)
            encoders = {"text": FakeEncoder(384), "clip": FakeEncoder(512)}
            module.build_shard(work, 0, products, encoders, argparse.Namespace(batch_size=2, workers=2, max_failed=1.0), fake_fetch)
            leftover = output.with_name("features.partial")
            leftover.mkdir()
            (leftover / "features.npz").write_bytes(b"half")
            module.finalize(work, output, products, 3, {})
            self.assertTrue((output / "manifest.json").exists())
            self.assertFalse(leftover.exists())

    def test_bad_image_records_fail_alone(self):
        for images in ([None], [{"large": "https://[broken"}]):
            record, picture = module.download({"parent_asin": "A", "images": images}, attempts=1)
            self.assertEqual((record["status"], picture), ("failed", None))

    def test_pictures_are_shrunk_and_placeholders_rejected(self):
        from PIL import Image

        def png(size):
            buffer = io.BytesIO()
            Image.new("RGBA", size).save(buffer, "PNG")
            return buffer.getvalue()

        self.assertEqual(module.decode(png((900, 1800))).size, (448, 896))
        with self.assertRaises(ValueError):
            module.decode(png((1, 1)))

    def test_large_rendition_is_tried_before_high_resolution(self):
        product = {"images": [{"variant": "MAIN", "hi_res": "https://m.media-amazon.com/h.jpg",
                               "large": "https://m.media-amazon.com/l.jpg"}]}
        self.assertEqual(module.preferred_urls(product)[0], "https://m.media-amazon.com/l.jpg")


if __name__ == "__main__":
    unittest.main()

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from phone_assistant.data.preparation import build_group_catalog as module


def product(asin, *path, **extra):
    return {"parent_asin": asin, "categories": list(path), "title": "", **extra}


class GroupCatalogTest(unittest.TestCase):
    def test_group_comes_from_exact_path_elements_not_accessories(self):
        self.assertEqual(module.group_of(product("a", "Cell Phones & Accessories", "Cell Phones")), "phone")
        self.assertIsNone(module.group_of(product("b", "Cell Phones & Accessories", "Accessories")))
        self.assertIsNone(module.group_of(product("c", "Electronics", "Computers & Accessories", "Laptop Accessories")))
        self.assertEqual(module.group_of(product("d", "Electronics", "Computers & Tablets", "Laptops")), "laptop")
        self.assertEqual(module.group_of(product("e", "Electronics", "Audio", "Headphones & Earbuds", "On-Ear")), "headphones")
        self.assertIsNone(module.group_of(product("f")))

    def test_filter_keeps_group_items_once_and_handles_escaped_ampersand(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)
            rows = [product("h1", "Electronics", "Headphones & Earbuds", images=[{"large": "u"}]),
                    product("h1", "Electronics", "Headphones & Earbuds"), product("x", "Electronics", "Cables")]
            text = "\n".join(json.dumps(r) for r in rows).replace("&", "\\u0026") + "\n"
            (source / "meta_Electronics.jsonl").write_text(text, encoding="utf-8")
            result = module.filter_metadata(source)
            self.assertEqual(result["kept"], {"headphones": 1})
            kept = module.read_group(source / "groups/headphones.jsonl")
            self.assertEqual((kept[0]["parent_asin"], kept[0]["image_url"]), ("h1", "u"))

    def test_k_core_removes_users_and_items_iteratively(self):
        pairs = {("u1", "i1"), ("u1", "i2"), ("u2", "i1"), ("u2", "i2"), ("u3", "i3"), ("u3", "i1")}
        self.assertEqual(module.k_core(pairs, 2), {"interactions": 4, "users": 2, "items": 2})
        self.assertEqual(module.k_core(pairs, 3), {"interactions": 0, "users": 0, "items": 0})

    def test_attribute_coverage_separates_structured_fields_from_text(self):
        products = [{"title": "Laptop 8GB RAM", "details": {}},
                    {"title": "Laptop", "details": {"RAM": "16 GB"}},
                    {"title": "Laptop", "details": {"Program Version": "1"}}]
        coverage = module.attribute_coverage("laptop", products)["ram"]
        self.assertEqual(coverage, {"structured_field": 0.333, "field_or_text": 0.667})


if __name__ == "__main__":
    unittest.main()

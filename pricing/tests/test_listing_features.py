"""Price removal, damage detection and spec parsing of the shared listing features. No training."""

import importlib
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
features = importlib.import_module("phone_pricing.features.listing_features")


class PriceRemovalTests(unittest.TestCase):
    def test_written_prices_are_removed(self):
        for text in ("Dell giá 5tr9", "giá bán: 13.590.000đ", "chỉ 350k", "còn 12 triệu", "1,2 củ", "5900000"):
            with self.subTest(text=text):
                cleaned = features.remove_prices(text)
                self.assertNotRegex(cleaned, r"\d{3}|\d\s*(?:tr|triệu|củ|k)")

    def test_specs_that_look_like_numbers_survive(self):
        text = "i7-13700K 16GB 512GB 15.6 inch 144Hz màn 2K RTX 4060 pin 5000mAh"
        self.assertEqual(features.remove_prices(text), text)


class DamageTests(unittest.TestCase):
    def test_dead_units_are_found(self):
        for text in ("Xác Huawei Matebook hư mainboard", "bán xác cho ai cần", "Sony MDR đứt dây",
                     "samsung s21 sọc màn", "máy không lên nguồn", "tai trái không nghe được"):
            with self.subTest(text=text):
                self.assertTrue(features.is_broken(text))

    def test_harmless_wording_is_not_damage(self):
        for text in ("màu sắc chính xác", "xác thực gương mặt", "kiểm tra và xác nhận", "không bị sọc màn",
                     "bảo hành hư gì đổi nấy", "nói ko với máy icloud ẩn", "chưa từng rơi vỡ",
                     "nghe hay như tai nghe mới", "dùng như pin mới", "xác còn đẹp", "không lo hỏng tai nghe"):
            with self.subTest(text=text):
                self.assertFalse(features.is_broken(text))


class ExtractionTests(unittest.TestCase):
    def laptop(self, title, **specs):
        return features.extract({"category": "laptop", "title": title, "brand": "dell", "specs": specs})

    def test_laptop_specs_from_the_title(self):
        row = self.laptop("Dell G15 i7-12700H 16GB/512GB RTX 3060 15.6 inch FHD")
        self.assertEqual((row["cpu_family"], row["cpu_generation"], row["cpu_suffix"]), ("i7", 12.0, "h"))
        self.assertEqual((row["ram_gb"], row["storage_gb"], row["screen_inch"]), (16.0, 512.0, 15.6))
        self.assertEqual((row["gpu_class"], row["gpu_number"], row["resolution"]), ("rtx", 3060.0, "fhd"))

    def test_form_fields_win_over_the_title(self):
        row = self.laptop("Dell Latitude 8GB/256GB", ramGb=16, storageGb=1024)
        self.assertEqual((row["ram_gb"], row["storage_gb"]), (16.0, 1024.0))

    def test_apple_chip_and_unknown_values(self):
        row = features.extract({"category": "laptop", "title": "MacBook Air M2", "brand": "apple"})
        self.assertEqual((row["cpu_family"], row["cpu_generation"]), ("m", 2.0))
        self.assertTrue(math.isnan(row["ram_gb"]))

    def test_headphone_kind_and_phone_storage(self):
        row = features.extract({"category": "headphones", "title": "Tai nghe Sony WH-1000XM5 chống ồn"})
        self.assertEqual((row["kind"], row["noise_cancelling"]), ("over_ear", 1.0))
        row = features.extract({"category": "phone", "title": "iPhone 14 Pro 8/256GB lock", "brand": "apple"})
        self.assertEqual((row["storage_gb"], row["ram_gb"], row["locked"]), (256.0, 8.0, 1.0))

    def test_product_line_and_brand(self):
        lines = {"thinkpad x1", "thinkpad x1 carbon", "major iv"}
        self.assertEqual(features.product_line("lenovo", "ThinkPad X1 Carbon Gen 11", "", lines), "thinkpad x1 carbon")
        self.assertEqual(features.product_line("marshall", "", "Tai nghe Marshall Major IV đen", lines), "major iv")
        self.assertEqual(features.product_line("dell", "", "Dell cũ", lines), "unknown")
        self.assertEqual(features.normalize_brand("Khác", "Tai nghe Sony cũ", {"sony"}), "sony")


if __name__ == "__main__":
    unittest.main()

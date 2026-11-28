"""Collector regression tests: synthetic product responses only, no network."""
import csv
import importlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
collector = importlib.import_module("phone_pricing.data.get_listings")


def ad(number=1, **values):
    return {"list_id": number, "subject": "Dell Latitude 7490 i5-8350U RAM 8GB SSD 256GB",
            "body": "May dung binh thuong, khong loi. Bao hanh 3 thang.", "price": 5000000,
            "region_name": "Ha Noi", **values}


def row(number=1, **values):
    return collector.extract_listing("laptop", ad(number, **values), {"pc_brand": "Dell"}, {})


class CollectorTests(unittest.TestCase):
    def test_privacy_removes_contacts_and_address_preserves_product_text(self):
        text = "RAM 16GB\nZalo: 0912.345.678 abc@example.com https://zalo.me/0912345678\nDia chi: 12 Nguyen Trai\nSSD 512GB"
        cleaned = collector.redact(text)
        for secret in ("0912", "abc@", "https://", "12 Nguyen Trai"):
            self.assertNotIn(secret, cleaned)
        self.assertIn("RAM 16GB\n", cleaned)
        self.assertTrue(cleaned.endswith("SSD 512GB"))
        mixed = collector.redact("Tai nghe Sony - giao dich tai 12 Nguyen Trai")
        self.assertTrue(mixed.startswith("Tai nghe Sony - "))
        self.assertNotIn("12 Nguyen Trai", mixed)
        self.assertEqual(collector.redact("Dell Latitude 7490 16/512 dep gia re"), "Dell Latitude 7490 16/512 dep gia re")
        self.assertNotIn("Nguyen Trai", collector.redact("12/5 Nguyen Trai"))
        ordinary = "Ngo\u1ea1i quan \u0111\u1eb9p, ph\u01b0\u01a1ng th\u1ee9c Bluetooth, qu\u1ea3n l\u00fd pin, t\u1ea7n s\u1ed1 2,4 GHz"
        self.assertEqual(collector.redact(ordinary), ordinary)

    def test_param_brand_preferred_generic_falls_back_title(self):
        self.assertEqual(collector.extract_listing("laptop", ad(subject="Dell 7490"), {"pc_brand": "HP"}, {})["brand"], "HP")
        fallback = collector.extract_listing("headphones", ad(subject="Tai nghe Soundcore Liberty 4", price=1500000),
                                             {"auvi_brand": "Khac"}, {})
        self.assertEqual((fallback["brand"], fallback["brand_source"]), ("Anker", "title"))
        self.assertEqual(collector.extract_listing("headphones", ad(subject="Tai nghe ABC"), {}, {})["brand_source"], "unknown")

    def test_flags_negations_and_hypothetical_warranty(self):
        self.assertTrue(collector.quality_clean(row(body="Khong loi, khong hong. Bao hanh neu loi doi tra.")))
        self.assertTrue(row(body="May hong ban xac")["is_broken"])
        self.assertTrue(row(subject="Can mua Dell 7490")["is_wanted"])
        self.assertTrue(row(subject="Pin Dell Latitude")["is_accessory"])
        fake = collector.extract_listing("headphones", ad(subject="Tai nghe AirPods Pro rep 1:1"), {}, {})
        self.assertTrue(fake["is_suspected_fake"])
        original = collector.extract_listing("headphones", ad(subject="Tai nghe AirPods", body="Khong phai hang gia, khong fake"), {}, {})
        self.assertFalse(original["is_suspected_fake"])
        accented = "CPU 6 l\u00f5i, camera h\u1ed3ng ngo\u1ea1i, ti\u1ec7n l\u1ee3i, tr\u1ea3 l\u1eddi. Kh\u00f4ng b\u1ecb li\u1ec7t ph\u00edm."
        self.assertFalse(row(body=accented)["is_broken"])

    def test_price_absolute_placeholders_and_relative(self):
        for price in (0, -1, 1000, 123456, 499999, 150000001, float("nan")):
            self.assertTrue(row(price=price)["price_suspicious"])
        rows = [row(n, price=5000000) for n in range(5)] + [row(6, price=26000000)]
        collector.mark_relative_prices(rows)
        self.assertTrue(rows[-1]["price_suspicious"])
        self.assertTrue(all(not item["price_suspicious"] for item in rows[:-1]))

    def test_explicit_specs_missing_conflicting_and_ranges(self):
        result = row()
        self.assertEqual((result["ram_gb"], result["storage_gb"]), (8, 256))
        self.assertEqual(result["cpu"], "i5-8350u")
        self.assertEqual(collector.parse_number("15 - 16.9 inch"), "")
        self.assertEqual(collector.parse_number("<128 GB", units=True), "")
        self.assertEqual(collector.parse_number("1 TB", units=True), 1024)
        result = collector.extract_listing("laptop", ad(), {"pc_ram": "16 GB"}, {})
        self.assertEqual(result["ram_gb"], "")
        self.assertIn("ram_gb", json.loads(result["source_parameters"])["conflicts"])
        result = row(subject="Dell 15/16 inch", body="")
        self.assertEqual(result["ram_gb"], "")

    def test_headphone_features_no_inference_and_negative_box(self):
        result = collector.extract_listing("headphones", ad(subject="Tai nghe Sony WH-1000XM4", body="Bluetooth, khong con hop, pin 12h, non-ANC"), {}, {})
        self.assertEqual(result["model"], "wh-1000xm4")
        self.assertEqual(result["type"], "")
        self.assertFalse(result["has_box"])
        self.assertFalse(result["noise_cancelling"])
        self.assertEqual(result["battery_hours"], 12)

    def test_hard_final_brand_cap_and_floor_when_possible(self):
        stock = {"Dell": 10000, "HP": 1000, "Apple": 1000, "Asus": 1000, "Acer": 1000, "LG": 20}
        allocation = collector.balanced_allocation(stock, collector.LAPTOP_TARGETS, 8000)
        count = sum(allocation.values())
        self.assertTrue(count > 0)
        for brand, value in allocation.items():
            self.assertLessEqual(value, count * collector.BRAND_CAP)
            if stock[brand] >= 300:
                self.assertGreaterEqual(value, 300)
        self.assertEqual(allocation["LG"], 20)
        self.assertEqual(sum(collector.balanced_allocation({"Apple": 1000, "Sony": 100}, {}, 4000).values()), 0)

    def test_model_round_robin_keeps_diversity(self):
        rows = []
        for brand in ("Dell", "HP", "Apple", "Asus", "Acer"):
            for model in range(10):
                for number in range(3):
                    item = row(len(rows) + 1)
                    item.update(brand=brand, model=f"model {model}")
                    rows.append(item)
        selected = collector.select_balanced("laptop", rows, maximum=100)
        self.assertEqual(len(selected), 100)
        counts = collector.Counter((r["brand"], r["model"]) for r in selected)
        self.assertTrue(all(value == 2 for value in counts.values()))

    def test_dedup_id_signature_and_atomic_resume_partial_page(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.db"
            store = collector.Store(path)
            first = store.save_page("laptop", "page", [row(1), row(2)], 0, 50, max_new=1)
            self.assertEqual(len(first), 1)
            self.assertEqual(store.stream("page")[0], 0)
            store.close()
            store = collector.Store(path)
            # Same title/price/model with different IDs is still a duplicate.
            self.assertEqual(len(store.save_page("laptop", "page", [row(1), row(2)], 0, 50)), 0)
            self.assertEqual(len(store.rows("laptop")), 1)
            self.assertEqual(len(store.save_page("laptop", "new", [row(3, price=6000000)], 0, 1)), 1)
            self.assertTrue(store.stream("new")[2])
            store.close()

    def test_round_robin_visits_every_brand_before_second_page(self):
        class FakeClient:
            def __init__(self):
                self.requests = 0
                self.calls = []

            def listings(self, params):
                self.requests += 1
                self.calls.append(params)
                return {"ads": []}

        options = {"pc_brand": [{"id": str(i), "value": name} for i, name in enumerate(collector.LAPTOP_TARGETS)]}
        book = collector.Codebook({"options": {"laptop": options}, "extra": {}})
        client = FakeClient()
        with tempfile.TemporaryDirectory() as directory:
            store = collector.Store(Path(directory) / "state.db")
            collector.collect(store, book, client, Path(directory), ("laptop",), 0)
            first_round = client.calls[:len(collector.LAPTOP_TARGETS)]
            self.assertEqual(len({call.get("pc_brand") for call in first_round}), len(collector.LAPTOP_TARGETS))
            store.close()

    def test_csv_has_single_bom_and_no_unknown_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            collector.write_csv(path, "laptop", [row(1)])
            collector.write_csv(path, "laptop", [row(2)], append=True)
            self.assertEqual(path.read_bytes().count(b"\xef\xbb\xbf"), 1)
            with path.open(encoding="utf-8-sig", newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 2)
            self.assertNotIn("account_id", path.read_text(encoding="utf-8-sig"))

    def test_dry_run_no_network_or_files(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(collector.requests.Session, "get", side_effect=AssertionError("network")):
            destination = Path(directory) / "not-created"
            self.assertEqual(collector.main(["--dry-run", "--output-dir", str(destination)]), 0)
            self.assertFalse(destination.exists())

    def test_dependent_brand_options_do_not_leak_from_other_subtype(self):
        book = collector.Codebook({"options": {"headphones": {"auvi_brand": [
            {"id": "1", "value": "Sony", "parent": ["auvi_type", "1"]},
            {"id": "35", "value": "Apple", "parent": ["auvi_type", "4"]}]}}, "extra": {}})
        self.assertEqual(dict(collector.brand_codes(book, "headphones")), {"Apple": ["35"]})
        self.assertEqual(book.label("headphones", "auvi_brand", 1, {"auvi_type": 4}), "")

    def test_os_lock_released_and_second_writer_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "collector.lock"
            with collector.collection_lock(path):
                with self.assertRaises(collector.CollectionStopped):
                    with collector.collection_lock(path):
                        self.fail("second writer acquired the lock")
            with collector.collection_lock(path):
                self.assertTrue(path.exists())

    def test_headphone_source_subtype_and_accessory_with_leading_symbol(self):
        result = collector.extract_listing("headphones", ad(subject="Sony WH-1000XM4", body="", auvi_type=4), {}, {})
        self.assertFalse(result["is_accessory"])
        result = collector.extract_listing("headphones", ad(subject="* Op tai nghe AirPods", auvi_type=4), {}, {})
        self.assertTrue(result["is_accessory"])

    def test_service_boilerplate_not_broken_but_disclosure_is(self):
        self.assertFalse(row(body="Nhan sua chua AirPods: sua loi ket noi, loi chong on.")["is_broken"])
        self.assertTrue(row(body="Hien bi loi chong on, con lai binh thuong.")["is_broken"])

    def test_refresh_retains_timestamps_and_reapplies_privacy(self):
        previous = row(body="Dia chi . 12 Nguyen Trai\nRAM 8GB")
        previous["listed_at"] = "2026-11-01T00:00:00+00:00"
        refreshed = collector.refresh_rows("laptop", [previous])[0]
        self.assertEqual(refreshed["listed_at"], previous["listed_at"])
        self.assertEqual(refreshed["scraped_at"], previous["scraped_at"])
        self.assertNotIn("12 Nguyen Trai", refreshed["body"])

    def test_partial_page_resume_keeps_unconsumed_unique_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.db"
            store = collector.Store(path)
            records = [row(1), row(2, price=6000000)]
            self.assertEqual(len(store.save_page("laptop", "page", records, 0, 50, max_new=1)), 1)
            self.assertEqual(store.stream("page")[0], 0)
            store.close()
            store = collector.Store(path)
            self.assertEqual(len(store.save_page("laptop", "page", records, 0, 50)), 1)
            self.assertEqual(len(store.rows("laptop")), 2)
            self.assertEqual(store.stream("page")[0], 50)
            store.close()

    def test_foreign_existing_csv_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset_laptop.csv"
            path.write_bytes(b"user-existing-content")
            with self.assertRaises(collector.CollectionStopped):
                collector.main(["--category", "laptop", "--output-dir", directory, "--finalize-only"])
            self.assertEqual(path.read_bytes(), b"user-existing-content")

    def test_main_resume_repairs_csv_and_finalizes_without_network(self):
        class FakeClient:
            requests = 0

            def __init__(self, *args):
                pass

            def listings(self, params):
                self.requests += 1
                return {"ads": [ad(1), ad(2, price=6000000)]}

            def close(self):
                pass

        book = collector.Codebook({"options": {"laptop": {"pc_brand": [{"id": "5", "value": "Dell"}]}}, "extra": {}})
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()):
            args = ["--category", "laptop", "--output-dir", directory, "--limit", "1"]
            with patch.object(collector, "Client", FakeClient), patch.object(collector.Codebook, "load", return_value=book):
                self.assertEqual(collector.main(args), 0)
                path = Path(directory) / "dataset_laptop.csv"
                path.write_bytes(b"interrupted CSV mirror")
                self.assertEqual(collector.main(args), 0)
            with path.open(encoding="utf-8-sig", newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 2)
            with patch.object(collector.requests.Session, "get", side_effect=AssertionError("network")):
                self.assertEqual(collector.main(args + ["--finalize-only"]), 0)

    def test_relative_price_filter_is_idempotent(self):
        rows = [row(n, price=5000000) for n in range(5)] + [row(6, price=26000000)]
        collector.mark_relative_prices(rows)
        first = [r["flag_reasons"] for r in rows]
        collector.mark_relative_prices(rows)
        self.assertEqual(first, [r["flag_reasons"] for r in rows])

    def test_http_stops_on_forbidden_and_bounded_rate_limit(self):
        for status, expected in ((403, 1), (429, 3)):
            client = collector.Client(delay=0)
            response = Mock(status_code=status, headers={}, elapsed=Mock(total_seconds=lambda: 0))
            with patch.object(client.session, "get", return_value=response) as request, patch.object(collector.time, "sleep"):
                with self.assertRaises(collector.CollectionStopped):
                    client.get("https://example.invalid")
                self.assertEqual(request.call_count, expected)
            client.close()

    def test_detail_codebook_caches_only_allowlisted_product_labels(self):
        book = collector.Codebook({"options": {"laptop": {}}, "extra": {}})
        response = Mock()
        response.json.return_value = {"parameters": [{"id": "elt_condition", "value": "used"},
                                                     {"id": "account_name", "value": "PRIVATE"}]}
        client = Mock()
        client.get.return_value = response
        self.assertEqual(book.labels("laptop", ad(elt_condition=2), client)["elt_condition"], "used")
        book.labels("laptop", ad(elt_condition=2), client)
        self.assertEqual(client.get.call_count, 1)
        self.assertNotIn("PRIVATE", json.dumps(book.data))

    def test_reindex_rebuilds_dedup_after_parser_change(self):
        with tempfile.TemporaryDirectory() as directory:
            store = collector.Store(Path(directory) / "state.db")
            first, second = row(1), row(2)
            second["model"] = "formerly separate spelling"
            store.save_page("laptop", "page", [first, second], 0, 2)
            self.assertEqual(len(store.rows("laptop")), 2)
            second["model"] = first["model"]
            store.reindex_rows("laptop", [first, second])
            self.assertEqual(len(store.rows("laptop")), 1)
            store.close()

    def test_national_duplicate_pages_do_not_hide_deeper_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            store = collector.Store(Path(directory) / "state.db")
            for offset in (0, 50, 100):
                store.save_page("laptop", "national", [row(1)], offset, 50, exhaust_on_duplicates=False)
            self.assertFalse(store.stream("national")[2])
            store.close()

    def test_wireless_negation_and_explicit_warranty_months(self):
        result = collector.extract_listing("headphones", ad(subject="Tai nghe Sony", body="Khong co day, Bluetooth, pin 8 tieng"),
                                             {"elt_warranty": "3 thang"}, {})
        self.assertEqual(result["connectivity"], "wireless")
        self.assertEqual(result["battery_hours"], 8)
        self.assertEqual(result["warranty_months"], 3)

    def test_internal_and_public_listing_ids_stay_distinct_on_refresh(self):
        result = collector.extract_listing("laptop", ad(456, ad_id=123, category=5030), {}, {})
        self.assertEqual(result["ad_id"], "123")
        self.assertEqual(json.loads(result["source_parameters"])["listing_id"], "456")
        refreshed = collector.refresh_rows("laptop", [result])[0]
        self.assertEqual(refreshed["ad_id"], "123")
        self.assertEqual(json.loads(refreshed["source_parameters"])["listing_id"], "456")

    def test_auxiliary_category_requires_headphone_identity_in_title(self):
        result = collector.extract_listing("headphones", ad(subject="May choi game", body="Tang tai nghe", category=5060), {}, {})
        self.assertTrue(result["is_accessory"])
        refreshed = collector.refresh_rows("headphones", [result])[0]
        self.assertTrue(refreshed["is_accessory"])

    def test_auxiliary_stream_is_not_starved_by_completed_national_streams(self):
        book = collector.Codebook({"options": {"headphones": {"auvi_brand": [{"id": "36", "value": "Khac"}]}}, "extra": {}})
        with tempfile.TemporaryDirectory() as directory:
            store = collector.Store(Path(directory) / "state.db")
            for params in collector.make_streams(book, "headphones", "other"):
                if "q" not in params and "region_v2" not in params:
                    store.save_page("headphones", "headphones:" + json.dumps(params, sort_keys=True), [], 0, 0)
            plan = collector.next_stream(store, book, "headphones", "other")
            self.assertEqual(plan[1]["cg"], 5060)
            store.close()

    def test_unverified_privacy_recheck_is_not_a_fake_defect_flag(self):
        item = row()
        source = json.loads(item["source_parameters"])
        source["privacy_review"] = "source_unavailable_for_recheck"
        item["source_parameters"] = json.dumps(source)
        self.assertTrue(collector.quality_clean(item))
        self.assertFalse(collector.training_eligible(item))
        self.assertEqual(collector.select_balanced("laptop", [item]), [])
        self.assertFalse(collector.training_eligible(collector.refresh_rows("laptop", [item])[0]))

    def test_observed_headphone_accessories_and_bundles(self):
        for title in ("Cap tai nghe Sony MUC-M12SB1", "Gia treo tai nghe Razer", "Doc sac tai nghe OPPO",
                      "Nut tai nghe SpinFit", "Phu kien dien thoai sac tai nghe", "Ban phim va tai nghe",
                      "Vo tai nghe Apple AirPods", "De sac tai nghe", "Bo dung cu ve sinh tai nghe"):
            with self.subTest(title=title):
                item = collector.extract_listing("headphones", ad(subject=title), {}, {})
                self.assertTrue(item["is_accessory"])
        item = collector.extract_listing("headphones", ad(subject="Combo tai nghe + Chuot"), {}, {})
        self.assertTrue(item["price_suspicious"])
        item = collector.extract_listing("headphones", ad(subject="C\u1eb7p tai nghe Sony", body=""), {}, {})
        self.assertFalse(item["is_accessory"])

    def test_fake_filter_distinguishes_prices_brands_reply_and_guarantees(self):
        ordinary = ("X\u1ea3 h\u00e0ng gi\u00e1 t\u1ed1t, ch\u00ednh h\u00e3ng gi\u00e1 r\u1ebb. H\u00e3ng gia c\u00f4ng Wistron.\n"
                    "N\u00f3i kh\u00f4ng v\u1edbi h\u00e0ng gi\u1ea3, h\u00e0ng nh\u00e1i.\n"
                    "Ho\u00e0n ti\u1ec1n n\u1ebfu ph\u00e1t hi\u1ec7n h\u00e0ng gi\u1ea3 h\u00e0ng nh\u00e1i.\n"
                    "Rep nhanh inbox. Fake h\u00e0ng ng\u00e0n tr\u00ecnh duy\u1ec7t. B\u1ea3o h\u00e0nh 1:1.")
        self.assertFalse(row(body=ordinary)["is_suspected_fake"])
        self.assertTrue(row(body="Hang rep 1:1, bao hanh 3 thang")["is_suspected_fake"])
        self.assertTrue(row(body="Hang rep1:1, bao hanh 3 thang")["is_suspected_fake"])
        self.assertTrue(row(body="Khong ban hang fake, nhung con nay la hang rep")["is_suspected_fake"])


if __name__ == "__main__":
    unittest.main()

import unittest

from assistant.answers import answer_results
from search import catalog
from search.constraints import SATISFIED, UNKNOWN, VIOLATED, check_constraint


def phone(title, brand="Apple", model=None, specs=None, category="dien-thoai"):
    return {"categorySlug": category, "title": title, "brand": brand, "model": model, "specs": specs or {}}


def check(post, name, operator, value):
    return check_constraint(post, {"name": name, "operator": operator, "value": value})


class CatalogFileTest(unittest.TestCase):
    def test_every_model_has_a_source_a_known_brand_and_known_fields(self):
        entries = catalog.load()
        self.assertGreaterEqual(len(entries), 50)
        self.assertEqual(len({entry.id for entry in entries}), len(entries))
        allowed = {"cpu", "ramGb", "screenInch", "chipTier", "noiseCancelling", "wireless", *catalog.FIELD_LABELS}
        for entry in entries:
            self.assertTrue(entry.sources, entry.id)
            self.assertTrue(all(url.startswith("https://") for url in entry.sources), entry.id)
            self.assertTrue(entry.aliases and entry.brand, entry.id)
            self.assertFalse(set(entry.specs) - allowed, entry.id)


class MatchTest(unittest.TestCase):
    def matched(self, post):
        entry = catalog.match(post)
        return entry.id if entry else None

    def test_a_model_is_found_by_its_name_in_the_title_or_the_model_field(self):
        self.assertEqual(self.matched(phone("iPhone 14 128GB màu tím, zin 100%")), "apple-iphone-14")
        self.assertEqual(self.matched(phone("Máy đẹp 128GB", model="iPhone 14")), "apple-iphone-14")
        self.assertEqual(self.matched(phone("iPhone 13 Pro 256GB than chì")), "apple-iphone-13-pro")
        self.assertEqual(self.matched(phone("Samsung Galaxy A54 5G 128GB tím", brand="Samsung")), "samsung-galaxy-a54-5g")

    def test_a_variant_that_the_catalogue_does_not_hold_is_not_taken_for_the_base_model(self):
        for title in ("iPhone 12 Pro Max 128GB", "iPhone 13 Plus", "iPhone 11 Plus"):
            self.assertIsNone(self.matched(phone(title)), title)
        self.assertIsNone(self.matched(phone("Galaxy S24 FE 128GB", brand="Samsung")))
        self.assertIsNone(self.matched(phone("Xiaomi Redmi Note 12 Turbo", brand="Xiaomi")))
        self.assertIsNone(self.matched(phone("Xiaomi Redmi Note 12S", brand="Xiaomi")))

    def test_the_longest_name_wins(self):
        self.assertEqual(self.matched(phone("Xiaomi Redmi Note 12 5G 128GB", brand="Xiaomi")), "xiaomi-redmi-note-12-5g")
        self.assertEqual(self.matched(phone("Xiaomi Redmi Note 12 4G", brand="Xiaomi")), "xiaomi-redmi-note-12-4g")
        self.assertEqual(self.matched(phone("Xiaomi Redmi Note 12 xanh", brand="Xiaomi")), "xiaomi-redmi-note-12")

    def test_category_and_brand_must_agree(self):
        self.assertIsNone(self.matched(phone("iPhone 14", category="laptop")))
        self.assertIsNone(self.matched(phone("iPhone 14 giá rẻ", brand="Samsung")))
        # a seller who left the brand out ("Khác" or empty) is judged by the model name alone
        self.assertEqual(self.matched(phone("iPhone 14 128GB", brand="Khác")), "apple-iphone-14")
        self.assertEqual(self.matched(phone("iPhone 14 128GB", brand=None)), "apple-iphone-14")


class CheckTest(unittest.TestCase):
    def test_a_spec_the_seller_left_out_comes_from_the_model_and_says_so(self):
        result = check(phone("iPhone 14 128GB"), "panelType", "eq", "OLED")
        self.assertEqual((result["state"], result["observed"], result["basis"]), (SATISFIED, "OLED", "catalog"))
        result = check(phone("Galaxy S23 256GB", brand="Samsung"), "refreshHz", "gte", 90)
        self.assertEqual((result["state"], result["observed"], result["basis"]), (SATISFIED, 120, "catalog"))
        result = check(phone("iPhone 14 128GB"), "refreshHz", "gte", 90)
        self.assertEqual((result["state"], result["observed"]), (VIOLATED, 60))

    def test_the_sellers_own_value_wins_and_carries_no_catalogue_mark(self):
        post = phone("iPhone 14 128GB", specs={"panelType": "LCD"})
        result = check(post, "panelType", "eq", "OLED")
        self.assertEqual(result["state"], VIOLATED)
        self.assertNotIn("basis", result)

    def test_without_a_known_model_or_a_known_value_it_stays_unknown(self):
        for post, name in ((phone("Điện thoại lạ", brand="Khác"), "panelType"),
                           (phone("iPhone 12 Pro Max"), "panelType"),
                           (phone("Xiaomi Redmi Note 12", brand="Xiaomi"), "panelType")):
            result = check(post, name, "eq", "OLED")
            self.assertEqual(result["state"], UNKNOWN, post["title"])
            self.assertNotIn("basis", result)

    def test_the_chip_of_a_model_gives_its_tier(self):
        result = check(phone("Galaxy S23 256GB", brand="Samsung"), "chipTier", "gte", 4)
        self.assertNotEqual(result["state"], UNKNOWN)

    def test_the_answer_evidence_marks_what_came_from_the_catalogue(self):
        post = phone("iPhone 14 128GB")
        result = {"postId": 1, "checks": [check(post, "panelType", "eq", "OLED"), check(post, "price", "lte", 5)],
                  "warnings": []}
        posts = {1: {**post, "price": 9_000_000}}
        evidence = answer_results(posts, [result])[0].evidence
        marked = {row["field"]: row.get("basis") for row in evidence}
        self.assertEqual(marked["specs.panelType"], "catalog")
        self.assertIsNone(marked.get("price"))


if __name__ == "__main__":
    unittest.main()

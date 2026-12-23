import unittest

from pydantic import ValidationError

from search.constraints import check_constraint, parse_constraints
from assistant.answers import TemplateAnswerGenerator, answer_results
from search.ranking import rank_posts
from search.retrieval import BM25Retriever
from settings import RankingConfig


def constraints_by_name(query):
    return [(item["name"], item["operator"], item["value"]) for item in parse_constraints(query)]


class ConstraintTests(unittest.TestCase):
    def test_vietnamese_with_and_without_diacritics(self):
        expected = [
            ("category", "eq", "dien-thoai"),
            ("brand", "eq", "Samsung"),
            ("batteryHealth", "gte", 90),
            ("screenInch", "eq", 6.1),
            ("price", "lte", 10_000_000),
        ]
        for query in (
            "điện thoại Samsung pin trên 90% màn hình 6,1 inch dưới 10 triệu",
            "dien thoai Samsung pin tren 90% man hinh 6,1 inch duoi 10 trieu",
        ):
            with self.subTest(query=query):
                self.assertEqual(constraints_by_name(query), expected)

    def test_price_ranges_and_bounds(self):
        for query in ("từ 5 đến 8tr", "between 5 and 8 million", "giá 5.000.000 đến 8.000.000"):
            with self.subTest(query=query):
                self.assertEqual(constraints_by_name(query), [
                    ("price", "gte", 5_000_000), ("price", "lte", 8_000_000),
                ])
        self.assertEqual(constraints_by_name("under 500k"), [("price", "lte", 500_000)])
        self.assertEqual(constraints_by_name("trên 5 triệu dưới 8 triệu"), [
            ("price", "gte", 5_000_000), ("price", "lte", 8_000_000),
        ])
        self.assertEqual(constraints_by_name("budget <= 1.5m"), [("price", "lte", 1_500_000)])

    def test_ram_and_storage_numbers_stay_with_their_labels(self):
        for query in ("ram 16GB SSD 512GB", "16GB ram 512GB SSD", "SSD 512GB RAM 16GB"):
            with self.subTest(query=query):
                self.assertCountEqual(constraints_by_name(query), [
                    ("ramGb", "gte", 16), ("storageGb", "gte", 512),
                ])
        self.assertEqual(constraints_by_name("ổ cứng 1.5TB"), [("storageGb", "gte", 1536)])
        self.assertEqual(constraints_by_name("1TB"), [("storageGb", "gte", 1024)])
        self.assertEqual(constraints_by_name("iPhone 13 in Hanoi 256GB"),
                         [("category", "eq", "dien-thoai"), ("brand", "eq", "Apple")])
        self.assertEqual(constraints_by_name("RAM 16GB"), [("ramGb", "gte", 16)])
        self.assertEqual(constraints_by_name("storage 256GB"), [("storageGb", "gte", 256)])

    def test_punctuation_after_values_and_hyphenated_screen_size(self):
        self.assertEqual(constraints_by_name("RAM 16GB, SSD 512GB, pin trên 90%, 15-inch, giá 500000."), [
            ("ramGb", "gte", 16), ("storageGb", "gte", 512), ("batteryHealth", "gte", 90),
            ("screenInch", "eq", 15), ("price", "lte", 500_000),
        ])

    def test_headphone_constraints_in_both_languages(self):
        self.assertEqual(constraints_by_name("tai nghe không dây không chống ồn"), [
            ("category", "eq", "tai-nghe"), ("connectivity", "eq", "wireless"),
            ("noiseCancelling", "eq", False),
        ])
        self.assertEqual(constraints_by_name("wired headphones with noise cancellation"), [
            ("category", "eq", "tai-nghe"), ("connectivity", "eq", "wired"),
            ("noiseCancelling", "eq", True),
        ])


class RankingTests(unittest.TestCase):
    def test_invalid_coefficients(self):
        config = RankingConfig.load().model_dump()
        for b, c in ((-0.1, 0.3), (0.1, 0.1), (0.2, 0.1)):
            with self.subTest(b=b, c=c), self.assertRaises(ValidationError):
                RankingConfig.model_validate({**config, "b": b, "c": c})

    def test_bm25_matches_unaccented_query(self):
        posts = {1: {"title": "Điện thoại đẹp"}, 2: {"title": "Laptop đẹp"}}
        matches = BM25Retriever(posts).search("dien thoai", limit=1)
        self.assertEqual([post_id for post_id, _ in matches], [1])
        self.assertGreater(matches[0][1], 0)

    def test_weighted_rrf_and_worst_state(self):
        posts = {
            1: {"price": 7_000_000, "specs": {"ramGb": 16}},
            2: {"price": 7_000_000, "specs": {}},
            3: {"price": 9_000_000, "specs": {}},
        }

        class TestRetriever:
            def search(self, query, limit):
                return [(3, 100), (2, 50), (1, 1)][:limit]

        config = RankingConfig(version="test", a=0.1, b=0.2, c=0.3, k0=10, weights={"bm25": 2})
        results = rank_posts(posts, TestRetriever(), "", parse_constraints("ram 16gb dưới 8tr"), 3, config)
        self.assertEqual([result["postId"] for result in results], [1, 2, 3])
        self.assertEqual([result["state"] for result in results], ["SATISFIED", "UNKNOWN", "VIOLATED"])
        for result, expected in zip(results, (11/13 + 0.2, 11/12 + 0.1 - 0.2, 1 - 0.2 - 0.3)):
            self.assertAlmostEqual(result["score"], expected)
        self.assertEqual(results[1]["checks"][0], {
            "name": "ramGb", "required": ">= 16", "observed": None, "state": "UNKNOWN", "source": None,
        })
        self.assertEqual(results[0]["checks"][0]["source"], "specs.ramGb")

    def test_no_constraint_means_no_state(self):
        posts = {1: {"title": "Laptop Dell", "categorySlug": "laptop", "specs": {}},
                 2: {"title": "Tai nghe Sony", "categorySlug": "tai-nghe", "specs": {}}}
        config = RankingConfig(version="test", a=0.1, b=0.2, c=0.3, k0=10, weights={"bm25": 1})
        results = rank_posts(posts, BM25Retriever(posts), "hôm nay thời tiết thế nào", [], 10, config)
        self.assertEqual(len(results), 2)
        # nothing was asked, so nothing may be shown as verified
        self.assertEqual([result["state"] for result in results], [None, None])
        constrained = rank_posts(posts, BM25Retriever(posts), "laptop", parse_constraints("laptop"), 10, config)
        self.assertEqual([result["state"] for result in constrained], ["SATISFIED"])


class EverydayPhrasingTest(unittest.TestCase):
    def parsed(self, query):
        return [(c["name"], c["operator"], c["value"]) for c in parse_constraints(query)]

    def test_a_refused_brand_is_a_not_equal_constraint_never_the_opposite(self):
        self.assertEqual(self.parsed("điện thoại không phải của samsung"),
                         [("category", "eq", "dien-thoai"), ("brand", "ne", "Samsung")])
        self.assertEqual(self.parsed("laptop dell không lấy hp"),
                         [("category", "eq", "laptop"), ("brand", "eq", "Dell"), ("brand", "ne", "HP")])

    def test_a_refused_colour_is_a_not_equal_constraint(self):
        self.assertEqual(self.parsed("điện thoại không phải màu trắng dưới 15 triệu"),
                         [("category", "eq", "dien-thoai"), ("color", "ne", "trắng"), ("price", "lte", 15_000_000)])

    def test_a_need_for_performance_becomes_ram_and_chip_criteria(self):
        self.assertEqual(self.parsed("máy khoẻ để chơi game dưới 10 triệu"),
                         [("ramGb", "gte", 8), ("chipTier", "gte", 4), ("price", "lte", 10_000_000)])
        # The shopper's own RAM figure is kept; headphones have no chip.
        self.assertEqual(self.parsed("laptop chơi game ram 16gb"),
                         [("category", "eq", "laptop"), ("ramGb", "gte", 16), ("chipTier", "gte", 4), ("gpuDiscrete", "eq", True)])
        self.assertEqual(self.parsed("tai nghe chơi game"), [("category", "eq", "tai-nghe")])

    def test_approximate_price_is_a_range_and_a_bare_price_is_a_budget(self):
        self.assertEqual(self.parsed("laptop khoảng 10 triệu")[1:],
                         [("price", "gte", 8_500_000), ("price", "lte", 11_500_000)])
        self.assertEqual(self.parsed("laptop 10 triệu")[1:], [("price", "lte", 10_000_000)])

    def test_product_line_implies_the_maker(self):
        self.assertIn(("brand", "eq", "Apple"), self.parsed("tìm iphone 14 pro max"))

    def test_things_not_sold_here_are_not_read_as_a_device(self):
        for query in ("ốp lưng cho điện thoại iphone", "phone case", "tìm đồng hồ thông minh", "máy tính bảng"):
            self.assertEqual(self.parsed(query), [("category", "eq", "ngoai-pham-vi")], query)

    def test_a_device_mentioned_with_its_charger_is_still_the_device(self):
        self.assertEqual(self.parsed("laptop còn đủ bộ sạc"), [("category", "eq", "laptop")])


class ColorTest(unittest.TestCase):
    def colour(self, query):
        return next((c["value"] for c in parse_constraints(query) if c["name"] == "color" and c["operator"] == "eq"),
                    None)

    def test_colour_needs_the_word_mau_in_vietnamese(self):
        self.assertEqual(self.colour("điện thoại màu tím"), "tím")
        self.assertEqual(self.colour("dien thoai mau xanh duong"), "xanh dương")
        self.assertEqual(self.colour("pink headphones"), "hồng")
        for query in ("tìm laptop", "laptop giá đến 10 triệu, do mình cần gấp", "không phải màu đen"):
            self.assertIsNone(self.colour(query), query)

    def test_the_seller_colour_decides_the_state(self):
        def state(required, observed):
            post = {"categorySlug": "dien-thoai", "specs": {"color": observed} if observed else {}}
            return check_constraint(post, {"name": "color", "operator": "eq", "value": required})["state"]

        self.assertEqual(state("tím", "Tím"), "SATISFIED")
        self.assertEqual(state("xám", "Than chì"), "SATISFIED")
        self.assertEqual(state("tím", "Đen"), "VIOLATED")
        self.assertEqual(state("tím", None), "UNKNOWN")
        self.assertEqual(state("xanh lá", "Xanh"), "UNKNOWN")


class AnswerHonestyTest(unittest.TestCase):
    def answer(self, posts, query):
        constraints = parse_constraints(query)
        config = RankingConfig.load()
        results = rank_posts(posts, BM25Retriever(posts), query, constraints, 10, config)
        return results, "".join(TemplateAnswerGenerator().generate(query, answer_results(posts, results)))

    def post(self, title, category, price):
        return {"title": title, "categorySlug": category, "price": price, "specs": {}, "updatedAt": None}

    def test_other_categories_are_not_offered(self):
        results, text = self.answer({1: self.post("Laptop cũ", "laptop", 250_000)}, "tai nghe không dây")
        self.assertEqual(results, [])
        self.assertIn("Hiện chưa có bài đăng nào", text)
        results, text = self.answer({1: self.post("Laptop cũ", "laptop", 250_000)}, "ốp lưng iphone")
        self.assertEqual(results, [])
        self.assertIn("chỉ mua bán điện thoại, laptop và tai nghe", text)

    def test_a_post_over_budget_is_said_to_be_over_budget(self):
        results, text = self.answer({1: self.post("Laptop XPS", "laptop", 18_100_000)}, "laptop dưới 12 triệu")
        self.assertEqual(results[0]["state"], "VIOLATED")
        self.assertIn("Chưa có bài nào khớp hết", text)
        self.assertIn("Chưa đạt: giá 18,1 triệu, bạn cần tối đa 12 triệu", text)
        self.assertNotIn("#", text)

    def test_posts_that_meet_everything_are_introduced_alone(self):
        posts = {1: self.post("Rẻ", "laptop", 9_000_000), 2: self.post("Đắt", "laptop", 20_000_000)}
        _, text = self.answer(posts, "laptop dưới 12 triệu")
        self.assertIn("Mình tìm được 1 bài đáp ứng đủ yêu cầu", text)
        self.assertNotIn("Đắt", text)

import unittest

from search.constraints import SATISFIED, UNKNOWN, VIOLATED, check_constraint, parse_constraints
from assistant.answers import _failed
from assistant.llm import SYSTEM_PROMPT
from search.ranking import rank_posts
from search.retrieval import BM25Retriever
from settings import RankingConfig



def state(post, **constraint):
    return check_constraint({"categorySlug": "dien-thoai", "specs": {}, **post}, constraint)["state"]


NOT_SAMSUNG = {"name": "brand", "operator": "ne", "value": "Samsung"}
NOT_WHITE = {"name": "color", "operator": "ne", "value": "trắng"}
STRONG = {"name": "chipTier", "operator": "gte", "value": 4}


class EitherBrandTest(unittest.TestCase):
    def brands(self, query):
        return [(c["operator"], c["value"]) for c in parse_constraints(query) if c["name"] == "brand"]

    def test_either_brand_requires_neither(self):
        for query in ("laptop Dell hoặc HP", "laptop dell or hp", "laptop Dell, HP", "laptop dell/hp dưới 10 triệu"):
            self.assertEqual(self.brands(query), [], query)

    def test_single_and_refused_brand_unchanged(self):
        self.assertEqual(self.brands("laptop Dell"), [("eq", "Dell")])
        self.assertEqual(self.brands("laptop Dell không phải HP"), [("eq", "Dell"), ("ne", "HP")])


class NotEqualTest(unittest.TestCase):
    def test_brand(self):
        self.assertEqual(state({"brand": "Samsung"}, **NOT_SAMSUNG), VIOLATED)
        self.assertEqual(state({"brand": "Apple"}, **NOT_SAMSUNG), SATISFIED)
        self.assertEqual(state({}, **NOT_SAMSUNG), UNKNOWN)

    def test_colour(self):
        self.assertEqual(state({"specs": {"color": "Trắng"}}, **NOT_WHITE), VIOLATED)
        self.assertEqual(state({"specs": {"color": "Đen"}}, **NOT_WHITE), SATISFIED)
        self.assertEqual(state({}, **NOT_WHITE), UNKNOWN)
        not_blue = {"name": "color", "operator": "ne", "value": "xanh dương"}
        self.assertEqual(state({"specs": {"color": "xanh"}}, **not_blue), UNKNOWN)

    def test_a_refused_brand_is_ranked_below_the_others_and_said_plainly(self):
        posts = {
            1: {"title": "Galaxy S23", "brand": "Samsung", "categorySlug": "dien-thoai", "specs": {},
                "updatedAt": "2026-11-02T00:00:00Z", "price": 1},
            2: {"title": "iPhone 13", "brand": "Apple", "categorySlug": "dien-thoai", "specs": {},
                "updatedAt": "2026-11-01T00:00:00Z", "price": 1},
        }
        constraints = parse_constraints("điện thoại không phải samsung")
        results = rank_posts(posts, BM25Retriever(posts), "điện thoại samsung", constraints, 10, RankingConfig.load())
        self.assertEqual([r["postId"] for r in results], [2, 1])
        violated = next(check for check in results[1]["checks"] if check["state"] == VIOLATED)
        self.assertEqual(_failed(violated), "Thương hiệu là Samsung (bạn cần không phải Samsung)")


class ChipTierTest(unittest.TestCase):
    def test_it_is_read_from_the_cpu_field_or_the_title(self):
        self.assertEqual(state({"specs": {"cpu": "Snapdragon 8 Gen 2"}}, **STRONG), SATISFIED)
        self.assertEqual(state({"specs": {"cpu": "Snapdragon 680"}}, **STRONG), VIOLATED)
        self.assertEqual(state({"title": "iPhone 15 A17 Pro"}, **STRONG), SATISFIED)
        self.assertEqual(state({"title": "Điện thoại cũ"}, **STRONG), UNKNOWN)


class PromptTest(unittest.TestCase):
    def test_the_model_is_told_not_to_show_status_codes_or_guess(self):
        self.assertIn("Never write the words SATISFIED", SYSTEM_PROMPT)
        self.assertIn("do not guess", SYSTEM_PROMPT)


if __name__ == "__main__":
    unittest.main()

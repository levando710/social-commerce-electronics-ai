import unittest

from phone_assistant.retrieval.search.study_channels import (Lexical, fuse, hard_filter, lexical_ranking, soft_rank,
                                                             tokenize, weight_grid)
from phone_assistant.retrieval.search.study_constraints import counts, parse, query_features, state

BRANDS = {"sony", "dell", "hp"}


def record(title, brand="Acme", body=""):
    return {"title": title, "brand": brand, "features": body, "description": "", "details": {}}


class ChannelTests(unittest.TestCase):
    def test_units_split_the_same_way_and_rare_title_words_rank_first(self):
        self.assertEqual(tokenize("16GB, 15.6in"), ["16", "gb", "15.6", "in"])
        records = [record("travel charger"), record("quiet headphones"), record("phone", body="quiet quiet")]
        lexical = Lexical(records)
        self.assertEqual(lexical_ranking(lexical, "quiet headphones", {"kind": "bm25", "k1": 1.2, "b": 0.75})[0], 1)
        weighted = {"kind": "bm25f", "weights": (4, 1, 1, 1), "k1": 1.2, "b": 0.75}
        self.assertEqual(lexical_ranking(lexical, "quiet", weighted)[:2], [1, 2])
        self.assertEqual(lexical_ranking(lexical, "nothing-matches", weighted), [])

    def test_weight_grid_has_no_zero_or_proportional_vectors(self):
        grid = weight_grid()
        self.assertNotIn((0, 0, 0), grid)
        self.assertEqual(sum(weights in ((1, 1, 1), (2, 2, 2), (0.25, 0.25, 0.25)) for weights in grid), 1)

    def test_fusion_and_soft_scoring(self):
        rows, scores = fuse({"lexical": [3, 1], "text": [1, 2], "image": [9]}, (1, 1, 0))
        self.assertEqual(rows[0], 1)
        self.assertNotIn(9, rows)
        states = {1: (0, 0, 1), 2: (1, 0, 0), 3: (0, 1, 0)}
        self.assertEqual(soft_rank(rows, scores, states, (1, 1, 0), a=0.2, b=0.025, c=0.8), [2, 3, 1])
        self.assertEqual(hard_filter(rows, states, drop_unknown=False), [3, 2])
        self.assertEqual(hard_filter(rows, states, drop_unknown=True), [2])


class ConstraintTests(unittest.TestCase):
    def test_parser_reads_units_labels_and_negation(self):
        self.assertEqual(parse("A grey Dell laptop with 16 GB of RAM, 512GB SSD and a 15.6-inch screen under $900 "
                               "or so", BRANDS),
                         {"ram_gb": 16, "storage_gb": 512, "screen_inch": 15.6, "price": 900.0, "color": "gray",
                          "brand": "dell"})
        self.assertEqual(parse("Wireless over-ear headphones, no noise cancelling, at most 80 dollars", BRANDS),
                         {"price": 80.0, "connectivity": "wireless", "form_factor": "over-ear"})
        self.assertEqual(parse("not Sony, a 1 TB laptop", BRANDS), {"storage_gb": 1024})
        self.assertEqual(parse("phone under 6 inches", BRANDS), {"screen_inch": 6.0})
        self.assertEqual(parse("8 GB phone", BRANDS), {})

    def test_states_and_features(self):
        attributes = {"ram_gb": 8, "connectivity": ["wireless", "wired"], "screen_inch": 15.6}
        self.assertEqual(state(attributes, "ram_gb", 16), "violated")
        self.assertEqual(state(attributes, "connectivity", "wired"), "satisfied")
        self.assertEqual(state(attributes, "color", "black"), "unknown")
        self.assertEqual(counts(attributes, {"ram_gb": 8, "screen_inch": 15.4, "price": 10.0}), (2, 1, 0))
        self.assertEqual(query_features("Sony black headphones under $50", BRANDS), [1.0, 1.0, 1.0, 5.0, 1.0])


if __name__ == "__main__":
    unittest.main()

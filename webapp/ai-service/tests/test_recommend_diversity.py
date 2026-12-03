import random
import unittest

import numpy as np

from recommend.recommender import ContentRecommender
from settings import RecommendationConfig


def recommender(**config):
    return ContentRecommender(None, {}, RecommendationConfig(**config))


def unit(*values):
    vector = np.array(values, dtype=np.float32)
    return vector / np.linalg.norm(vector)


def naive(share, ranked, items, limit):
    """Maximal marginal relevance, recomputing the likeness to everything picked at each step."""
    pool = ranked[:max(limit * 4, 20)]
    result = []
    for tier in sorted({entry[3] for entry in pool}, reverse=True):
        left = [entry for entry in pool if entry[3] == tier]
        low, high = min(entry[1] for entry in left), max(entry[1] for entry in left)
        picked = []
        while left:
            def value(entry):
                relevance = (entry[1] - low) / (high - low) if high > low else 1.0
                likeness = max((float(items[entry[0]] @ items[other[0]]) for other in picked
                                if entry[0] in items and other[0] in items), default=0.0)
                return share * relevance - (1 - share) * likeness
            best = max(left, key=value)
            left.remove(best)
            picked.append(best)
        result += picked
    return result + ranked[len(pool):]


class DecayTests(unittest.TestCase):
    def test_the_weight_halves_for_every_half_life_of_newer_events(self):
        recent = [(1, 1.0), (2, 1.0), (3, 1.0)]
        self.assertEqual(recommender(history_half_life=1)._decayed(recent), [(1, 0.25), (2, 0.5), (3, 1.0)])
        self.assertEqual(recommender(history_half_life=2)._decayed([(1, 4.0), (2, 4.0), (3, 4.0)])[0][1], 2.0)

    def test_zero_turns_it_off_and_an_empty_history_stays_empty(self):
        recent = [(1, 1.0), (2, 3.0)]
        self.assertEqual(recommender(history_half_life=0)._decayed(recent), recent)
        self.assertEqual(recommender()._decayed([]), [])


class DiversityTests(unittest.TestCase):
    ITEMS = {1: unit(1, 0), 2: unit(1, 0.1), 3: unit(0, 1)}
    RANKED = [(1, 1.0, "r", 1), (2, 0.95, "r", 1), (3, 0.8, "r", 1)]

    def order(self, share):
        return [entry[0] for entry in recommender(diversity=share)._diversified(list(self.RANKED), self.ITEMS, 3)]

    def test_a_listing_too_like_one_already_picked_drops_down(self):
        self.assertEqual(self.order(1), [1, 2, 3])
        self.assertEqual(self.order(0.5), [1, 3, 2])

    def test_a_listing_without_a_vector_is_not_compared(self):
        ranked = [(1, 1.0, "r", 1), (9, 0.9, "r", 1), (3, 0.8, "r", 1)]
        order = recommender(diversity=0.5)._diversified(ranked, self.ITEMS, 3)
        self.assertEqual([entry[0] for entry in order], [1, 9, 3])

    def test_tiers_keep_their_order_and_a_single_listing_is_untouched(self):
        ranked = [(1, 1.0, "r", 1), (2, 0.9, "r", 1), (3, 5.0, "r", 0)]
        self.assertEqual([entry[0] for entry in recommender(diversity=0.2)._diversified(ranked, self.ITEMS, 3)][-1], 3)
        self.assertEqual(recommender()._diversified([(1, 1.0, "r", 1)], self.ITEMS, 1), [(1, 1.0, "r", 1)])

    def test_the_faster_version_picks_exactly_what_the_plain_one_does(self):
        generator = random.Random(7)
        for _ in range(300):
            count = generator.randint(2, 40)
            items = {i: unit(*[generator.uniform(-1, 1) for _ in range(6)]) for i in range(count)
                     if generator.random() < 0.85}
            ranked = sorted(((i, round(generator.uniform(0, 3), 2), "r", generator.randint(0, 1))
                             for i in range(count)), key=lambda e: (e[3], e[1]), reverse=True)
            share, limit = generator.choice([0.3, 0.5, 0.7, 0.9]), generator.choice([3, 10, 60])
            self.assertEqual(recommender(diversity=share)._diversified(list(ranked), items, limit),
                             naive(share, ranked, items, limit))


if __name__ == "__main__":
    unittest.main()

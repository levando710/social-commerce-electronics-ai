import json
from pathlib import Path
import tempfile
import unittest

from phone_assistant.data.preparation.generate_search_queries import GROUPS, generate, leakage, plan
from phone_assistant.recommendation.recsys_data import read_jsonl

PARTS = {"test": 1, "train": 1}


def records(per_group=20):
    return [{"item_id": f"B0{group[:2].upper()}{number:05d}", "group": group, "family": f"{group}-{number}",
             "title": f"Zeta model number {number} with a very long marketing title", "brand": "Zeta",
             "features": "Comfortable to wear all day long. Charges quickly through one cable.",
             "description": "", "details": {}, "image_url": "https://example.test/a.jpg",
             "attributes": {"brand": "zeta", "color": "black", "ram_gb": 8, "connectivity": ["wireless"]}}
            for group in GROUPS for number in range(per_group)]


def answering(text, calls):
    def ask(prompt):
        calls.append(prompt)
        cards = json.loads(prompt[prompt.index("Cards:\n") + 7:prompt.rindex("]") + 1])
        return json.dumps([{"id": card["id"], "query": text(card)} for card in cards])

    return ask


class LeakageTests(unittest.TestCase):
    def test_copied_wording_and_codes_are_rejected_but_units_are_not(self):
        record = records(1)[0]
        self.assertEqual(leakage("I want it comfortable to wear all day", record), "copied_words")
        self.assertEqual(leakage("show me the xr500 please", record), "model_number")
        self.assertIsNone(leakage("a black Zeta phone with 128GB, 5G and a 120hz screen", record))


class PlanTests(unittest.TestCase):
    def test_targets_are_unique_and_fixed(self):
        first, second = plan(records(), PARTS), plan(records(), PARTS)
        self.assertEqual(first, second)
        self.assertEqual(len(first), len(GROUPS) * 4 * 2)
        self.assertEqual(len({slot["item_id"] for slot in first}), len(first))
        for slot in first:
            self.assertNotIn("Zeta model number", json.dumps(slot["card"]))
            if slot["type"] == "brand":
                self.assertIn("brand", slot["requirements"])


class GenerateTests(unittest.TestCase):
    def test_a_copying_target_is_replaced_after_three_tries_and_resume_adds_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            output, calls = Path(directory), []
            first_target = plan(records(), PARTS)[0]

            def text(card):
                copies = card["id"] == first_target["query_id"] and sum(first_target["query_id"] in c for c in calls) <= 3
                return "comfortable to wear all day long" if copies else "something nice for travel"

            self.assertEqual(generate(records(), answering(text, calls), output, batch=50, parts=PARTS), 0)
            accepted = {row["query_id"]: row for row in read_jsonl(output / "queries.jsonl")}
            self.assertEqual(len(accepted), len(GROUPS) * 4 * 2)
            self.assertNotEqual(accepted[first_target["query_id"]]["item_id"], first_target["item_id"])
            self.assertEqual(len(read_jsonl(output / "rejected.jsonl")), 3)
            before = len(calls)
            self.assertEqual(generate(records(), answering(text, calls), output, batch=50, parts=PARTS), 0)
            self.assertEqual(len(calls), before)


if __name__ == "__main__":
    unittest.main()

"""The audit sheet is blind, and agreement is computed only from complete files of two different people.

Every label here is a made-up fixture of the test; none is a study result.
"""
import json
from pathlib import Path
import tempfile
import unittest

from phone_assistant.evaluation.reviews.prepare_retrieval_audit import prepare
from phone_assistant.evaluation.reviews.score_retrieval_audit import score

GROUPS = ("phone", "laptop", "headphones")


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def fill(audit, labeler, mode="labels", change=None):
    rows = []
    for case in audit["queries"]:
        for number, item in enumerate(case["items"]):
            label = {"key": [case["query_id"], item["item_id"]],
                     "states": ["satisfied" if number % 2 == 0 else "violated"], "relevance": 2 - number % 3}
            if change and tuple(label["key"]) == change:
                label.update(states=["unknown"], relevance=0)
            rows.append(label)
    return {"audit_id": audit["audit_id"], "mode": mode, "labeler": labeler, "labels": rows}


class RetrievalAuditTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.catalog, self.output = root / "catalog", root / "output"
        records = [{"item_id": f"I{n}", "title": f"item {n} </script>", "brand": "Acme", "features": "f",
                    "description": "", "details": {}, "attributes": {}} for n in range(6)]
        queries = [{"query_id": f"q{n}", "group": GROUPS[n % 3], "query": f"query {n}"} for n in range(6)]
        write_rows(self.catalog / "catalog.jsonl", records)
        write_rows(self.catalog / "queries/queries.jsonl", queries)
        write_rows(self.catalog / "queries/queries_vi.jsonl",
                   [{"query_id": row["query_id"], "query": "câu hỏi"} for row in queries])
        write_rows(self.output / "judge/requirements.jsonl",
                   [{"key": row["query_id"], "requirements": ["a thing"]} for row in queries])
        write(self.output / "test/pools.json", {"c1": {"queries": [row["query_id"] for row in queries], "pairs": []}})
        tops = {name: {row["query_id"]: [f"I{n}", f"I{n + 1}"] for row in queries}
                for n, name in enumerate(("bm25", "base", "c1", "other"))}
        write(self.output / "test/tops.json", tops)
        self.summary = prepare(self.catalog, self.output, size=3)
        self.audit = json.loads((self.output / "human_audit/audit.json").read_text(encoding="utf-8"))
        write_rows(self.output / "judge/labels.jsonl",
                   [{"key": [case["query_id"], item["item_id"]], "states": ["satisfied"], "relevance": 2}
                    for case in self.audit["queries"] for item in case["items"]])

    def save(self, name, value):
        write(self.output / name, value)
        return self.output / name

    def test_sheet_is_blind_balanced_and_unfilled(self):
        self.assertEqual(self.summary["human_labels_filled"], 0)
        self.assertEqual(len(self.audit["queries"]), 3)
        for case in self.audit["queries"]:
            self.assertEqual({item["item_id"] for item in case["items"]}, {"I0", "I1", "I2", "I3"})
            self.assertEqual({field for item in case["items"] for field in item}, {"item_id", "listing"})
        html = (self.output / "human_audit/labelling.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("</script>"), 2)  # the listing text cannot close the data block
        with self.assertRaises(FileExistsError):
            prepare(self.catalog, self.output, size=3)

    def test_agreement_then_agreed_labels(self):
        case = self.audit["queries"][0]
        disputed = (case["query_id"], case["items"][0]["item_id"])
        first = self.save("a.json", fill(self.audit, "An"))
        second = self.save("b.json", fill(self.audit, "Binh", change=disputed))
        result = score(self.output, first, second)
        self.assertEqual(result["disagreeing_pairs"], 1)
        self.assertLess(result["A_vs_B"]["requirement_kappa"], 1)
        self.assertNotIn("primary_metric_agreed_human", result)
        self.assertTrue((self.output / "human_audit/resolve.html").exists())
        settled = fill(self.audit, "An va Binh", mode="agreed")
        settled["labels"] = [row for row in settled["labels"] if tuple(row["key"]) == disputed]
        result = score(self.output, first, second, self.save("c.json", settled))
        self.assertEqual(set(result["primary_metric_agreed_human"]), {"bm25", "base", "c1"})

    def test_unfinished_or_same_person_is_refused(self):
        first = self.save("a.json", fill(self.audit, "An"))
        unfinished = fill(self.audit, "Binh")
        unfinished["labels"].pop()
        with self.assertRaisesRegex(ValueError, "unfinished"):
            score(self.output, first, self.save("b.json", unfinished))
        with self.assertRaisesRegex(ValueError, "same person"):
            score(self.output, first, self.save("b.json", fill(self.audit, "an")))

import json
from pathlib import Path
import tempfile
import unittest

from phone_assistant.evaluation.analysis import describe_retrieval_study as describe_study


class DescribeRetrievalStudyTest(unittest.TestCase):
    def test_interval_of_a_constant_is_that_constant(self):
        entry = describe_study.interval([0.5, 0.5, 0.5])
        self.assertEqual((entry["queries"], entry["mean"], entry["ci95"]), (3, 0.5, [0.5, 0.5]))

    def test_slot_share_and_recall_are_read_from_saved_files_only(self):
        groups = {"q1": "phone", "q2": "laptop", "q3": "headphones"}
        names = [name for name, _ in describe_study.SYSTEMS]
        with tempfile.TemporaryDirectory() as folder:
            study, catalog = Path(folder, "study"), Path(folder, "catalog")
            for path in (study / "test", study / "judge", catalog / "queries"):
                path.mkdir(parents=True)
            (study / "test/results.json").write_text(json.dumps(
                {"query_ids": list(groups), "ranks": {name: [1, 11, 0] for name in names}}), encoding="utf-8")
            (study / "test/tops.json").write_text(json.dumps(
                {name: {query: ["good", "bad"] for query in groups} for name in names}), encoding="utf-8")
            (study / "test/pools.json").write_text(json.dumps({"c1": {"queries": list(groups)}}), encoding="utf-8")
            (study / "judge/labels.jsonl").write_text("".join(
                json.dumps({"key": [query, item], "states": [state], "relevance": 1}) + "\n"
                for query in groups for item, state in (("good", "satisfied"), ("bad", "violated"))), encoding="utf-8")
            (catalog / "queries/queries.jsonl").write_text("".join(
                json.dumps({"query_id": query, "group": group}) + "\n" for query, group in groups.items()),
                encoding="utf-8")
            before = sorted(path for path in study.rglob("*"))
            report = describe_study.describe(study, catalog)
            self.assertEqual(sorted(path for path in study.rglob("*")), before)
        self.assertAlmostEqual(report["slot_share"]["c1"]["all"]["mean"], 0.1)
        self.assertEqual(report["slot_share"]["c1"]["phone"]["queries"], 1)
        self.assertAlmostEqual(report["recall@10"]["c1"]["mean"], 1 / 3)
        self.assertEqual(describe_study.table(report).count("\n"), 1 + len(names))


if __name__ == "__main__":
    unittest.main()

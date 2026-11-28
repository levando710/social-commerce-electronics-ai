"""The whole retrieval study on a tiny made-up catalog: stage order, pools, locking and the single test run."""
import argparse
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from phone_assistant.evaluation.metrics import evaluate_retrieval_study as study_module
from phone_assistant.evaluation.metrics.judge_retrieval_study import labels, requirements

COLOURS = ("black", "white", "red", "blue")
GROUPS = ("phone", "laptop", "headphones")


def catalog():
    rows = []
    for g, group in enumerate(GROUPS):
        for n in range(16):
            colour = COLOURS[n % 4]
            rows.append({"item_id": f"I{g}{n:02d}", "group": group, "title": f"{colour} {group} edition {n}",
                         "brand": "Acme", "features": f"{colour} body", "description": "", "details": {},
                         "attributes": {"color": colour, "brand": "acme"}})
    return rows


def queries(records):
    rows = []
    for number, record in enumerate(records):
        part = ("train", "train", "validation", "test")[number % 4]
        rows.append({"query_id": f"{part}-{number}", "part": part, "group": record["group"],
                     "type": ("specification", "appearance", "brand", "need")[number // 4 % 4],
                     "item_id": record["item_id"], "requirements": {"color": record["attributes"]["color"]},
                     "query": f"a {record['attributes']['color']} {record['group']}"})
    return rows


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def model(prompt):
    """Stands in for the judge: one requirement per query, satisfied when the colour is in the listing title."""
    marker = "Queries:\n" if "Queries:\n" in prompt else "Cases:\n"
    cases = json.loads(prompt[prompt.index(marker) + len(marker):prompt.rindex("]") + 1])
    if marker == "Queries:\n":
        return json.dumps([{"id": c["id"], "requirements": [c["query"].split()[1]]} for c in cases])
    answers = []
    for case in cases:
        met = case["requirements"][0] in case["listing"]["title"]
        answers.append({"id": case["id"], "states": ["satisfied" if met else "violated"], "relevance": 2 * met})
    return json.dumps(answers)


class RetrievalStudyTest(unittest.TestCase):
    def test_stages_run_in_order_and_test_runs_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, asked = catalog(), None
            asked = queries(records)
            write_jsonl(root / "catalog/catalog.jsonl", records)
            write_jsonl(root / "catalog/queries/queries.jsonl", asked)
            output = root / "out"
            output.mkdir()
            rng = np.random.default_rng(0)
            for name in ("minilm", "e5", "image"):
                extra = {"mask": np.ones(len(records), dtype=bool)} if name == "image" else {}
                np.savez(output / f"vectors_{name}.npz", items=rng.normal(size=(len(records), 4)).astype(np.float32),
                         queries=rng.normal(size=(len(asked), 4)).astype(np.float32),
                         item_ids=[r["item_id"] for r in records], query_ids=[q["query_id"] for q in asked], **extra)
            requirements([q for q in asked if q["part"] != "train"], model, output / "judge/requirements.jsonl")
            args = argparse.Namespace(catalog=root / "catalog", output=output)
            protocol = study_module.read(study_module.PROTOCOL)
            texts = {q["query_id"]: q["query"] for q in asked}
            by_item = {r["item_id"]: r for r in records}

            def judge(pools):
                needed = {row["key"]: row["requirements"]
                          for row in study_module.load(output / "judge/requirements.jsonl")}
                labels([pair for pool in pools.values() for pair in pool["pairs"]], texts, needed, by_item, model,
                       output / "judge/labels.jsonl")

            study_module.tune(args, protocol)
            tuning = study_module.read(output / "tuning.json")
            self.assertTrue(all(i.startswith("validation") for i in tuning["c1_tops"]))
            judge(study_module.read(output / "validation_pool.json"))
            study_module.lock(args, protocol)
            study_module.test(args, protocol)
            with self.assertRaises(FileExistsError):
                study_module.test(args, protocol)
            judge(study_module.read(output / "test/pools.json"))
            study_module.analyse(args, protocol)
            result = study_module.read(output / "analysis.json")
            self.assertEqual(set(result["primary_comparisons"]), {"C1_vs_bm25", "C1_vs_unguarded", "C2_vs_strongest"})
            self.assertIn(result["c1_recall_gate"]["result"], ("passed", "failed", "inconclusive"))
            for entry in result["primary_comparisons"].values():
                self.assertGreaterEqual(entry["p_holm"], entry["p_permutation"])
            self.assertEqual(set(tuning["k0_sensitivity_validation"]), {"10", "30", "60", "100"})
            self.assertIn("satisfied", result["judged_per_requirement"]["c1"])

            write_jsonl(root / "catalog/queries/queries_vi.jsonl",
                        [{"query_id": q["query_id"], "query": "tìm " + q["query"]} for q in asked if q["part"] == "test"])
            encoded = []

            def fake_encode(texts):
                encoded.extend(texts)
                return {name: rng.normal(size=(len(texts), 4)).astype(np.float32) for name in ("minilm", "e5", "image")}

            study_module.vietnamese(args, protocol, encode=fake_encode)
            report = study_module.read(output / "test/vietnamese.json")
            self.assertEqual(report["queries"], len(encoded))
            self.assertTrue(all(text.startswith("tìm ") for text in encoded))
            self.assertIn("c2", report["systems"])
            with self.assertRaises(FileExistsError):
                study_module.vietnamese(args, protocol, encode=fake_encode)


if __name__ == "__main__":
    unittest.main()

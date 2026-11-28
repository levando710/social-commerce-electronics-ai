"""Intervals the report adds for the retrieval study, computed from the saved test run only.

Nothing is searched, tuned or judged again: the saved top-10 lists, target ranks and model judgements are read, and
each system gets a bootstrap interval for the C1 primary metric (per product group and over all judged queries) and
for Recall@10 on all test queries.  The study folder is never written to.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from phone_assistant.data.preparation.generate_search_queries import load
from phone_assistant.data.preparation.prepare_search_catalog import GROUPS, OUTPUT as CATALOG
from phone_assistant.evaluation.analysis.analyze_group_study import bootstrap_mean
from phone_assistant.evaluation.metrics.evaluate_retrieval_study import judged_labels, mean_over_seeds, read, slot_share
from phone_assistant.evaluation.metrics.judge_retrieval_study import OUTPUT as STUDY
from phone_assistant.recommendation.recsys_data import read_jsonl

SYSTEMS = (("bm25", "BM25 đã tinh chỉnh"), ("base", "Hybrid không kiểm ràng buộc"),
           ("hard_violated", "Lọc cứng, bỏ bài vi phạm"), ("hard_unknown", "Lọc cứng, bỏ cả bài chưa rõ"),
           ("c1", "C1 chấm ràng buộc mềm"))
NAMES = {"phone": "Điện thoại", "laptop": "Laptop", "headphones": "Tai nghe", "all": "Tất cả"}


def interval(values):
    """Mean and 95% bootstrap interval of one number per query."""
    values = np.asarray(values, dtype=float)
    low, high = np.percentile(bootstrap_mean(values), [2.5, 97.5])
    return {"queries": int(len(values)), "mean": float(values.mean()), "ci95": [float(low), float(high)]}


def describe(study, catalog):
    results, tops = read(study / "test/results.json"), read(study / "test/tops.json")
    judged = read(study / "test/pools.json")["c1"]["queries"]
    found = judged_labels(study)
    group = {query["query_id"]: query["group"] for query in read_jsonl(catalog / "queries/queries.jsonl")}
    report = {"source": "saved test run; descriptive intervals added after the results were known",
              "slot_share": {}, "recall@10": {}}
    for name, _ in SYSTEMS:
        shares = {query: slot_share(tops[name][query], query, found) for query in judged}
        report["slot_share"][name] = {
            part: interval([value for query, value in shares.items() if part in ("all", group[query])])
            for part in (*GROUPS, "all")}
        recall = mean_over_seeds(np.atleast_2d(results["ranks"][name]))[1]
        report["recall@10"][name] = interval(recall)
    return report


def decimal(value):
    return f"{value:.3f}".replace(".", ",")


def cell(entry):
    return f"{decimal(entry['mean'])} [{decimal(entry['ci95'][0])}; {decimal(entry['ci95'][1])}]"


def table(report):
    parts = [*GROUPS, "all"]
    count = report["slot_share"]["c1"]
    header = ["Hệ", *(f"{NAMES[part]} ({count[part]['queries']} câu)" for part in parts),
              f"Recall@10 ({report['recall@10']['c1']['queries']} câu)"]
    rows = [[label, *(cell(report["slot_share"][name][part]) for part in parts), cell(report["recall@10"][name])]
            for name, label in SYSTEMS]
    return "\n".join(["| " + " | ".join(header) + " |", "|---" * len(header) + "|",
                      *("| " + " | ".join(row) + " |" for row in rows)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=STUDY)
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    parser.add_argument("--output", type=Path, default=STUDY.parent / "retrieval_study_v1_descriptive")
    args = parser.parse_args()
    report = describe(args.study, args.catalog)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "intervals.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (args.output / "intervals.md").write_text(table(report) + "\n", encoding="utf-8")
    print(table(report).encode("ascii", "backslashreplace").decode())


if __name__ == "__main__":
    main()

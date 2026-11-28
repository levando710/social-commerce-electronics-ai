"""Blind labelling page for the human audit of retrieval_study_v1.

Two team members label, independently, the union of the top 10 of tuned BM25, the unguarded hybrid and C1 for 100 test
queries.  The page holds no system name, rank or model label.  This module never writes a label: the people do.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import random

from phone_assistant.data.preparation.generate_search_queries import load
from phone_assistant.data.preparation.prepare_search_catalog import GROUPS, OUTPUT as CATALOG
from phone_assistant.evaluation.metrics.judge_retrieval_study import OUTPUT, listing
from phone_assistant.recommendation.recsys_data import read_jsonl, sha256

TEMPLATE = Path(__file__).with_name("retrieval_audit_page.html")
SYSTEMS = ("bm25", "base", "c1")
QUERIES = 100
SEED = 20261127


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def chosen_queries(pooled, group_of, size, seed):
    """``size`` of the judged C1 queries, spread evenly over the groups."""
    found = []
    for position, group in enumerate(GROUPS):
        rows = sorted(query_id for query_id in pooled if group_of[query_id] == group)
        share = size // len(GROUPS) + (position < size % len(GROUPS))
        found += random.Random(f"audit:{seed}:{group}").sample(rows, min(share, len(rows)))
    random.Random(f"audit:{seed}:order").shuffle(found)
    return found


def build_cases(query_ids, tops, queries, vietnamese, needed, records, seed):
    cases = []
    for query_id in query_ids:
        items = sorted({item for system in SYSTEMS for item in tops[system][query_id][:10]})
        random.Random(f"audit:{seed}:{query_id}").shuffle(items)  # no ordering by system or rank
        cases.append({"query_id": query_id, "query": queries[query_id]["query"], "query_vi": vietnamese.get(query_id),
                      "requirements": needed[query_id],
                      "items": [{"item_id": item, "listing": listing(records[item])} for item in items]})
    return cases


def page(data):
    # "</" is escaped so listing text can never close the script element that holds the data.
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", json.dumps(data).replace("</", "<\\/"))


def prepare(catalog, output, size=QUERIES, seed=SEED):
    folder = output / "human_audit"
    if (folder / "audit.json").exists():
        raise FileExistsError("The audit sheet exists and labels may refer to it; use a new output to change it")
    pools, tops = read(output / "test/pools.json"), read(output / "test/tops.json")
    queries = {row["query_id"]: row for row in read_jsonl(catalog / "queries/queries.jsonl")}
    vietnamese = {row["query_id"]: row["query"] for row in load(catalog / "queries/queries_vi.jsonl")}
    needed = {row["key"]: row["requirements"] for row in load(output / "judge/requirements.jsonl")}
    records = {record["item_id"]: record for record in read_jsonl(catalog / "catalog.jsonl")}
    group_of = {query_id: queries[query_id]["group"] for query_id in pools["c1"]["queries"]}
    query_ids = chosen_queries(pools["c1"]["queries"], group_of, size, seed)
    cases = build_cases(query_ids, tops, queries, vietnamese, needed, records, seed)
    audit_id = f"{seed}-{sha256(output / 'test/tops.json')[:12]}"
    data = {"audit_id": audit_id, "mode": "labels", "queries": cases}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "audit.json").write_text(json.dumps(data), encoding="utf-8")
    (folder / "labelling.html").write_text(page(data), encoding="utf-8")
    return {"queries": len(cases), "pairs": sum(len(case["items"]) for case in cases),
            "page": str(folder / "labelling.html"), "human_labels_filled": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps(prepare(args.catalog, args.output), indent=2))


if __name__ == "__main__":
    main()

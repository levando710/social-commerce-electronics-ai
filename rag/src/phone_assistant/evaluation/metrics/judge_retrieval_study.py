"""Model judge of retrieval_study_v1.

Step 1 lists the explicit requirements from the query text alone.  Step 2 labels pooled (query, listing) pairs against
that list.  The judge never sees the target, the generator's attributes, the guard's table or which system returned a
listing.  These are model labels; they are not, and are never presented as, human labels.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import random

from phone_assistant.data.preparation.generate_search_queries import append, codex_asker, load
from phone_assistant.data.preparation.prepare_search_catalog import OUTPUT as CATALOG
from phone_assistant.recommendation.recsys_data import ROOT, read_jsonl, sha256

OUTPUT = ROOT / "artifacts/evaluation/retrieval_study_v1"
STATES = ("satisfied", "violated", "unknown")
ATTEMPTS = 3
REQUIREMENT_PROMPT = """For each shopper query, list the requirements a product must meet, using only what the query
states explicitly (for example a brand, a colour, a capacity, a price limit, a way of connecting, a capability, or a
stated need such as "easy to carry"). Do not add requirements the query does not state. The product type itself
("a laptop", "headphones") is one requirement when the query names it. Write each requirement as a short English phrase.
Do not run any command and do not read any file. Answer with only a JSON array:
[{"id": "...", "requirements": ["...", "..."]}, ...]
Queries:
"""
LABEL_PROMPT = """You check whether product listings meet a shopper's requirements. Use only the listing text.
For every case:
- "states": one value per requirement, in the same order: "satisfied" (the listing shows it is met), "violated"
  (the listing shows it is not met) or "unknown" (the listing does not say). A price that is not stated is unknown.
- "relevance": 2 = a product the shopper would seriously consider, 1 = related but misses something important,
  0 = not relevant.
Judge each case on its own. Do not run any command and do not read any file. Answer with only a JSON array:
[{"id": "...", "states": ["satisfied", ...], "relevance": 0}, ...]
Cases:
"""
LIMITS = {"features": 900, "description": 600}


def parse_rows(text):
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end < start:
        return {}
    try:
        rows = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return {}
    return {row["id"]: row for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)}


def listing(record):
    price = record["attributes"].get("price")
    return {"title": record["title"], "brand": record["brand"],
            "price_us_dollars": price if price is not None else "not stated",
            "features": record["features"][:LIMITS["features"]],
            "description": record["description"][:LIMITS["description"]], "details": record["details"]}


def _run(pending, ask, build_prompt, accept, path, batch):
    """Ask in batches until every key has an accepted answer; unusable answers are retried a few times."""
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(ATTEMPTS):
        if not pending:
            return
        keys = list(pending)
        for start in range(0, len(keys), batch):
            chunk = keys[start:start + batch]
            ids = {f"c{number:03d}": key for number, key in enumerate(chunk)}
            prompt = build_prompt({name: pending[key] for name, key in ids.items()})
            answers = parse_rows(ask(prompt + (f"\n(retry {attempt})" if attempt else "")))
            rows = [row for name, key in ids.items() if (row := accept(key, pending[key], answers.get(name)))]
            append(path, rows)
            for row in rows:
                pending.pop(tuple(row["key"]) if isinstance(row["key"], list) else row["key"])
            print(f"attempt {attempt + 1}: {min(start + batch, len(keys))}/{len(keys)}", flush=True)
    if pending:
        raise ValueError(f"No usable judgment for {len(pending)} cases; see the raw folder")


def requirements(queries, ask, path, batch=40):
    """{query_id: [requirement, ...]} for the given queries, from their text alone."""
    done = {row["key"]: row["requirements"] for row in load(path)}
    pending = {row["query_id"]: row["query"] for row in queries if row["query_id"] not in done}

    def build(cases):
        return REQUIREMENT_PROMPT + json.dumps([{"id": name, "query": query} for name, query in cases.items()])

    def accept(key, _, answer):
        found = (answer or {}).get("requirements")
        if isinstance(found, list) and all(isinstance(item, str) and item.strip() for item in found):
            return {"key": key, "requirements": found}
        return None

    _run(pending, ask, build, accept, path, batch)
    return {row["key"]: row["requirements"] for row in load(path)}


def labels(pairs, queries, needed, records, ask, path, batch=30, seed=20261127):
    """{(query_id, item_id): {"states": [...], "relevance": r}} for the pooled pairs, labelling each pair once."""
    def stored():
        return {tuple(row["key"]): {"states": row["states"], "relevance": row["relevance"]} for row in load(path)}

    done = stored()
    todo = sorted(set(map(tuple, pairs)) - set(done))
    random.Random(seed).shuffle(todo)  # no ordering by system or rank reaches the judge
    pending = {key: {"query": queries[key[0]], "requirements": needed.get(key[0], []),
                     "listing": listing(records[key[1]])} for key in todo}

    def build(cases):
        return LABEL_PROMPT + json.dumps([{"id": name, **case} for name, case in cases.items()])

    def accept(key, case, answer):
        states, relevance = (answer or {}).get("states"), (answer or {}).get("relevance")
        if (isinstance(states, list) and len(states) == len(case["requirements"])
                and all(state in STATES for state in states) and relevance in (0, 1, 2)):
            return {"key": list(key), "states": states, "relevance": relevance}
        return None

    _run(pending, ask, build, accept, path, batch)
    return stored()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("requirements", "validation", "test"), required=True)
    parser.add_argument("--codex", required=True, help="path of the codex executable")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--effort", default="low")
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--limit-queries", type=int, help="pilot: judge the pool of only this many queries")
    args = parser.parse_args()
    judge = args.output / "judge"
    judge.mkdir(parents=True, exist_ok=True)
    contract = {"model": args.model, "reasoning_effort": args.effort, "catalog_sha256": sha256(args.catalog / "catalog.jsonl"),
                "queries_sha256": sha256(args.catalog / "queries/queries.jsonl"),
                "judges": "one language model; not human labels"}
    path = judge / "contract.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != contract:
        raise ValueError("Judgments were started with another setup; use a new output")
    path.write_text(json.dumps(contract, indent=2), encoding="utf-8")
    ask = codex_asker(args.codex, args.model, args.effort, judge / "raw")
    queries = read_jsonl(args.catalog / "queries/queries.jsonl")
    if args.stage == "requirements":
        found = requirements([row for row in queries if row["part"] != "train"], ask, judge / "requirements.jsonl")
        print(f"{sum(bool(value) for value in found.values())}/{len(found)} queries state at least one requirement")
        return
    name = "validation_pool.json" if args.stage == "validation" else "test/pools.json"
    pools = json.loads((args.output / name).read_text(encoding="utf-8"))
    pairs = [pair for pool in pools.values() for pair in pool["pairs"]]
    if args.limit_queries:
        chosen = sorted({pair[0] for pair in pairs})[:args.limit_queries]
        pairs = [pair for pair in pairs if pair[0] in chosen]
    needed = {row["key"]: row["requirements"] for row in load(judge / "requirements.jsonl")}
    records = {record["item_id"]: record for record in read_jsonl(args.catalog / "catalog.jsonl")}
    texts = {row["query_id"]: row["query"] for row in queries}
    found = labels(pairs, texts, needed, records, ask, judge / "labels.jsonl")
    print(f"{len(set(map(tuple, pairs)) & set(found))} pooled pairs labelled")


if __name__ == "__main__":
    main()

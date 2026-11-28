"""Vietnamese rewrites of the test queries of retrieval_study_v1 (the secondary, report-only query set).

The model sees only the English query.  A rewrite that loses or adds a number is rejected, so the requirements stay
the same.  These are machine rewrites, not queries from Vietnamese users.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from phone_assistant.common.project_layout import source_path
from phone_assistant.data.preparation.generate_search_queries import append, codex_asker, load, parse_answer
from phone_assistant.data.preparation.prepare_search_catalog import OUTPUT as CATALOG
from phone_assistant.recommendation.recsys_data import read_jsonl, sha256

ATTEMPTS = 3
PROMPT = """Rewrite each English shopping query as a Vietnamese shopper would naturally type it (with diacritics).
Keep exactly the same requirements: add none and drop none. Keep brand names, every number and every unit; write
decimals with a dot as in the source. "headphones" is "tai nghe", "phone" is "điện thoại", "laptop" stays "laptop".
Do not run any command and do not read any file. Answer with only a JSON array: [{"id": "...", "query": "..."}, ...]
Queries:
"""


def numbers(text):
    return sorted(value.replace(",", ".") for value in re.findall(r"\d+(?:[.,]\d+)?", text))


def translate(queries, ask, path, batch=40):
    """Append accepted rewrites to ``path``; rejected ones are asked again a few times."""
    done = {row["query_id"] for row in load(path)}
    pending = {q["query_id"]: q["query"] for q in queries if q["query_id"] not in done}
    for attempt in range(ATTEMPTS):
        keys = list(pending)
        for start in range(0, len(keys), batch):
            chunk = {key: pending[key] for key in keys[start:start + batch]}
            prompt = PROMPT + json.dumps([{"id": key, "query": query} for key, query in chunk.items()])
            answers = parse_answer(ask(prompt + (f"\n(retry {attempt})" if attempt else "")))
            rows = [{"query_id": key, "query": answers[key]} for key, query in chunk.items()
                    if answers.get(key) and numbers(answers[key]) == numbers(query)]
            append(path, rows)
            for row in rows:
                pending.pop(row["query_id"])
            print(f"attempt {attempt + 1}: {min(start + batch, len(keys))}/{len(keys)}", flush=True)
        if not pending:
            return
    raise ValueError(f"No acceptable rewrite for {len(pending)} queries; see the raw folder")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", required=True, help="path of the codex executable")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--effort", default="low")
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    args = parser.parse_args()
    folder = args.catalog / "queries"
    contract = {"queries_sha256": sha256(folder / "queries.jsonl"),
                "source_sha256": sha256(source_path("translate_search_queries.py")), "model": args.model,
                "reasoning_effort": args.effort, "provenance": "machine rewrites of synthetic queries"}
    path = folder / "contract_vi.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != contract:
        raise ValueError("The rewrites were started with another setup; use a new output")
    path.write_text(json.dumps(contract, indent=2), encoding="utf-8")
    tests = [q for q in read_jsonl(folder / "queries.jsonl") if q["part"] == "test"]
    translate(tests, codex_asker(args.codex, args.model, args.effort, folder / "raw_vi"), folder / "queries_vi.jsonl")
    print(f"{len(load(folder / 'queries_vi.jsonl'))}/{len(tests)} test queries rewritten")


if __name__ == "__main__":
    main()

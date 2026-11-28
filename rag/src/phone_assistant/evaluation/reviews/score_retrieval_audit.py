"""Agreement of the human audit of retrieval_study_v1.

First run: kappa between the two people and between each person and the model judge, plus a page listing only the
pairs they disagree on.  Second run, with ``--agreed``: the C1 primary metric recomputed from the agreed labels, beside
the model judge's value on the same queries.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

from phone_assistant.evaluation.metrics.evaluate_retrieval_study import judged_labels, slot_share
from phone_assistant.evaluation.metrics.judge_retrieval_study import OUTPUT, STATES
from phone_assistant.evaluation.reviews.prepare_retrieval_audit import SYSTEMS, page, read

RELEVANCE = (0, 1, 2)


def expected_pairs(audit):
    return {(case["query_id"], item["item_id"]): len(case["requirements"])
            for case in audit["queries"] for item in case["items"]}


def human_labels(path, audit, mode="labels"):
    """{(query_id, item_id): label} of one exported file, only if it is complete and belongs to this audit."""
    saved = read(path)
    if saved.get("audit_id") != audit["audit_id"] or saved.get("mode") != mode:
        raise ValueError(f"{path.name} belongs to another sheet")
    if not str(saved.get("labeler", "")).strip():
        raise ValueError(f"{path.name} does not name who labelled it")
    expected = expected_pairs(audit)
    found = {}
    for row in saved["labels"]:
        pair = tuple(row["key"])
        if (pair not in expected or len(row["states"]) != expected[pair]
                or any(state not in STATES for state in row["states"]) or row["relevance"] not in RELEVANCE):
            raise ValueError(f"{path.name} holds an invalid label for {pair}")
        found[pair] = {"states": row["states"], "relevance": row["relevance"]}
    if mode == "labels" and len(found) != len(expected):
        raise ValueError(f"{path.name} is unfinished: {len(found)} of {len(expected)} pairs are labelled")
    return saved["labeler"].strip(), found


def kappa(first, second, labels, weights=None):
    """Cohen's kappa; None when both raters used a single same category, where it is undefined."""
    if len(set(first) | set(second)) < 2:
        return None
    return float(cohen_kappa_score(first, second, labels=list(labels), weights=weights))


def agreement(first, second, pairs):
    relevance = [[rater[pair]["relevance"] for pair in pairs] for rater in (first, second)]
    states = [[state for pair in pairs for state in rater[pair]["states"]] for rater in (first, second)]
    return {"pairs": len(pairs), "requirement_judgments": len(states[0]),
            "relevance_kappa_quadratic": kappa(*relevance, RELEVANCE, "quadratic"),
            "relevance_agreement": float(np.mean(np.equal(*relevance))),
            "requirement_kappa": kappa(*states, STATES),
            "requirement_agreement": float(np.mean([a == b for a, b in zip(*states)]))}


def resolve_data(audit, first, second):
    """The disagreeing pairs only; the choices the two people share are filled in, the others are left open."""
    shown = []
    for case in audit["queries"]:
        items = []
        for item in case["items"]:
            pair = (case["query_id"], item["item_id"])
            a, b = first[pair], second[pair]
            if a == b:
                continue
            differ = [f"{case['requirements'][i]}: A chọn {x}, B chọn {y}"
                      for i, (x, y) in enumerate(zip(a["states"], b["states"])) if x != y]
            if a["relevance"] != b["relevance"]:
                differ.append(f"liên quan: A chọn {a['relevance']}, B chọn {b['relevance']}")
            preset = {"states": [x if x == y else None for x, y in zip(a["states"], b["states"])],
                      "relevance": a["relevance"] if a["relevance"] == b["relevance"] else None}
            items.append({**item, "preset": preset, "note": "Khác nhau: " + "; ".join(differ)})
        if items:
            shown.append({**case, "items": items})
    return {"audit_id": audit["audit_id"], "mode": "agreed", "queries": shown}


def system_shares(audit, tops, found):
    query_ids = [case["query_id"] for case in audit["queries"]]
    return {name: float(np.mean([slot_share(tops[name][i], i, found) for i in query_ids])) for name in SYSTEMS}


def score(output, first_path, second_path, agreed_path=None):
    folder = output / "human_audit"
    audit = read(folder / "audit.json")
    (first_name, first), (second_name, second) = (human_labels(path, audit) for path in (first_path, second_path))
    if first_name.casefold() == second_name.casefold():
        raise ValueError("The two files name the same person")
    pairs = sorted(expected_pairs(audit))
    model = judged_labels(output)
    result = {"labelers": {"A": first_name, "B": second_name}, "queries": len(audit["queries"]),
              "A_vs_B": agreement(first, second, pairs), "A_vs_model": agreement(first, model, pairs),
              "B_vs_model": agreement(second, model, pairs)}
    differing = resolve_data(audit, first, second)
    result["disagreeing_pairs"] = sum(len(case["items"]) for case in differing["queries"])
    if agreed_path is None and result["disagreeing_pairs"]:
        (folder / "resolve.html").write_text(page(differing), encoding="utf-8")
    else:
        agreed = dict(first)  # pairs both people labelled alike
        if result["disagreeing_pairs"]:
            _, settled = human_labels(agreed_path, audit, mode="agreed")
            needed = {pair for pair in pairs if first[pair] != second[pair]}
            if needed - set(settled):
                raise ValueError(f"{len(needed - set(settled))} disagreements are still open")
            agreed.update({pair: settled[pair] for pair in needed})
        tops = read(output / "test/tops.json")
        result["primary_metric_agreed_human"] = system_shares(audit, tops, agreed)
        result["primary_metric_model_judge_same_queries"] = system_shares(audit, tops, model)
        result["agreed_vs_model"] = agreement(agreed, model, pairs)
    (folder / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=Path, required=True)
    parser.add_argument("--second", type=Path, required=True)
    parser.add_argument("--agreed", type=Path, help="file exported from resolve.html")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps(score(args.output, args.first, args.second, args.agreed), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

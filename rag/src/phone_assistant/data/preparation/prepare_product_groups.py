"""RecSys split for the product-group study: phones, laptops and headphones, trained on users' whole history.

Users are sampled by what is in their *training* history (everything except their last two positive interactions), never
by their validation or test target, so the choice of users cannot leak the answers.  The graph is trained on every item
those users interacted with; evaluation is later reported per group of the target item.  Output has the same layout as
the other splits, plus ``item_groups.json``.  Two passes over the rating files keep memory low.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

from phone_assistant.data.preparation.build_group_catalog import METADATA, RATINGS, read_group
from phone_assistant.data.preparation.prepare_amazon_category_recsys import (
    leave_last_out, popularity_report, write_jsonl)
from phone_assistant.recommendation.recsys_data import ROOT, sha256

OUTPUT = ROOT / "data/external/benchmarks/product_groups_v1"
STUDY_GROUPS = ("phone", "laptop", "headphones")
POSITIVE_RATING = 4.0
MIN_USER_ITEMS = 5
USERS_PER_GROUP = 4000
SEED = 20261126
# Used only to FLAG possibly mis-filed items for hand checking; group membership itself comes from the category path.
TITLE_HINTS = {"phone": r"phone|galaxy|iphone|pixel|moto|nokia|xperia|\bgb\b|unlocked|lte|gsm|android|\blg\b|blu\b",
               "laptop": r"laptop|notebook|book|thinkpad|latitude|inspiron|ideapad|pavilion|surface|aspire|intel|ryzen|core",
               "headphones": r"head ?phone|ear ?phone|ear ?bud|head ?set|\bbuds?\b|in[- ]ear|over[- ]ear|on[- ]ear|earset|pods|audio"}


def rating_rows(paths, positive_rating=POSITIVE_RATING):
    for path in paths:
        with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
            reader = csv.reader(stream)
            next(reader)
            for user, item, rating, stamp in reader:
                if float(rating) >= positive_rating:
                    yield user, item, float(rating), int(stamp)


def candidate_histories(paths, item_group, minimum=MIN_USER_ITEMS):
    """user -> {item: (timestamp, rating)} for users who touched a study group at all and have enough events."""
    counts, touched = Counter(), set()
    for user, item, _, _ in rating_rows(paths):
        counts[user] += 1
        if item in item_group:
            touched.add(user)
    wanted = {user for user in touched if counts[user] >= minimum}
    del counts, touched
    histories = {user: {} for user in wanted}
    for user, item, rating, stamp in rating_rows(paths):
        events = histories.get(user)
        # A repeated item keeps its first positive event; equal timestamps keep the higher rating, whatever the file order.
        if events is not None and (item not in events or (stamp, -rating) < (events[item][0], -events[item][1])):
            events[item] = (stamp, rating)
    return {user: events for user, events in histories.items() if len(events) >= minimum}


def training_items(events):
    ordered = sorted((stamp, item) for item, (stamp, _) in events.items())
    return [item for _, item in ordered[:-2]]


def sample_users(histories, item_group, per_group=USERS_PER_GROUP, seed=SEED, groups=STUDY_GROUPS):
    """Up to ``per_group`` users per group whose TRAINING history holds an item of that group (union over groups)."""
    chosen, pools = set(), {}
    for position, group in enumerate(groups):
        pool = sorted(user for user, events in histories.items()
                      if any(item_group.get(item) == group for item in training_items(events)))
        pools[group] = len(pool)
        chosen.update(random.Random(seed + position).sample(pool, min(per_group, len(pool))))
    return chosen, pools


def split_statistics(split, item_group):
    train_items = {row["item_id"] for row in split["train"]}
    result = {"users": len(split["test"]), "train": len(split["train"]),
              "items": len({row["item_id"] for part in split.values() for row in part}), "by_group": {}}
    for group in STUDY_GROUPS:
        result["by_group"][group] = {}
        for name in ("validation", "test"):
            rows = [row for row in split[name] if item_group.get(row["item_id"]) == group]
            result["by_group"][group][name] = len(rows)
            result["by_group"][group][f"{name}_cold"] = sum(row["item_id"] not in train_items for row in rows)
        result["by_group"][group]["items"] = len({row["item_id"] for part in split.values() for row in part
                                                  if item_group.get(row["item_id"]) == group})
    return result


def metadata_for(paths, wanted):
    """Metadata of the wanted items as ready-to-write JSON lines (compact in memory), one pass per file."""
    pattern = re.compile(rb'"parent_asin"\s*:\s*"([^"]+)"')
    products, missing = {}, set(wanted)
    for path in paths:
        with path.open("rb") as stream:
            for line in stream:
                match = pattern.search(line)
                if match and match.group(1).decode() in missing:
                    product = json.loads(line)
                    # ASCII escapes keep U+2028/U+2029 inside strings (the shared reader uses str.splitlines()).
                    products[product["parent_asin"]] = json.dumps(product, ensure_ascii=True)
                    missing.discard(product["parent_asin"])
    return products, missing


def load_item_groups(source):
    item_group, suspicious = {}, []
    for group in STUDY_GROUPS:
        hint = re.compile(TITLE_HINTS[group], re.I)
        for product in read_group(source / "groups" / f"{group}.jsonl"):
            item_group[product["parent_asin"]] = group
            if not hint.search(product.get("title") or ""):
                suspicious.append(product["parent_asin"])
    return item_group, set(suspicious)


def prepare(source=METADATA, ratings=RATINGS, output=OUTPUT, per_group=USERS_PER_GROUP, seed=SEED, dry_run=False):
    if output.exists() and not dry_run:
        raise FileExistsError("Preserve the benchmark; use a new output to revise it")
    item_group, suspicious = load_item_groups(source)
    paths = [ratings[name] for name in sorted(ratings)]
    histories = candidate_histories(paths, item_group)
    users, pools = sample_users(histories, item_group, per_group, seed)
    data = {user: histories[user] for user in users}
    del histories
    split = leave_last_out(data)
    statistics = {"eligible_pool_by_group": pools, "per_group": per_group, **split_statistics(split, item_group)}
    if dry_run:
        return statistics
    items = sorted({row["item_id"] for part in split.values() for row in part})
    products, missing = metadata_for([source / f"meta_{name}.jsonl" for name in sorted(ratings)], set(items))
    for item in missing:  # kept so that interactions are not silently dropped; no content features exist for them
        products[item] = json.dumps({"parent_asin": item, "title": "", "categories": [], "details": {}, "images": []})
    output.mkdir(parents=True)
    with (output / "products.jsonl").open("w", encoding="utf-8") as stream:
        for item in items:
            print(products[item], file=stream)
    for name, rows in split.items():
        write_jsonl(output / f"{name}.jsonl", rows)
    write_jsonl(output / "train_graph_edges.jsonl", [
        {"source": row["user_id"], "target": row["item_id"], "relation": row["feedback_type"]} for row in split["train"]])
    (output / "id_maps.json").write_text(json.dumps({"users": {u: i for i, u in enumerate(sorted(data))},
                                                     "items": {p: i for i, p in enumerate(items)}}), encoding="utf-8")
    (output / "item_groups.json").write_text(json.dumps(
        {"groups": {item: item_group[item] for item in items if item in item_group},
         "title_hint_missing": sorted(suspicious & set(items))}), encoding="utf-8")
    (output / "popularity_metrics.json").write_text(
        json.dumps(popularity_report(split["train"], split["validation"], split["test"], items), indent=2), encoding="utf-8")
    train_items = {row["item_id"] for row in split["train"]}
    summary = {**statistics, "validation": len(split["validation"]), "test": len(split["test"]),
               "test_targets_without_train_edge": sum(row["item_id"] not in train_items for row in split["test"]),
               "items_without_metadata": len(missing)}
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    artifacts = ("products.jsonl", "train.jsonl", "validation.jsonl", "test.jsonl", "train_graph_edges.jsonl",
                 "id_maps.json", "item_groups.json", "popularity_metrics.json", "summary.json")
    manifest = {"schema_version": 1, "dataset": "Amazon Reviews 2023, Electronics + Cell_Phones 5-core, group study",
                "source_sha256": {**{f"ratings_{name}": sha256(path) for name, path in ratings.items()},
                                  "metadata_manifest": sha256(source / "manifest.json"),
                                  "preparer": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
                "config": {"positive_rating": POSITIVE_RATING, "min_user_items": MIN_USER_ITEMS, "groups": list(STUDY_GROUPS),
                           "users_per_group": per_group, "seed": seed, "user_selection": "group item in training history only",
                           "split": "per-user leave-last-out by timestamp; last=test, second last=validation"},
                "artifacts_sha256": {name: sha256(output / name) for name in artifacts},
                "limitations": ["Users are sampled by training history; results describe these users, not all shoppers.",
                                "Ratings are purchase-after reviews, not clicks.",
                                "The two 5-core files were filtered separately before being merged.",
                                "Per-user leave-last-out, not a global time cut.",
                                "Groups are category-path labels and include some accessories; title_hint_missing is a "
                                "pointer for checking, not an error rate.",
                                "Transductive catalog: items seen only in validation or test are candidates too.",
                                "Metadata is a static snapshot, not time-versioned."]}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--users-per-group", type=int, default=USERS_PER_GROUP)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--dry-run", action="store_true", help="print sizes only; write nothing")
    args = parser.parse_args()
    print(json.dumps(prepare(output=args.output, per_group=args.users_per_group, seed=args.seed, dry_run=args.dry_run),
                     indent=2))


if __name__ == "__main__":
    main()

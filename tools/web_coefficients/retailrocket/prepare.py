"""Prepare the downloaded RetailRocket CSVs for web_coefficients_v1."""

import json
from collections import Counter
from itertools import groupby
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize


DATA_DIR = Path(__file__).resolve().parents[3] / "rag/data/external/retailrocket"
SEED = 20261211
DAY_MS = 24 * 60 * 60 * 1000
WINDOW_MS = 14 * DAY_MS
CANDIDATE_LOOKBACK_MS = 30 * DAY_MS
MIN_HISTORY_EVENTS = 3
MAX_USERS = 3000
VECTOR_DIMENSIONS = 128
MIN_DOCUMENT_FREQUENCY = 2
EVENT_KINDS = {"view": "VIEW", "addtocart": "SAVE", "transaction": "MESSAGE"}
TARGET_KINDS = (EVENT_KINDS["addtocart"], EVENT_KINDS["transaction"])
PROPERTY_FILES = ("item_properties_part1.csv", "item_properties_part2.csv")
PROPERTY_DTYPES = {"timestamp": "int64", "itemid": "int32", "property": str, "value": str}
PROPERTY_CHUNK_ROWS = 500_000
ITEM_IDS_PER_BUCKET = 16_384


def write_json(path, data):
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")


def write_row(output, row):
    output.write(json.dumps(row, separators=(",", ":")) + "\n")


def bucket_properties(raw, scratch):
    # Both source files can contain an item's changes. Keep them together in bounded-size buckets.
    buckets = {}
    for filename in PROPERTY_FILES:
        for chunk in pd.read_csv(
            raw / filename,
            dtype=PROPERTY_DTYPES,
            keep_default_na=False,
            chunksize=PROPERTY_CHUNK_ROWS,
        ):
            properties = chunk[chunk["property"] != "available"]
            for bucket_id, rows in properties.groupby(properties["itemid"] // ITEM_IDS_PER_BUCKET):
                path = buckets.setdefault(bucket_id, scratch / f"properties_{bucket_id}.csv")
                rows.to_csv(path, mode="a", index=False, header=False)
    return [buckets[bucket_id] for bucket_id in sorted(buckets)]


def write_catalog(raw, scratch, output):
    category_tree = pd.read_csv(raw / "category_tree.csv", dtype=str, keep_default_na=False)
    parents = dict(category_tree.itertuples(index=False, name=None))
    item_ids = []
    with (output / "items.jsonl").open("w", encoding="utf-8") as items, (
        scratch / "documents.jsonl"
    ).open("w", encoding="utf-8") as documents:
        for path in bucket_properties(raw, scratch):
            rows = pd.read_csv(
                path, names=list(PROPERTY_DTYPES), dtype=PROPERTY_DTYPES, keep_default_na=False
            )
            # On a timestamp tie, the last row in source-file order wins.
            latest = (
                rows.sort_values("timestamp", kind="stable")
                .drop_duplicates(["itemid", "property"], keep="last")
                .sort_values(["itemid", "property"])
            )
            for item_id, entries in groupby(
                latest[["itemid", "property", "value"]].itertuples(index=False, name=None),
                key=lambda row: row[0],
            ):
                properties = {name: value for _, name, value in entries}
                category = properties.pop("categoryid", None)
                post = {
                    "item_id": item_id,
                    "categorySlug": category,
                    "parentCategory": parents.get(category) or None,
                }
                write_row(items, post)
                write_row(documents, [f"{name}={value}" for name, value in properties.items()])
                item_ids.append(item_id)
    return item_ids


def write_vectors(scratch, output, item_ids):
    # Each JSON entry is already a token, including any spaces and numeric prefixes in the value.
    with (scratch / "documents.jsonl").open(encoding="utf-8") as documents:
        matrix = TfidfVectorizer(
            analyzer=json.loads, min_df=MIN_DOCUMENT_FREQUENCY, dtype=np.float32
        ).fit_transform(documents)
    print(f"Fitting SVD on {matrix.shape[0]:,} items and {matrix.shape[1]:,} tokens", flush=True)
    vectors = TruncatedSVD(n_components=VECTOR_DIMENSIONS, random_state=SEED).fit_transform(matrix)
    if vectors.shape != (len(item_ids), VECTOR_DIMENSIONS) or not np.isfinite(vectors).all():
        raise ValueError("SVD did not yield the expected finite vectors")

    # Items without a usable text vector stay eligible for the recommender's metadata fallback.
    has_vector = np.any(vectors != 0, axis=1)
    if not has_vector.all():
        vectors = vectors[has_vector]
    vectors = normalize(vectors, copy=False).astype("<f4", copy=False)
    np.save(output / "vectors.npy", vectors)
    vector_ids = [item for item, keep in zip(item_ids, has_vector) if keep]
    write_json(output / "vector_ids.json", vector_ids)
    return len(vectors)


def read_events(raw):
    events = pd.read_csv(
        raw / "events.csv",
        usecols=["timestamp", "visitorid", "event", "itemid"],
        dtype={"timestamp": "int64", "visitorid": "int32", "event": "category", "itemid": "int32"},
    )
    event_column = events["event"]
    unknown_kinds = set(event_column.cat.categories).difference(EVENT_KINDS)
    if events.empty or event_column.isna().any() or unknown_kinds:
        raise ValueError("Missing events or unexpected event types in events.csv")
    events["event"] = event_column.cat.rename_categories(EVENT_KINDS)
    return events.sort_values("timestamp", kind="stable", ignore_index=True)


def event_counts(kinds):
    counts = Counter(kinds)
    return {kind: counts[kind] for kind in EVENT_KINDS.values()}


def select_targets(history, actions, candidates):
    item_histories = {}
    for user_id, items in history.groupby("visitorid", sort=False)["itemid"]:
        if len(items) >= MIN_HISTORY_EVENTS:
            item_histories[user_id] = set(items)

    targets = {}
    dropped = 0
    resolved_users = set()
    for user_id, item_id in actions[["visitorid", "itemid"]].itertuples(index=False, name=None):
        if user_id in resolved_users or user_id not in item_histories:
            continue
        if item_id in item_histories[user_id]:
            continue
        resolved_users.add(user_id)
        if item_id in candidates:
            targets[user_id] = item_id
        else:
            dropped += 1
    return targets, dropped


def write_split(output, events, catalog, window, start, end):
    timestamps = events["timestamp"].to_numpy()
    lookback, first, stop = timestamps.searchsorted([start - CANDIDATE_LOOKBACK_MS, start, end])
    candidates = catalog.intersection(events.iloc[lookback:first]["itemid"])
    write_json(output / f"candidates_{window}.json", sorted(candidates))

    window_events = events.iloc[first:stop]
    actions = window_events[window_events["event"].isin(TARGET_KINDS)]
    preceding = events.iloc[:first]
    history = preceding[preceding["visitorid"].isin(actions["visitorid"])]
    targets, dropped = select_targets(history, actions, candidates)
    users = sorted(targets)
    if len(users) > MAX_USERS:
        users = sorted(np.random.default_rng(SEED).choice(users, size=MAX_USERS, replace=False))

    lengths = []
    history_kinds = Counter()
    selected_history = history[history["visitorid"].isin(users)]
    with (output / f"{window}.jsonl").open("w", encoding="utf-8") as records:
        for user_id, rows in selected_history.groupby("visitorid", sort=True):
            target = targets[user_id]
            if target not in candidates or target in set(rows["itemid"]):
                raise ValueError(f"Invalid {window} target for user {user_id}")
            if len(rows) < MIN_HISTORY_EVENTS or (rows["timestamp"] >= start).any():
                raise ValueError(f"Invalid {window} history for user {user_id}")
            lengths.append(len(rows))
            history_kinds.update(rows["event"])
            record = {
                "user_id": int(user_id),
                "history": list(
                    rows[["itemid", "event", "timestamp"]].itertuples(index=False, name=None)
                ),
                "target": target,
                "window": window,
            }
            write_row(records, record)

    eligible = len(targets) + dropped
    return {
        "start_ms": start,
        "end_ms_exclusive": end,
        "users": len(lengths),
        "candidate_items": len(candidates),
        "eligible_users_before_candidate_check": eligible,
        "dropped_target_not_in_candidates": dropped,
        "target_in_candidates_rate_before_filter": len(targets) / eligible if eligible else None,
        "target_in_candidates_rate": 1.0 if lengths else None,
        "mean_history_length": mean(lengths) if lengths else None,
        "median_history_length": median(lengths) if lengths else None,
        "history_event_counts": event_counts(history_kinds),
        "window_event_counts": event_counts(window_events["event"]),
    }


def main():
    raw = DATA_DIR / "raw"
    with TemporaryDirectory(dir=DATA_DIR, prefix="prepare-") as temporary:
        scratch = Path(temporary)
        output = scratch / "prepared"
        output.mkdir()
        print("Resolving latest item properties", flush=True)
        item_ids = write_catalog(raw, scratch, output)
        vector_count = write_vectors(scratch, output, item_ids)

        print("Preparing chronological splits", flush=True)
        events = read_events(raw)
        end = int(events["timestamp"].iloc[-1]) + 1  # Include the last recorded millisecond.
        test_start = end - WINDOW_MS
        catalog = set(item_ids)
        summary = {
            "seed": SEED,
            "items": len(item_ids),
            "vector_items": vector_count,
            "items_without_vector": len(item_ids) - vector_count,
            "vector_dimensions": VECTOR_DIMENSIONS,
            "event_counts": event_counts(events["event"]),
            "candidate_rule": "Each pool excludes the history items of the user at scoring time.",
            "validation": write_split(
                output, events, catalog, "validation", test_start - WINDOW_MS, test_start
            ),
            "test": write_split(output, events, catalog, "test", test_start, end),
        }
        # Publish the completion marker after all the prepared files are in place.
        prepared = DATA_DIR / "prepared"
        prepared.mkdir(exist_ok=True)
        summary_path = prepared / "summary.json"
        summary_path.unlink(missing_ok=True)
        for path in output.iterdir():
            path.replace(prepared / path.name)
        summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared data written to {prepared}", flush=True)


if __name__ == "__main__":
    main()

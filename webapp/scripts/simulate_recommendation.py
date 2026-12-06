"""Simulated users on the demo posts: does forgetting old events and diversifying help? Run inside the ai-service container."""
import json
import random
import sqlite3
import statistics
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, "/app")
from recommend.recommender import ContentRecommender, _content_vectors  # noqa: E402
from settings import RecommendationConfig  # noqa: E402
from store import Store  # noqa: E402

SRC = "/app/data/ai.sqlite3"
DST = "/tmp/sim.sqlite3"
src = sqlite3.connect(f"file:{SRC}?mode=ro", uri=True)
dst = sqlite3.connect(DST)
src.backup(dst)
dst.execute("DELETE FROM events")
dst.commit()
models = {channel: model for channel, model in dst.execute("SELECT DISTINCT channel, model FROM post_vectors")
          if channel in ("text", "image")}
dst.close()

store = Store(DST)
posts = store.posts()
items = _content_vectors(store.recommendation_data(1, models)[2], 0.5)

# A "taste" is a category plus a price band inside it (cheap, middle, dear third).
by_category = defaultdict(list)
for post_id, post in posts.items():
    if post.get("price"):
        by_category[post["categorySlug"]].append((post["price"], post_id))
group_of = {}
for category, rows in by_category.items():
    rows.sort()
    for index, (_, post_id) in enumerate(rows):
        group_of[post_id] = (category, min(2, 3 * index // len(rows)))
groups = defaultdict(list)
for post_id, group in group_of.items():
    groups[group].append(post_id)
GROUPS = {g: ids for g, ids in groups.items() if len(ids) >= 14}
print("tastes:", {f"{g[0]}-{g[1]}": len(v) for g, v in GROUPS.items()}, "posts:", len(posts), "with vectors:", len(items))

CONFIGS = {
    "forget off, diversify off": RecommendationConfig(history_half_life=0, diversity=1),
    "forget on, diversify off": RecommendationConfig(history_half_life=20, diversity=1),
    "forget off, diversify on": RecommendationConfig(history_half_life=0, diversity=0.7),
    "forget on, diversify on (web)": RecommendationConfig(history_half_life=20, diversity=0.7),
}
KINDS = ["VIEW"] * 7 + ["LIKE"] * 2 + ["SAVE"]


def diversity_of(ids):
    vectors = [items[i] for i in ids if i in items]
    if len(vectors) < 2:
        return float("nan")
    sims = [float(a @ b) for k, a in enumerate(vectors) for b in vectors[k + 1:]]
    return 1 - statistics.fmean(sims)


def run(scenario, seed, users=60):
    rng = random.Random(seed)
    keys = list(GROUPS)
    cases, uid_base = [], 10_000 * (seed + 1) + (0 if scenario == "stable" else 5_000)
    for n in range(users):
        uid = uid_base + n
        if scenario == "stable":
            taste = rng.choice(keys)
            pool = rng.sample(GROUPS[taste], len(GROUPS[taste]))
            history, relevant = pool[:9], pool[9:13]
            events = [(p, rng.choice(KINDS)) for p in history]
            others = [p for p in posts if group_of.get(p) != taste]
            events = events[:4] + [(rng.choice(others), "VIEW")] + events[4:]
        else:
            first, second = rng.sample(keys, 2)
            while first[0] == second[0]:
                first, second = rng.sample(keys, 2)
            a, b = rng.sample(GROUPS[first], 12), rng.sample(GROUPS[second], len(GROUPS[second]))
            events = [(p, rng.choice(KINDS)) for p in a] + [(p, rng.choice(KINDS)) for p in b[:5]]
            relevant = b[5:9]
        for post_id, kind in events:
            store.record_event(uid, post_id, kind)
        cases.append((uid, relevant, {p for p, _ in events}))
    popularity = Counter()
    with store.connection() as db:
        for (post_id,) in db.execute("SELECT post_id FROM events"):
            popularity[post_id] += 1
    results = defaultdict(list)
    for uid, relevant, seen in cases:
        candidates = [p for p in posts if p not in seen and posts[p].get("authorId") != uid]
        rankings = {
            "random": rng.sample(candidates, len(candidates)),
            "popular": sorted(candidates, key=lambda p: -popularity[p]),
        }
        for name, config in CONFIGS.items():
            rankings[name] = [p for p, _, _ in ContentRecommender(store, models, config).recommend(uid, 10)]
        for name, ranking in rankings.items():
            top = ranking[:10]
            hit = sum(p in relevant for p in top)
            categories = {posts[p]["categorySlug"] for p in top}
            brands = {posts[p].get("brand") for p in top}
            results[name].append((hit > 0, hit / len(relevant), diversity_of(top), len(categories), len(brands)))
    return results


out = {}
for scenario in ("stable", "drift"):
    merged = defaultdict(list)
    for seed in range(5):
        for name, rows in run(scenario, seed).items():
            merged[name].extend(rows)
    out[scenario] = {}
    print(f"\n== {scenario}  (5 seeds x 60 simulated users = 300 users)")
    print(f"{'method':32} {'Hit@10':>7} {'Recall@10':>9} {'ILD@10':>7} {'categories':>10} {'brands':>7}")
    for name, rows in merged.items():
        arr = np.array(rows, dtype=float)
        mean = arr.mean(axis=0)
        rng = np.random.default_rng(0)
        boots = [arr[rng.integers(0, len(arr), len(arr))][:, 0].mean() for _ in range(1000)]
        low, high = np.percentile(boots, [2.5, 97.5])
        out[scenario][name] = {"hit": float(mean[0]), "recall": float(mean[1]), "ild": float(np.nanmean(arr[:, 2])),
                               "categories": float(mean[3]), "brands": float(mean[4]), "hit_ci": [float(low), float(high)]}
        print(f"{name:32} {mean[0]:7.3f} {mean[1]:9.3f} {np.nanmean(arr[:, 2]):7.3f} {mean[3]:10.2f} {mean[4]:7.2f}   hit CI [{low:.3f}, {high:.3f}]")
    def paired(a_name, b_name, column):
        a = np.array(merged[a_name], dtype=float)[:, column]
        b = np.array(merged[b_name], dtype=float)[:, column]
        rng = np.random.default_rng(1)
        diffs = [(a - b)[rng.integers(0, len(a), len(a))].mean() for _ in range(2000)]
        return float((a - b).mean()), [float(x) for x in np.nanpercentile(diffs, [2.5, 97.5])]
    print("paired difference (95% bootstrap interval):")
    for label, a_name, b_name, column in (
            ("Hit@10, forget on - off", "forget on, diversify off", "forget off, diversify off", 0),
            ("Hit@10, web - plain", "forget on, diversify on (web)", "forget off, diversify off", 0),
            ("Hit@10, web - popular", "forget on, diversify on (web)", "popular", 0),
            ("ILD@10, diversify on - off", "forget off, diversify on", "forget off, diversify off", 2),
            ("brands, diversify on - off", "forget off, diversify on", "forget off, diversify off", 4)):
        print(f"  {label:30}", paired(a_name, b_name, column))
    out[scenario]["paired"] = {}
json.dump(out, open("/tmp/sim_result.json", "w"), indent=1)

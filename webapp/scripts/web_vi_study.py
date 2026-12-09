"""web_vi_study_v1 (config/experiments/web_vi_study_v1.json): channel weights on Vietnamese queries over the web's posts.

Stages, in order:
  export  copy every post the AI service indexes to catalog.json (needs the stack running) and print its SHA-256
  cards   draw the query targets, split them by target post and write one fact card per query (no query is written)
  photos  pick the 30 targets of the photo queries (15 validation, 15 test) for the team to find photos of
  evaluate  sweep the channel weights on one split with the web ranking (needs the stack running); the test split
            runs once, with --run-test-once, on reviewed queries after validation_results.json exists
  draft   join the cards with the drafted texts (queries_draft_text.tsv), run the leakage checks, write queries_draft.json

Run:  python -X utf8 webapp/scripts/web_vi_study.py export
      python -X utf8 webapp/scripts/web_vi_study.py cards
"""
import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = json.loads((ROOT / "config" / "experiments" / "web_vi_study_v1.json").read_text(encoding="utf-8"))
OUT = ROOT / "webapp" / "docs" / "ket_qua" / "web_vi_study_v1"
CONTAINER = "backend-ai-service-1"
SEED = PROTOCOL["split"]["seed"]
GROUPS = ("dien-thoai", "laptop", "tai-nghe")
TYPES = tuple(PROTOCOL["queries"]["types"])
SEEDING_NOTICE = "Bài đăng minh hoạ tạo từ dữ liệu công khai Amazon Reviews 2023"
FIELDS = ("title", "description", "categorySlug", "brand", "model", "price", "condition", "conditionPercent",
          "specs", "imageUrls")
# Specs that say something a shopper could ask for by number or capability.
SPEC_FIELDS = {"ramGb", "storageGb", "screenInch", "batteryHealth", "batteryMah", "refreshHz", "mainCameraMp",
               "wiredChargeW", "batteryWh", "weightKg", "cpu", "gpu", "connectivity", "noiseCancelling", "panelType"}

DUMP = """
import json, sys
sys.path.insert(0, "/app")
from store import Store
print(json.dumps(Store("/app/data/ai.sqlite3").posts(), ensure_ascii=False))
"""


def export(_):
    raw = subprocess.run(["docker", "exec", CONTAINER, "python", "-X", "utf8", "-c", DUMP], check=True,
                         capture_output=True, text=True, encoding="utf-8").stdout
    posts = {int(post_id): post for post_id, post in json.loads(raw).items()}
    catalog = []
    for post_id in sorted(posts):
        post = posts[post_id]
        row = {"id": post_id, **{field: post.get(field) for field in FIELDS}}
        row["origin"] = "en" if (post.get("description") or "").startswith(SEEDING_NOTICE) else "vi"
        row["family"] = family(row)
        catalog.append(row)
    expected = PROTOCOL["catalog"]["expected_counts"]
    counts = Counter(row["categorySlug"] for row in catalog)
    if {group: counts[group] for group in GROUPS} != {group: expected[group] for group in GROUPS}:
        sys.exit(f"catalog counts {dict(counts)} differ from the protocol {expected}: update the protocol first")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "catalog.json"
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(catalog)} posts {dict(counts)} origin {dict(Counter(r['origin'] for r in catalog))}")
    print(f"sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


def family(row):
    if row.get("model"):
        return "|".join(part.strip().lower() for part in (row["categorySlug"], row["brand"] or "", row["model"]))
    return f"post:{row['id']}"


def banned_words(row):
    words = set()
    for value in (row.get("brand"), row.get("model")):
        words.update(word.lower() for word in re.findall(r"\w+", value or "") if len(word) > 1)
    if row["origin"] == "en":
        # Amazon titles start with the maker's name, also when the post's brand field is "Khác".
        first = re.findall(r"\w+", row["title"] or "")
        if first:
            words.add(first[0].lower())
    return words


def phrases(row):
    banned = banned_words(row)
    if row["origin"] == "vi":
        pieces = re.split(r"[.\n;!?]+|, ", row["description"] or "")
        limit = 10
    else:
        pieces = re.split(r"[,()\[\]|/–-]+", row["title"] or "")
        limit = 4
    kept = []
    for piece in pieces:
        words = [word for word in piece.split() if word.strip()]
        if not words or any(re.search(r"\d", word) for word in words):
            continue
        if any(re.sub(r"\W", "", word).lower() in banned for word in words):
            continue
        if row["origin"] == "en":
            words = words[:limit]
        elif len(words) > limit:
            continue
        text = " ".join(words).strip(" :")
        if len(text) > 3 and text.lower() not in (k.lower() for k in kept):
            kept.append(text)
    return kept[:3]


def base_card(row):
    return {"group": row["categorySlug"], "specs": dict(row["specs"] or {}), "price": row["price"],
            "condition": row["condition"], "phrases": phrases(row)}


def supported_types(row, card):
    types = []
    if any(field in SPEC_FIELDS for field in card["specs"]):
        types.append("specification")
    if card["specs"].get("color"):
        types.append("appearance")
    if row.get("brand") and row["brand"] != "Khác":
        types.append("brand")
    if card["phrases"] or card["specs"]:
        types.append("need")
    return types


def split_posts(by_group, rng):
    """Split by target post, within each group: half the posts to validation, half to test."""
    split_of = {}
    for group in GROUPS:
        ids = sorted(row["id"] for row in by_group[group])
        rng.shuffle(ids)
        for index, post_id in enumerate(ids):
            split_of[post_id] = "validation" if index < len(ids) / 2 else "test"
    return split_of


def cards(_):
    catalog = json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))
    rng = random.Random(SEED)
    by_group = defaultdict(list)
    for row in catalog:
        by_group[row["categorySlug"]].append(row)
    split_of = split_posts(by_group, rng)

    queries = []
    for group in GROUPS:
        need = PROTOCOL["queries"]["per_group_text"][group]
        rows = {}
        for row in by_group[group]:
            if supported_types(row, base_card(row)):
                rows[row["id"]] = row
            else:
                print(f"post {row['id']} stays in the catalog but cannot be a target: its card supports no query type")
        order = []
        while len(order) < need:  # every post once before any post twice
            ids = sorted(rows)
            rng.shuffle(ids)
            order.extend(ids)
        type_count = Counter()
        used = defaultdict(set)
        for post_id in order[:need]:
            row = rows[post_id]
            card = base_card(row)
            options = [t for t in supported_types(row, card) if t not in used[post_id]] or supported_types(row, card)
            chosen = min(options, key=lambda t: (type_count[t], TYPES.index(t)))
            type_count[chosen] += 1
            used[post_id].add(chosen)
            if chosen == "brand":
                card["brand"] = row["brand"]
            queries.append({"qid": f"q{len(queries) + 1:03d}", "target": post_id, "family": row["family"],
                            "origin": row["origin"], "split": split_of[post_id], "type": chosen, "card": card})

    path = OUT / "cards.json"
    path.write_text(json.dumps(queries, ensure_ascii=False, indent=1), encoding="utf-8")
    table = Counter((q["card"]["group"], q["split"], q["type"]) for q in queries)
    for group in GROUPS:
        for split in ("validation", "test"):
            print(group, split, {t: table[(group, split, t)] for t in TYPES})
    print("origin", dict(Counter((q["split"], q["origin"]) for q in queries)))
    print(f"{len(queries)} cards, sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


def photos(_):
    """Pick the 30 targets of the photo queries: per model family one post in validation and one in test.

    Only posts with a model qualify, because the team has to find a photo of exactly that model. Within a family the
    two posts take different colours when the family has them. The team fills photo_source and photo_file."""
    catalog = json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))
    by_group = defaultdict(list)
    for row in catalog:
        by_group[row["categorySlug"]].append(row)
    split_of = split_posts(by_group, random.Random(SEED))
    rng = random.Random(SEED + 1)
    families = defaultdict(list)
    for row in catalog:
        if row["model"]:
            families[row["family"]].append(row)
    per_split = PROTOCOL["queries"]["count"]["photo"] // 2
    picked = []
    for split in ("validation", "test"):
        chosen = []
        # One post at a time from the family with the fewest posts taken so far (then the most posts left), so every
        # family gives one post before any gives two; a second post takes another colour when the family has one.
        while len(chosen) < per_split:
            left = {key: [r for r in sorted(members, key=lambda r: r["id"]) if split_of[r["id"]] == split
                          and r not in chosen] for key, members in families.items()}
            left = {key: rows_ for key, rows_ in left.items() if rows_}
            taken = Counter(r["family"] for r in chosen)
            key = min(left, key=lambda k: (taken[k], -len(left[k]), k))
            used = {(r["specs"] or {}).get("color") for r in chosen if r["family"] == key}
            options = [r for r in left[key] if (r["specs"] or {}).get("color") not in used] or left[key]
            chosen.append(rng.choice(options))
        picked += chosen
    rows = []
    for row in sorted(picked, key=lambda r: (r["categorySlug"], split_of[r["id"]], r["id"])):
        rows.append({"pid": f"p{len(rows) + 1:02d}", "target": row["id"], "split": split_of[row["id"]],
                     "group": row["categorySlug"], "family": row["family"], "brand": row["brand"],
                     "model": row["model"], "color": (row["specs"] or {}).get("color"),
                     "title": row["title"], "own_photos": len(row["imageUrls"] or []),
                     "photo_rule": "a photo of exactly this model that is not one of the photos of any post of the "
                                   "catalog, and a different photo from the other photo query of the same model",
                     "photo_source": None, "photo_file": None, "optional_text": None})
    path = OUT / "photo_targets.json"
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(rows), dict(Counter((r["split"], r["group"]) for r in rows)))


# Runs inside the ai-service container: for every query, the ranks of each channel, the state of each condition
# per post and the ranking the web itself returns. The weights are then swept on the host with the same formula.
WORKER = """
import json, sys, time
sys.path.insert(0, "/app")
from collections import Counter
from time import monotonic
from search.constraints import STATE_ORDER, check_constraint, parse_constraints
from search.embeddings import Embeddings
from search.encoders import EncoderConfig
from search.ranking import rank_posts
from search.retrieval import BM25Retriever, VectorRetriever, category_matches
from settings import RankingConfig
from store import Store, newest_first

job = json.load(sys.stdin)
store = Store("/app/data/ai.sqlite3")
embeddings = Embeddings.create(EncoderConfig.load(), "local", None)
while embeddings.status() == "loading":
    time.sleep(1)
if embeddings.status() != "ready":
    sys.exit("encoders are not ready")
config = RankingConfig.load()
posts, vectors = store.search_data(embeddings.model_keys())
brands = [post["brand"] for post in posts.values()]
out = {"ranking_version": config.version, "models": embeddings.model_keys(), "posts": len(posts), "queries": []}
for query in job["queries"]:
    text = query["text"]
    constraints = parse_constraints(text, brands)
    eligible = {i: p for i, p in posts.items() if category_matches(p, constraints)}
    deadline = monotonic() + 120

    def channel(name, rows):
        return VectorRetriever([row for row in rows if row[0] in eligible],
                               lambda t: embeddings.embed_query(name, t, deadline))

    channels = {"bm25": BM25Retriever(eligible), **{name: channel(name, rows) for name, rows in vectors.items()}}
    ranks = {}
    for name, retriever in channels.items():
        ranks[name] = {str(post_id): rank for rank, (post_id, _) in
                       enumerate(retriever.search(text, config.channel_depth), start=1)}
    order = newest_first(eligible)
    counts = {}
    for post_id in order:
        states = Counter(check_constraint(posts[post_id], c)["state"] for c in constraints)
        counts[str(post_id)] = [states[state] for state in STATE_ORDER]
    web = rank_posts(eligible, channels["bm25"], text, constraints, 10, config,
                     {name: r for name, r in channels.items() if name != "bm25"})
    out["queries"].append({"qid": query["qid"], "constraints": [c["name"] for c in constraints], "order": order,
                           "counts": counts, "ranks": ranks, "web_top10": [r["postId"] for r in web],
                           "ranking_k0": config.k0, "ranking_weights": config.weights})
print(json.dumps(out))
"""

CHANNELS = ("bm25", "text", "image")
NAMED = PROTOCOL["weights"]["named_settings"]
_RANKING = json.loads((ROOT / "webapp" / "ai-service" / "config" / "ranking.json").read_text(encoding="utf-8"))
WEB_ABC = {key: _RANKING[key] for key in ("a", "b", "c")}
TOP = 10


def fuse(query, weights, abc, k0):
    """The ranking of ranking.rank_posts for one query: rrf / top + a * satisfied - b * unknown - c * violated."""
    top = sum(weights[name] for name in CHANNELS) / (k0 + 1)
    scored = []
    for post_id in query["order"]:
        key = str(post_id)
        rrf = 0.0
        for name in CHANNELS:
            rank = query["ranks"][name].get(key)
            if rank is not None:
                rrf += weights[name] / (k0 + rank)
        satisfied, unknown, violated = query["counts"][key]
        scored.append((rrf / top + abc["a"] * satisfied - abc["b"] * unknown - abc["c"] * violated, post_id))
    scored.sort(key=lambda item: item[0], reverse=True)  # stable: ties keep the newest-first order, as the web does
    return [post_id for _, post_id in scored]


def query_metrics(ranked, target, members):
    import math
    gains = {post_id: 1 for post_id in members}
    gains[target] = 2
    top = ranked[:TOP]
    dcg = sum(gains.get(post_id, 0) / math.log2(rank + 2) for rank, post_id in enumerate(top))
    ideal = sum(gain / math.log2(rank + 2) for rank, gain in enumerate(sorted(gains.values(), reverse=True)[:TOP]))
    hit = target in top
    related = sum(1 for post_id in top if post_id in gains)
    return {"ndcg": dcg / ideal, "hit": float(hit), "mrr": 1 / (top.index(target) + 1) if hit else 0.0,
            "precision": related / TOP, "recall": related / len(gains)}


class Evaluation:
    """Per-query numbers of one setting, ready for slices, coverage and paired comparisons."""

    def __init__(self, data, rows, catalog_size):
        self.data, self.rows, self.catalog_size = data, rows, catalog_size
        self.metric_names = ("ndcg", "hit", "mrr", "precision", "recall")

    def run(self, weights, abc=WEB_ABC, k0=None):
        import numpy as np
        k0 = self.data["queries"][0]["ranking_k0"] if k0 is None else k0
        per_query, shown = [], set()
        rankings = []
        for query, row in zip(self.data["queries"], self.rows):
            ranked = fuse(query, weights, abc, k0)
            rankings.append(ranked)
            shown.update(ranked[:TOP])
            per_query.append(query_metrics(ranked, row["target"], row["members"]))
        arrays = {name: np.array([m[name] for m in per_query]) for name in self.metric_names}
        return {"arrays": arrays, "coverage": len(shown) / self.catalog_size, "rankings": rankings}

    def summary(self, result, mask=None):
        import numpy as np
        mask = np.ones(len(self.rows), dtype=bool) if mask is None else mask
        summary = {name: float(values[mask].mean()) for name, values in result["arrays"].items()}
        summary["queries"] = int(mask.sum())
        return summary

    def slices(self, result):
        import numpy as np
        masks = {"all": np.ones(len(self.rows), dtype=bool)}
        for field in ("group", "type", "origin"):
            for value in sorted({row[field] for row in self.rows}):
                masks[f"{field}={value}"] = np.array([row[field] == value for row in self.rows])
        return {name: self.summary(result, mask) for name, mask in masks.items() if mask.any()}


def l1(a, b):
    return sum(abs(a[name] - b.get(name, 0.0)) for name in CHANNELS)


def text_grid():
    return [{"bm25": i / 10, "text": j / 10, "image": (10 - i - j) / 10} for i in range(11) for j in range(11 - i)]


def paired(diffs, rng):
    """Paired bootstrap interval of the mean difference and a sign-flip permutation p-value."""
    import numpy as np
    n = len(diffs)
    boot = np.array([diffs[rng.integers(0, n, n)].mean() for _ in range(10000)])
    flips = rng.choice([-1.0, 1.0], size=(100000, n))
    p = float((np.abs((flips * diffs).mean(axis=1)) >= abs(diffs.mean()) - 1e-12).mean())
    return {"mean": float(diffs.mean()), "ci95": [float(x) for x in np.percentile(boot, [2.5, 97.5])], "p": p}


def holm(p_values):
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted, running = [None] * len(p_values), 0.0
    for step, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - step) * p_values[index]))
        adjusted[index] = running
    return adjusted


def problem_evidence(evaluation, unguarded_run, web_run):
    """Section 1.4: how often the unguarded hybrid shows a post that breaks or leaves open a stated condition."""
    import numpy as np
    keep = [i for i, q in enumerate(evaluation.data["queries"]) if any(name != "category" for name in q["constraints"])]
    out = {"queries_with_a_condition": len(keep), "queries": len(evaluation.rows)}
    for label, run in (("unguarded_hybrid", unguarded_run), ("web_ranking", web_run)):
        slots = violating = unknown = 0
        for i in keep:
            query = evaluation.data["queries"][i]
            for post_id in run["rankings"][i][:TOP]:
                satisfied, unk, vio = query["counts"][str(post_id)]
                slots += 1
                violating += vio > 0
                unknown += (unk > 0 and vio == 0)
        out[label] = {"top10_slots": slots, "violating_share": violating / slots if slots else None,
                      "unknown_share": unknown / slots if slots else None}
    drop_violated = drop_unknown = empty_violated = empty_unknown = 0
    for i in keep:
        counts = list(evaluation.data["queries"][i]["counts"].values())
        clean = sum(1 for s, u, v in counts if v == 0)
        sure = sum(1 for s, u, v in counts if v == 0 and u == 0)
        drop_violated += clean < TOP
        drop_unknown += sure < TOP
        empty_violated += max(0, TOP - clean)
        empty_unknown += max(0, TOP - sure)
    n = len(keep) or 1
    out["hard_filter"] = {"drop_violated_leaves_fewer_than_10": drop_violated / n,
                          "drop_violated_and_unknown_leaves_fewer_than_10": drop_unknown / n,
                          "empty_slot_share_drop_violated": empty_violated / (TOP * n),
                          "empty_slot_share_drop_violated_and_unknown": empty_unknown / (TOP * n)}
    return out


def git_head():
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def evaluate(args):
    import numpy as np
    results_dir = OUT / "results"
    results_dir.mkdir(exist_ok=True)
    queries_path = OUT / args.queries
    queries = json.loads(queries_path.read_text(encoding="utf-8"))["queries"]
    catalog = {row["id"]: row for row in json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))}
    members = defaultdict(list)
    for row in catalog.values():
        members[row["family"]].append(row["id"])
    chosen_rows = [q for q in queries if q["split"] == args.split]
    if args.split == "test":
        saved = results_dir / "validation_results.json"
        target = results_dir / "test_results.json"
        if "draft" in args.queries or not args.run_test_once or not saved.exists() or target.exists():
            sys.exit("test is read once: it needs reviewed queries (not a draft), validation_results.json written "
                     "first, --run-test-once, and no earlier test_results.json")
    rows = [{"qid": q["qid"], "target": q["target"], "group": q["group"], "type": q["type"],
             "origin": catalog[q["target"]]["origin"], "members": members[catalog[q["target"]]["family"]]}
            for q in chosen_rows]
    job = json.dumps({"queries": [{"qid": q["qid"], "text": q["final"]} for q in chosen_rows]}, ensure_ascii=False)
    raw = subprocess.run(["docker", "exec", "-i", CONTAINER, "python", "-X", "utf8", "-c", WORKER], input=job,
                         check=True, capture_output=True, text=True, encoding="utf-8").stdout
    data = json.loads(raw)
    evaluation = Evaluation(data, rows, len(catalog))
    web = data["queries"][0]["ranking_weights"]
    scale = sum(web[name] for name in CHANNELS)
    web_now = {name: web[name] / scale for name in CHANNELS}
    # The sweep must reproduce the web: same top 10 as the service for the current weights.
    check = evaluation.run({name: web[name] for name in CHANNELS})
    mismatches = [q["qid"] for q, ranked in zip(data["queries"], check["rankings"]) if ranked[:TOP] != q["web_top10"]]
    if mismatches:
        sys.exit(f"the host ranking differs from the service for {len(mismatches)} queries, e.g. {mismatches[:5]}")
    meta = {"split": args.split, "protocol": PROTOCOL["name"], "queries_file": args.queries,
            "queries_sha256": hashlib.sha256(queries_path.read_bytes()).hexdigest(),
            "catalog_sha256": hashlib.sha256((OUT / "catalog.json").read_bytes()).hexdigest(),
            "repo_head": git_head(), "ranking_version": data["ranking_version"], "encoders": data["models"],
            "queries": len(rows), "web_matches_service": True,
            "no_category_found": sum(1 for q in data["queries"] if "category" not in q["constraints"])}
    named = {name: dict(weights) for name, weights in NAMED.items() if "photo" not in weights}
    named["web_current_text"] = named.get("web_current_text", web_now)
    rng = np.random.default_rng(SEED)

    if args.split == "validation":
        grid = {f"grid_{w['bm25']:.1f}_{w['text']:.1f}_{w['image']:.1f}": w for w in text_grid()}
        runs = {name: (w, evaluation.run(w)) for name, w in {**grid, **named}.items()}
        anchor = named["web_current_text"]
        best = min((n for n in grid), key=lambda n: (-round(float(runs[n][1]["arrays"]["ndcg"].mean()), 12),
                                                     -float(runs[n][1]["arrays"]["hit"].mean()), l1(grid[n], anchor)))
        chosen = grid[best]
        sensitivity = {str(k0): evaluation.summary(evaluation.run(chosen, k0=k0)) for k0 in (10, 30, 60, 100)}
        report = {"meta": meta, "chosen": {"name": best, "weights": chosen},
                  "grid": {n: evaluation.summary(runs[n][1]) | {"coverage": runs[n][1]["coverage"],
                                                                "weights": grid[n]} for n in grid},
                  "named": {n: {"weights": w, "coverage": runs[n][1]["coverage"],
                                "slices": evaluation.slices(runs[n][1])} for n, w in named.items()},
                  "chosen_slices": evaluation.slices(runs[best][1]), "k0_sensitivity": sensitivity,
                  "problem_evidence_on_validation_only_for_checking":
                      problem_evidence(evaluation, evaluation.run(anchor, {"a": 0, "b": 0, "c": 0}),
                                       runs["web_current_text"][1])}
        path = results_dir / f"validation_results{'' if 'draft' not in args.queries else '_SMOKE_DRAFT'}.json"
        top = sorted(grid, key=lambda n: -runs[n][1]["arrays"]["ndcg"].mean())[:5]
        print("chosen", best, chosen)
        for n in top:
            print(" ", n, {k: round(v, 4) for k, v in evaluation.summary(runs[n][1]).items()})
        for n in named:
            print(" ", n, {k: round(v, 4) for k, v in evaluation.summary(runs[n][1]).items()})
    else:
        chosen = json.loads(saved.read_text(encoding="utf-8"))["chosen"]["weights"]
        settings = {"chosen": chosen, **named}
        runs = {name: evaluation.run(w) for name, w in settings.items()}
        stats = {}
        for other in ("web_current_text", "amazon_best"):
            diffs = runs["chosen"]["arrays"]["ndcg"] - runs[other]["arrays"]["ndcg"]
            stats[other] = paired(diffs, rng)
        adjusted = holm([stats[o]["p"] for o in stats])
        for o, value in zip(stats, adjusted):
            stats[o]["p_holm"] = value
        report = {"meta": meta, "chosen": chosen, "primary_comparisons": stats,
                  "settings": {n: {"weights": settings[n], "coverage": runs[n]["coverage"],
                                   "slices": evaluation.slices(runs[n])} for n in settings},
                  "problem_evidence": problem_evidence(evaluation,
                                                       evaluation.run(named["web_current_text"], {"a": 0, "b": 0, "c": 0}),
                                                       runs["web_current_text"])}
        path = target
        print("chosen vs web_current_text", stats["web_current_text"])
        print("chosen vs amazon_best", stats["amazon_best"])
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", path.relative_to(ROOT), "sha256", hashlib.sha256(path.read_bytes()).hexdigest())


WRITER = "Claude Sonnet 5.5 (claude-sonnet-5-5), run inside Claude Code"
WRITER_PROMPT = ("Write one Vietnamese search query a shopper could type, for the post described by the fact card "
                 "(group, specs, colour, price, condition, up to three short phrases, brand only for type 'brand'). "
                 "Follow the query type of the card: specification = numbers with units or explicit capabilities; "
                 "appearance = colour or visible form; brand = names the brand, never the model; need = a use or "
                 "need in everyday words, no numbers. Do not use the model name or copy the title or description.")


def words_of(text):
    return re.findall(r"\w+", (text or "").lower())


def leaks(text, row):
    """Reasons the query leaks the target: its model name, or 5+ consecutive words shared with title or description."""
    reasons = []
    query = words_of(text)
    joined = " ".join(query)
    model = " ".join(words_of(row.get("model")))
    if model and re.search(rf"(?<!\w){re.escape(model)}(?!\w)", joined):
        reasons.append(f"model name '{row['model']}'")
    brand_words = set(words_of(row.get("brand")))
    for token in words_of(row.get("model")):
        if token not in brand_words and len(token) >= 3 and token in query and (any(c.isdigit() for c in token)
                                                                              or token == words_of(row["model"])[0]):
            reasons.append(f"model word '{token}'")
    for field in ("title", "description"):
        source = words_of(row.get(field))
        grams = {tuple(source[i:i + 5]) for i in range(len(source) - 4)}
        for i in range(len(query) - 4):
            if tuple(query[i:i + 5]) in grams:
                reasons.append(f"5 words shared with {field}: '{' '.join(query[i:i + 5])}'")
                break
    return reasons


def draft(_):
    """Join the fact cards with the drafted texts, check leakage and write queries_draft.json for the team to review."""
    catalog = {row["id"]: row for row in json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))}
    cards_ = json.loads((OUT / "cards.json").read_text(encoding="utf-8"))
    texts = {}
    for line in (OUT / "queries_draft_text.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip():
            qid, text = line.split("\t", 1)
            texts[qid] = text.strip()
    if set(texts) != {q["qid"] for q in cards_}:
        sys.exit("the drafted texts and the fact cards do not cover the same query ids")
    rows, rejected = [], []
    for card in cards_:
        text = texts[card["qid"]]
        reasons = leaks(text, catalog[card["target"]])
        if card["type"] == "need" and re.search(r"\d", text):
            reasons.append("need query contains a digit")
        if card["type"] != "brand" and catalog[card["target"]].get("brand") and \
                catalog[card["target"]]["brand"] != "Khác" and \
                catalog[card["target"]]["brand"].lower() in text.lower():
            reasons.append("non-brand query names the brand")
        if reasons:
            rejected.append({"qid": card["qid"], "text": text, "reasons": reasons})
        rows.append({"qid": card["qid"], "target": card["target"], "split": card["split"], "type": card["type"],
                     "group": card["card"]["group"], "writer": WRITER, "draft": text, "final": text,
                     "edited": False, "leakage": reasons})
    path = OUT / "queries_draft.json"
    path.write_text(json.dumps({"writer": WRITER, "prompt": WRITER_PROMPT, "cards_sha256":
                                hashlib.sha256((OUT / "cards.json").read_bytes()).hexdigest(), "queries": rows},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    dup = [t for t, n in Counter(r["draft"] for r in rows).items() if n > 1]
    print(f"{len(rows)} drafts, {len(rejected)} rejected by the leakage checks, {len(dup)} duplicated texts")
    for item in rejected:
        print(item["qid"], item["reasons"], "|", item["text"])
    for text in dup:
        print("duplicate:", [r["qid"] for r in rows if r["draft"] == text], text)


REVIEW_COLUMNS = ["qid", "split", "group", "type", "target_id", "target_title", "target_color", "target_price",
                  "target_condition", "query_draft", "query_final", "edited", "reviewer", "note"]


def review_export(_):
    """queries_draft.json -> review_queries.csv (UTF-8 with BOM, opens in Excel); the team edits query_final."""
    import csv
    catalog = {row["id"]: row for row in json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))}
    drafts = json.loads((OUT / "queries_draft.json").read_text(encoding="utf-8"))["queries"]
    with (OUT / "review_queries.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(REVIEW_COLUMNS)
        for q in drafts:
            row = catalog[q["target"]]
            writer.writerow([q["qid"], q["split"], q["group"], q["type"], q["target"], row["title"],
                             (row["specs"] or {}).get("color", ""), row["price"], row["condition"], q["draft"],
                             q["final"], "", "", ""])
    print(f"{len(drafts)} rows -> review_queries.csv")


def review_import(_):
    """review_queries.csv -> queries_final.json, with the leakage checks run again on every final text."""
    import csv
    catalog = {row["id"]: row for row in json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))}
    drafts = {q["qid"]: q for q in json.loads((OUT / "queries_draft.json").read_text(encoding="utf-8"))["queries"]}
    with (OUT / "review_queries.csv").open(encoding="utf-8-sig", newline="") as handle:
        sheet = list(csv.DictReader(handle))
    if {r["qid"] for r in sheet} != set(drafts) or len(sheet) != len(drafts):
        sys.exit("review_queries.csv must have exactly one row for each of the 200 query ids")
    rows, problems = [], []
    for r in sheet:
        q = dict(drafts[r["qid"]])
        final = " ".join((r["query_final"] or "").split())
        if not final:
            problems.append((r["qid"], ["query_final is empty"], ""))
            continue
        q["final"], q["edited"] = final, final != q["draft"]
        q["reviewer"], q["note"] = r.get("reviewer", ""), r.get("note", "")
        post = catalog[q["target"]]
        reasons = leaks(final, post)
        if q["type"] == "need" and re.search(r"\d", final):
            reasons.append("need query contains a digit")
        if q["type"] != "brand" and post.get("brand") and post["brand"] != "Khác" and post["brand"].lower() in final.lower():
            reasons.append("non-brand query names the brand")
        if q["type"] == "brand" and post.get("brand") and post["brand"].lower() not in final.lower():
            reasons.append("brand query does not name the brand")
        q["leakage"] = reasons
        if reasons:
            problems.append((r["qid"], reasons, final))
        rows.append(q)
    for qid, reasons, text in problems:
        print(qid, reasons, "|", text)
    if problems:
        sys.exit(f"{len(problems)} rows fail the checks: fix query_final in the CSV and run again (nothing written)")
    src = json.loads((OUT / "queries_draft.json").read_text(encoding="utf-8"))
    path = OUT / "queries_final.json"
    path.write_text(json.dumps({**src, "queries": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    dup = [t for t, n in Counter(r["final"] for r in rows).items() if n > 1]
    print(f"{len(rows)} queries, {sum(r['edited'] for r in rows)} edited, {len(dup)} duplicated texts -> queries_final.json")


PHOTO_LOOK = {
    "dien-thoai": "mặt lưng hoặc cả hai mặt máy, thấy rõ cụm camera và màu máy",
    "laptop": "máy mở nắp góc chéo 3/4, thấy màn hình, bàn phím và logo; hoặc ảnh nắp đóng thấy logo",
    "tai-nghe": "cả sản phẩm (tai nghe, kèm hộp sạc nếu là tai nghe true wireless), nền trơn",
}


def photo_sheet(_):
    """photo_targets.json -> photo_sheet.csv: what to find for each of the 30 photo queries."""
    import csv
    rows = json.loads((OUT / "photo_targets.json").read_text(encoding="utf-8"))
    with (OUT / "photo_sheet.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["pid", "split", "group", "brand", "model", "color_of_the_post", "target_id", "file_name",
                         "what_the_photo_shows", "search_keywords", "photo_source", "source_url_or_who_took_it",
                         "optional_text", "done"])
        for r in rows:
            name = f"{r['pid']}_{re.sub(r'[^a-z0-9]+', '-', (r['model'] or '').lower()).strip('-')}.jpg"
            writer.writerow([r["pid"], r["split"], r["group"], r["brand"], r["model"], r["color"] or "",
                             r["target"], name, PHOTO_LOOK[r["group"]],
                             f"{r['brand']} {r['model']} {r['color'] or ''}".strip(), "", "", "", ""])
    print(f"{len(rows)} rows -> photo_sheet.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    stages = {"export": export, "cards": cards, "draft": draft, "photos": photos, "evaluate": evaluate,
              "review_export": review_export, "review_import": review_import, "photo_sheet": photo_sheet}
    parser.add_argument("stage", choices=stages)
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument("--queries", default="queries_final.json")
    parser.add_argument("--run-test-once", action="store_true")
    args = parser.parse_args()
    stages[args.stage](args)

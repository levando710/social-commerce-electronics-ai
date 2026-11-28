"""C1 and C2 of retrieval_study_v1: encode, tune on train/validation, lock the choices, run test once, analyse.

Order: encode -> (judge requirements) -> tune -> (judge validation) -> lock -> test -> (judge test) -> analyse.
Nothing before ``test`` ranks a test query.  ``vietnamese`` runs after ``test`` and only reports: it applies the locked
systems to the Vietnamese rewrites of the test queries.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import random

import numpy as np

from phone_assistant.common.project_layout import PROJECT_ROOT, source_path
from phone_assistant.data.preparation.generate_search_queries import load
from phone_assistant.data.preparation.prepare_search_catalog import GROUPS, OUTPUT as CATALOG
from phone_assistant.evaluation.analysis.analyze_group_study import bootstrap_mean, holm, paired_comparison
from phone_assistant.evaluation.metrics.judge_retrieval_study import OUTPUT
from phone_assistant.recommendation.recsys_data import ROOT, read_jsonl, sha256
from phone_assistant.retrieval.search.study_channels import (CHANNELS, Lexical, bm25_settings, bm25f_settings,
                                                             document_text, fuse, hard_filter, lexical_ranking,
                                                             soft_rank, top_rows, weight_grid)
from phone_assistant.retrieval.search.study_constraints import counts, known_brands, parse, query_features

PROTOCOL = PROJECT_ROOT / "config/experiments/retrieval_study_v1.json"
FEATURES = ROOT / "artifacts/cache/group_features_v1"
ENCODERS = {
    "minilm": {"name": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
               "revision": "e8f8c211226b894fcb81acc59f3b34ba3efd5f42", "query": "", "passage": ""},
    "e5": {"name": "intfloat/multilingual-e5-base", "revision": "d128750597153bb5987e10b1c3493a34e5a4502a",
           "query": "query: ", "passage": "passage: "},
}
CLIP = {"name": "sentence-transformers/clip-ViT-B-32", "revision": "327ab6726d33c0e22f920c83f2ff9e4bd38ca37f"}
SEEDS = (42, 43, 44, 45, 46)
TRAIN_SHARE = 0.8
RECALL_MARGIN = 0.03
START_WEIGHT_IF_ZERO = 0.25
FEATURE_NAMES = ("number_with_unit", "appearance_word", "known_brand", "word_count", "names_group")
POOL_SIZES = {"validation_c1": 100, "test_c1": 200, "test_c2": 120}
SEED = 20261127
K0_SENSITIVITY = (10, 30, 60, 100)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
    temporary.replace(path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalize(rows):
    return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- encode

def chunk_vectors(texts, encoder, prefix, batch_size):
    """Normalised mean of the normalised chunk vectors of each text; both encoders see the same chunks."""
    from phone_assistant.retrieval.search.dense_search import text_chunks

    chunks, lengths = [], []
    for text in texts:
        values = text_chunks({"text": text})
        lengths.append(len(values))
        chunks.extend(prefix + value for value in values)
    encoded = np.asarray(encoder.encode(chunks, batch_size=batch_size, normalize_embeddings=True,
                                        convert_to_numpy=True, show_progress_bar=True), dtype=np.float32)
    ends = np.cumsum(lengths)
    return normalize(np.stack([encoded[end - length:end].mean(axis=0) for end, length in zip(ends, lengths)]))


def encode(args):
    from phone_assistant.retrieval.search.dense_search import load_encoder

    records = read_jsonl(args.catalog / "catalog.jsonl")
    queries = read_jsonl(args.catalog / "queries/queries.jsonl")
    for name, spec in ENCODERS.items():
        path = args.output / f"vectors_{name}.npz"
        if path.exists():
            continue
        encoder = load_encoder(spec["name"], revision=spec["revision"], allow_download=True)
        items = chunk_vectors([document_text(r) for r in records], encoder, spec["passage"], args.batch_size)
        asked = np.asarray(encoder.encode([spec["query"] + q["query"] for q in queries], batch_size=args.batch_size,
                                          normalize_embeddings=True, convert_to_numpy=True), dtype=np.float32)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, items=items, queries=asked, item_ids=[r["item_id"] for r in records],
                 query_ids=[q["query_id"] for q in queries])
        print(f"encoded {name}", flush=True)
    path = args.output / "vectors_image.npz"
    if not path.exists():
        encoder = load_encoder(CLIP["name"], revision=CLIP["revision"], allow_download=True)
        asked = np.asarray(encoder.encode([q["query"] for q in queries], batch_size=args.batch_size,
                                          normalize_embeddings=True, convert_to_numpy=True), dtype=np.float32)
        with np.load(args.features / "features.npz", allow_pickle=False) as stored:
            row = {item: index for index, item in enumerate(stored["item_ids"].tolist())}
            chosen = [row[r["item_id"]] for r in records]
            images, mask = normalize(stored["image"][chosen]), stored["image_mask"][chosen]
        np.savez(path, items=images, mask=mask, queries=asked, item_ids=[r["item_id"] for r in records],
                 query_ids=[q["query_id"] for q in queries])
        print("encoded image", flush=True)


# ---------------------------------------------------------------- shared

class Study:
    def __init__(self, catalog, output):
        self.records = read_jsonl(catalog / "catalog.jsonl")
        self.row = {record["item_id"]: index for index, record in enumerate(self.records)}
        self.queries = read_jsonl(catalog / "queries/queries.jsonl")
        self.brands = known_brands(self.records)
        self.lexical = Lexical(self.records)
        self.output = output
        self.vectors = {}
        for name in (*ENCODERS, "image"):
            with np.load(output / f"vectors_{name}.npz", allow_pickle=False) as stored:
                if stored["item_ids"].tolist() != [r["item_id"] for r in self.records]:
                    raise ValueError(f"{name} vectors belong to another catalog")
                position = {query: index for index, query in enumerate(stored["query_ids"].tolist())}
                self.vectors[name] = (stored["items"], stored["queries"][[position[q["query_id"]] for q in self.queries]],
                                      stored["mask"].astype(bool) if name == "image" else None)
        self.number = {query["query_id"]: index for index, query in enumerate(self.queries)}
        self.cache = {}

    def part(self, name):
        return [query for query in self.queries if query["part"] == name]

    def target(self, query):
        return self.row[query["item_id"]]

    def ranking(self, query, setting):
        """Top rows of one channel for one query; ``setting`` is a lexical setting, an encoder name or "image"."""
        key = (query["query_id"], json.dumps(setting, sort_keys=True))
        if key not in self.cache:
            if isinstance(setting, dict):
                self.cache[key] = lexical_ranking(self.lexical, query["query"], setting)
            else:
                items, asked, mask = self.vectors[setting]
                self.cache[key] = top_rows(items @ asked[self.number[query["query_id"]]], allowed=mask)
        return self.cache[key]

    def channels(self, query, base):
        return {name: self.ranking(query, base[name]) for name in CHANNELS}

    def states(self, query, rows, requirements=None):
        requirements = parse(query["query"], self.brands) if requirements is None else requirements
        return {row: counts(self.records[row]["attributes"], requirements) for row in rows}


def rank_of(rows, target):
    return rows.index(target) + 1 if target in rows else 0


def ndcg(rank):
    return 1 / np.log2(rank + 1) if 0 < rank <= 10 else 0.0


def metrics(ranks):
    ranks = np.asarray(ranks)
    return {"ndcg@10": float(np.mean([ndcg(r) for r in ranks])), "recall@10": float(np.mean((ranks > 0) & (ranks <= 10))),
            "mrr": float(np.mean([1 / r if r else 0.0 for r in ranks]))}


def best(candidates):
    """First candidate with the highest (NDCG@10, Recall@10)."""
    return max(candidates, key=lambda entry: (entry["metrics"]["ndcg@10"], entry["metrics"]["recall@10"]))


# ---------------------------------------------------------------- systems

def fixed_rows(study, query, system):
    """Full ranked list of one fixed system: a single channel or a weighted hybrid."""
    if system["type"] == "channel":
        return study.ranking(query, system["setting"])
    return fuse(study.channels(query, system["channels"]), system["weights"])[0]


def evaluate_fixed(study, queries, system):
    return metrics([rank_of(fixed_rows(study, q, system), study.target(q)) for q in queries])


def constraint_rows(study, query, base, mode, parameters=None, requirements=None):
    """Top rows of the unguarded base, a hard filter or the soft scoring of C1."""
    rows, scores = fuse(study.channels(query, base["channels"]), base["weights"])
    if mode == "base":
        return rows
    states = study.states(query, rows, requirements)
    if mode == "soft":
        return soft_rank(rows, scores, states, base["weights"], **parameters)
    return hard_filter(rows, states, drop_unknown=mode == "hard_unknown")


def c1_grid(protocol):
    grid = protocol["C1_soft_constraint_scoring"]["grid"]
    return [{"a": a, "b": b, "c": c} for a in grid["a"] for b in grid["b"] for c in grid["c"] if b < c]


def c1_systems(study, protocol, base, bm25):
    systems = {"bm25": lambda q: study.ranking(q, bm25),
               "base": lambda q: constraint_rows(study, q, base, "base"),
               "hard_violated": lambda q: constraint_rows(study, q, base, "hard_violated"),
               "hard_unknown": lambda q: constraint_rows(study, q, base, "hard_unknown")}
    for number, parameters in enumerate(c1_grid(protocol)):
        systems[f"soft{number}"] = lambda q, p=parameters: constraint_rows(study, q, base, "soft", p)
    return systems


def selector_weights(study, base, queries, train, model, parameter, gamma, seed, dropped=None):
    """C2 weights of ``queries``: start weight * (predicted probability / mean train probability) ** gamma."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.tree import DecisionTreeClassifier

    keep = [i for i, name in enumerate(FEATURE_NAMES) if name != dropped]

    def features(rows):
        return np.asarray([[query_features(q["query"], study.brands)[i] for i in keep] for q in rows])

    sample = random.Random(seed).sample(train, int(round(TRAIN_SHARE * len(train))))
    inputs, asked = features(sample), features(queries)
    mean, spread = inputs.mean(axis=0), np.maximum(inputs.std(axis=0), 1e-9)
    inputs, asked = (inputs - mean) / spread, (asked - mean) / spread
    start = [weight if weight > 0 else START_WEIGHT_IF_ZERO for weight in base["weights"]]
    weights = np.zeros((len(queries), len(CHANNELS)))
    for column, channel in enumerate(CHANNELS):
        found = np.asarray([0 < rank_of(study.ranking(q, base["channels"][channel]), study.target(q)) <= 10
                            for q in sample])
        if found.all() or not found.any():
            ratio = np.ones(len(queries))
        else:
            estimator = (LogisticRegression(C=parameter, max_iter=1000) if model == "logistic_regression"
                         else DecisionTreeClassifier(max_depth=parameter, random_state=seed))
            estimator.fit(inputs, found)
            probability = estimator.predict_proba(asked)[:, 1]
            ratio = probability / max(estimator.predict_proba(inputs)[:, 1].mean(), 1e-9)
        weights[:, column] = start[column] * ratio ** gamma
    return weights


def selector_ranks(study, base, queries, train, choice, dropped=None):
    """(seeds, queries) target ranks of the adaptive fusion."""
    ranks = np.zeros((len(SEEDS), len(queries)), dtype=np.int64)
    for s, seed in enumerate(SEEDS):
        weights = selector_weights(study, base, queries, train, choice["model"], choice["parameter"], choice["gamma"],
                                   seed, dropped)
        for q, query in enumerate(queries):
            rows = fuse(study.channels(query, base["channels"]), weights[q])[0]
            ranks[s, q] = rank_of(rows, study.target(query))
    return ranks


def mean_over_seeds(ranks):
    """One value per query: NDCG@10 and Recall@10 averaged over seeds."""
    values = np.asarray([[ndcg(r) for r in row] for row in ranks]).mean(axis=0)
    recall = ((ranks > 0) & (ranks <= 10)).mean(axis=0)
    return values, recall


def intended(requirements):
    """The generator's requirements as the query states them: the price attribute becomes the stated limit."""
    found = dict(requirements)
    if "price" in found:
        found["price"] = math.ceil(found["price"] * 1.15 / 10) * 10  # as written on the fact card
    return found


def pooled_queries(queries, needed, size, seed):
    """``size`` queries with at least one explicit requirement, spread evenly over the groups."""
    chosen = []
    for position, group in enumerate(GROUPS):
        rows = [q for q in queries if q["group"] == group and needed.get(q["query_id"])]
        share = size // len(GROUPS) + (position < size % len(GROUPS))
        chosen += random.Random(f"{seed}:{group}").sample(rows, min(share, len(rows)))
    return chosen


def stratified(queries, size, seed):
    """``size`` queries spread evenly over group and type."""
    cells = {}
    for query in queries:
        cells.setdefault((query["group"], query["type"]), []).append(query)
    keys = sorted(cells)
    chosen = []
    for position, key in enumerate(keys):
        share = size // len(keys) + (position < size % len(keys))
        chosen += random.Random(f"{seed}:{key}").sample(cells[key], min(share, len(cells[key])))
    return chosen


def pool(study, queries, systems):
    pairs = {(q["query_id"], study.records[row]["item_id"]) for q in queries
             for system in systems for row in system(q)[:10]}
    return {"queries": [q["query_id"] for q in queries], "pairs": sorted(map(list, pairs))}


# ---------------------------------------------------------------- tune, lock, test

def tune(args, protocol):
    study = Study(args.catalog, args.output)
    train, validation = study.part("train"), study.part("validation")
    needed = {row["key"]: row["requirements"] for row in load(args.output / "judge/requirements.jsonl")}
    if any(q["query_id"] not in needed for q in validation):
        raise ValueError("Judge step 1 (requirements) is missing for validation queries")

    def single(setting):
        system = {"type": "channel", "setting": setting}
        return {**system, "metrics": evaluate_fixed(study, validation, system)}

    lexical = {kind: best([single(s) for s in settings]) for kind, settings in
               (("bm25", bm25_settings()), ("bm25f", bm25f_settings()))}
    channels = {**lexical, "minilm": single("minilm"), "e5": single("e5"), "image": single("image")}
    print("channels tuned", flush=True)
    hybrids = []
    for kind in ("bm25", "bm25f"):
        for encoder in ENCODERS:
            names = {"lexical": lexical[kind]["setting"], "text": encoder, "image": "image"}
            for weights in weight_grid():
                system = {"type": "hybrid", "channels": names, "weights": list(weights)}
                hybrids.append({**system, "metrics": evaluate_fixed(study, validation, system)})
        print(f"hybrids with {kind} tuned", flush=True)
    base = best(hybrids)
    fixed = {"equal_rrf": [1, 1, 1], "fixed_1_1_half": [1, 1, 0.5]}
    baselines = {**channels, "best_hybrid": base}
    for name, weights in fixed.items():
        system = {"type": "hybrid", "channels": base["channels"], "weights": weights}
        baselines[name] = {**system, "metrics": evaluate_fixed(study, validation, system)}
    strongest = max(baselines, key=lambda name: (baselines[name]["metrics"]["ndcg@10"],
                                                 baselines[name]["metrics"]["recall@10"]))

    candidates = []
    grid = protocol["C2_query_adaptive_fusion"]
    models = (("logistic_regression", grid["models"]["logistic_regression_C"]),
              ("decision_tree", grid["models"]["decision_tree_max_depth"]))
    for model, parameters in models:
        for parameter in parameters:
            for gamma in grid["gamma"]:
                choice = {"model": model, "parameter": parameter, "gamma": gamma}
                values, recall = mean_over_seeds(selector_ranks(study, base, validation, train, choice))
                candidates.append({**choice, "metrics": {"ndcg@10": float(values.mean()),
                                                         "recall@10": float(recall.mean())}})
    selector = best(candidates)
    use_selector = selector["metrics"]["ndcg@10"] > base["metrics"]["ndcg@10"]
    print("selector tuned", flush=True)

    sensitivity = {k0: metrics([rank_of(fuse(study.channels(q, base["channels"]), base["weights"], k0)[0],
                                        study.target(q)) for q in validation]) for k0 in K0_SENSITIVITY}
    bm25 = channels["bm25"]["setting"]
    systems = c1_systems(study, protocol, base, bm25)
    automatic = {name: metrics([rank_of(system(q), study.target(q)) for q in validation])
                 for name, system in systems.items()}
    pooled = pooled_queries(validation, needed, POOL_SIZES["validation_c1"], SEED)
    write(args.output / "validation_pool.json", {"c1": pool(study, pooled, systems.values())})
    write(args.output / "tuning.json", {
        "baselines": baselines, "base": base, "strongest_baseline": strongest, "selector": selector,
        "use_selector": use_selector, "selector_candidates": candidates, "c1_grid": c1_grid(protocol),
        "k0_sensitivity_validation": sensitivity,
        "c1_validation": automatic,
        "c1_tops": {q["query_id"]: {name: [study.records[row]["item_id"] for row in system(q)[:10]]
                                    for name, system in systems.items()} for q in pooled}})


def item_state(states):
    if "violated" in states:
        return "violated"
    return "unknown" if "unknown" in states else "satisfied"


def slot_share(items, query_id, found):
    """Primary metric of C1: slots out of ten holding a listing judged to satisfy every explicit requirement."""
    return sum(item_state(found[(query_id, item)]["states"]) == "satisfied" for item in items[:10]) / 10


def judged_labels(output):
    return {tuple(row["key"]): row for row in load(output / "judge/labels.jsonl")}


def lock(args, protocol):
    tuning = read(args.output / "tuning.json")
    found = judged_labels(args.output)
    tops = tuning["c1_tops"]
    judged = {name: float(np.mean([slot_share(tops[query][name], query, found) for query in tops]))
              for name in tuning["c1_validation"]}
    automatic = tuning["c1_validation"]
    floor = automatic["base"]["recall@10"] - RECALL_MARGIN
    eligible = [f"soft{n}" for n in range(len(tuning["c1_grid"])) if automatic[f"soft{n}"]["recall@10"] >= floor]
    chosen = max(eligible, key=lambda name: (judged[name], automatic[name]["ndcg@10"]), default="base")
    passing = [name for name in ("bm25", "base", "hard_violated", "hard_unknown") if automatic[name]["recall@10"] >= floor]
    write(args.output / "locked.json", {
        "protocol_sha256": sha256(PROTOCOL), "source_sha256": sha256(source_path("evaluate_retrieval_study.py")),
        "c1": {"chosen": chosen, "parameters": tuning["c1_grid"][int(chosen[4:])] if chosen != "base" else None,
               "validation_judged": judged, "strongest_comparator": max(passing, key=judged.get)},
        "base": tuning["base"], "bm25": tuning["baselines"]["bm25"], "baselines": tuning["baselines"],
        "strongest_baseline": tuning["strongest_baseline"],
        "c2": tuning["selector"] if tuning["use_selector"] else None})
    print(json.dumps({"c1": chosen, "c2": tuning["selector"] if tuning["use_selector"] else "fallback",
                      "strongest_baseline": tuning["strongest_baseline"]}, indent=2))


def locked_systems(study, locked):
    """{name: query -> ranked rows} of every fixed system of the test run."""
    base, bm25 = locked["base"], locked["bm25"]["setting"]
    parameters = locked["c1"]["parameters"]
    systems = {"c1": lambda q: constraint_rows(study, q, base, "soft" if parameters else "base", parameters),
               "bm25": lambda q: study.ranking(q, bm25),
               "base": lambda q: constraint_rows(study, q, base, "base"),
               "hard_violated": lambda q: constraint_rows(study, q, base, "hard_violated"),
               "hard_unknown": lambda q: constraint_rows(study, q, base, "hard_unknown")}
    if parameters:
        a, b, c = parameters["a"], parameters["b"], parameters["c"]
        for name, changed in {"no_a": (0, b, c), "no_b": (a, 0, c), "no_c": (a, b, 0), "only_a": (a, 0, 0),
                              "only_b": (0, b, 0), "only_c": (0, 0, c)}.items():
            values = dict(zip("abc", changed))
            systems[f"ablation_{name}"] = lambda q, v=values: constraint_rows(study, q, base, "soft", v)
        systems["ablation_intended"] = lambda q: constraint_rows(study, q, base, "soft", parameters,
                                                                 intended(q["requirements"]))
    for name, system in locked["baselines"].items():
        systems[f"fixed_{name}"] = lambda q, s=system: fixed_rows(study, q, s)
    return systems


def test(args, protocol):
    folder = args.output / "test"
    if (folder / "results.json").exists():
        raise FileExistsError("Test was already run; keep it and use a new output for a changed method")
    locked = read(args.output / "locked.json")
    if locked["protocol_sha256"] != sha256(PROTOCOL) or locked["source_sha256"] != sha256(
            source_path("evaluate_retrieval_study.py")):
        raise ValueError("Protocol or code changed after the choices were locked")
    study = Study(args.catalog, args.output)
    train, queries = study.part("train"), study.part("test")
    needed = {row["key"]: row["requirements"] for row in load(args.output / "judge/requirements.jsonl")}
    base = locked["base"]
    systems = locked_systems(study, locked)
    ranks, tops = {}, {name: {} for name in systems}
    for name, system in systems.items():
        for query in queries:
            rows = system(query)
            ranks.setdefault(name, []).append(rank_of(rows, study.target(query)))
            tops[name][query["query_id"]] = [study.records[row]["item_id"] for row in rows[:10]]
    c2_tops = {}
    if locked["c2"]:
        variants = {"c2": None, **{f"c2_without_{name}": name for name in FEATURE_NAMES}}
        for name, dropped in variants.items():
            ranks[name] = selector_ranks(study, base, queries, train, locked["c2"], dropped).tolist()
        weights = selector_weights(study, base, queries, train, locked["c2"]["model"], locked["c2"]["parameter"],
                                   locked["c2"]["gamma"], SEEDS[0])
        c2_tops = {q["query_id"]: [study.records[row]["item_id"]
                                   for row in fuse(study.channels(q, base["channels"]), weights[i])[0][:10]]
                   for i, q in enumerate(queries)}
        # A selector without query features gives every query its start weights.
        start = [weight if weight > 0 else START_WEIGHT_IF_ZERO for weight in base["weights"]]
        ranks["c2_constant_selector"] = [rank_of(fuse(study.channels(q, base["channels"]), start)[0], study.target(q))
                                         for q in queries]
    else:
        ranks["c2"] = ranks["fixed_best_hybrid"]
        c2_tops = tops["fixed_best_hybrid"]
    tops["c2"] = c2_tops
    c1_queries = pooled_queries(queries, needed, POOL_SIZES["test_c1"], SEED + 1)
    c2_queries = stratified(queries, POOL_SIZES["test_c2"], SEED + 2)
    strongest = f"fixed_{locked['strongest_baseline']}"

    def listed(names, rows):
        pairs = {(q["query_id"], item) for q in rows for name in names for item in tops[name][q["query_id"]]}
        return {"queries": [q["query_id"] for q in rows], "pairs": sorted(map(list, pairs))}

    folder.mkdir(parents=True, exist_ok=True)
    write(folder / "pools.json", {"c1": listed(("c1", "bm25", "base", "hard_violated", "hard_unknown"), c1_queries),
                                  "c2": listed(("c2", strongest), c2_queries)})
    write(folder / "tops.json", tops)
    write(folder / "results.json", {"query_ids": [q["query_id"] for q in queries], "ranks": ranks})
    print("test ranked once; judge the pools, then analyse")


# ---------------------------------------------------------------- analyse

def graded_ndcg(items, ideal, query_id, found):
    gains = {0: 0, 1: 1, 2: 3}

    def discounted(values):
        return sum(gain / np.log2(rank + 2) for rank, gain in enumerate(values[:10]))

    top = discounted(sorted((gains[found[(query_id, item)]["relevance"]] for item in ideal), reverse=True))
    return discounted([gains[found[(query_id, item)]["relevance"]] for item in items]) / top if top else 0.0


def analyse(args, protocol):
    folder = args.output / "test"
    locked, results = read(args.output / "locked.json"), read(folder / "results.json")
    tops, pools = read(folder / "tops.json"), read(folder / "pools.json")
    found = judged_labels(args.output)
    queries = {q["query_id"]: q for q in read_jsonl(args.catalog / "queries/queries.jsonl")}
    ids = results["query_ids"]
    per_query = {}
    for name, ranks in results["ranks"].items():
        values, recall = mean_over_seeds(np.atleast_2d(ranks))
        per_query[name] = {"ndcg@10": values, "recall@10": recall}
        if np.ndim(ranks) == 2:
            per_query[name]["seed_sd_ndcg@10"] = float(np.std([np.mean([ndcg(r) for r in row]) for row in ranks], ddof=1))

    def sliced(members):
        names = {"all": members, **{g: [i for i in members if queries[i]["group"] == g] for g in GROUPS}}
        for kind in ("specification", "appearance", "brand", "need"):
            names[kind] = [i for i in members if queries[i]["type"] == kind]
        return names

    position = {query_id: index for index, query_id in enumerate(ids)}
    automatic = {name: {part: {metric: float(values[metric][[position[i] for i in members]].mean())
                               for metric in ("ndcg@10", "recall@10")}
                        for part, members in sliced(ids).items() if members}
                 for name, values in per_query.items()}

    judged_ids = pools["c1"]["queries"]
    c1_names = ("c1", "bm25", "base", "hard_violated", "hard_unknown")
    shares = {name: np.asarray([slot_share(tops[name][i], i, found) for i in judged_ids]) for name in c1_names}
    slots = {}
    for name in c1_names:
        states = [item_state(found[(i, item)]["states"]) for i in judged_ids for item in tops[name][i]]
        total = 10 * len(judged_ids)
        slots[name] = {**{s: states.count(s) / total for s in ("satisfied", "violated", "unknown")},
                       "empty": (total - len(states)) / total}

    per_requirement = {}
    for name in c1_names:
        states = [state for i in judged_ids for item in tops[name][i] for state in found[(i, item)]["states"]]
        per_requirement[name] = {s: states.count(s) / len(states) if states else 0.0
                                 for s in ("satisfied", "violated", "unknown")}
    strongest = f"fixed_{locked['strongest_baseline']}"
    comparisons = {
        "C1_vs_bm25": paired_comparison(shares["c1"], shares["bm25"]),
        "C1_vs_unguarded": paired_comparison(shares["c1"], shares["base"]),
        "C2_vs_strongest": paired_comparison(per_query["c2"]["ndcg@10"], per_query[strongest]["ndcg@10"]),
    }
    adjusted = holm([entry["p_permutation"] for entry in comparisons.values()])
    for entry, value in zip(comparisons.values(), adjusted):
        entry["p_holm"] = value
        entry["superior"] = bool(value < 0.05 and entry["ci95"][0] > 0)
    gap = per_query["c1"]["recall@10"] - per_query["base"]["recall@10"]
    interval = np.percentile(bootstrap_mean(gap), [2.5, 97.5]).tolist()
    gate = {"difference": float(gap.mean()), "ci95": interval, "margin": RECALL_MARGIN,
            "result": "passed" if interval[0] > -RECALL_MARGIN else
            "failed" if interval[1] < -RECALL_MARGIN else "inconclusive"}

    comparator = locked["c1"]["strongest_comparator"]
    secondary = {"C1_vs_strongest_comparator": {"comparator": comparator,
                                                **paired_comparison(shares["c1"], shares[comparator])}}
    graded_ids = pools["c2"]["queries"]
    ideal = {i: [item for query_id, item in pools["c2"]["pairs"] if query_id == i] for i in graded_ids}
    graded = {name: np.asarray([graded_ndcg(tops[name][i], ideal[i], i, found) for i in graded_ids])
              for name in ("c2", strongest)}
    secondary["C2_graded_ndcg@10"] = paired_comparison(graded["c2"], graded[strongest])
    members = {part: [judged_ids.index(i) for i in rows] for part, rows in sliced(judged_ids).items() if rows}
    write(args.output / "analysis.json", {
        "claim_scope": protocol["claim_scope"], "judges": "one language model; no human labels",
        "primary_comparisons": comparisons, "c1_recall_gate": gate,
        "c1_success": bool(comparisons["C1_vs_bm25"]["superior"] and comparisons["C1_vs_unguarded"]["superior"]
                           and gate["result"] == "passed" and locked["c1"]["chosen"] != "base"),
        "c2_success": bool(comparisons["C2_vs_strongest"]["superior"] and locked["c2"] is not None),
        "judged_slot_share": {name: {part: float(values[rows].mean()) for part, rows in members.items()}
                              for name, values in shares.items()},
        "judged_slot_states": slots, "judged_per_requirement": per_requirement, "automatic": automatic,
        "seed_sd": {name: values["seed_sd_ndcg@10"] for name, values in per_query.items() if "seed_sd_ndcg@10" in values},
        "secondary": secondary})
    print(json.dumps({name: {k: entry[k] for k in ("difference", "ci95", "p_holm", "superior")}
                      for name, entry in comparisons.items()} | {"c1_recall_gate": gate}, indent=2))


def encode_texts(texts):
    """{encoder: normalised vectors} of query texts, with the same models and prefixes as the English queries."""
    from phone_assistant.retrieval.search.dense_search import load_encoder

    found = {}
    for name, spec in (*ENCODERS.items(), ("image", {**CLIP, "query": ""})):
        encoder = load_encoder(spec["name"], revision=spec["revision"], allow_download=True)
        found[name] = np.asarray(encoder.encode([spec["query"] + text for text in texts], batch_size=32,
                                                normalize_embeddings=True, convert_to_numpy=True), dtype=np.float32)
    return found


def vietnamese(args, protocol, encode=encode_texts):
    path = args.output / "test/vietnamese.json"
    if path.exists():
        raise FileExistsError("The Vietnamese report exists; keep it")
    locked, english = read(args.output / "locked.json"), read(args.output / "test/results.json")
    study = Study(args.catalog, args.output)
    rewrites = {row["query_id"]: row["query"] for row in read_jsonl(args.catalog / "queries/queries_vi.jsonl")}
    queries = study.part("test")
    missing = [q["query_id"] for q in queries if q["query_id"] not in rewrites]
    if missing:
        raise ValueError(f"{len(missing)} test queries have no Vietnamese rewrite")
    vectors = encode([rewrites[q["query_id"]] for q in queries])
    for row, query in enumerate(queries):
        query["query"] = rewrites[query["query_id"]]
        for name, values in vectors.items():
            study.vectors[name][1][study.number[query["query_id"]]] = values[row]
    study.cache.clear()
    systems = {name: system for name, system in locked_systems(study, locked).items() if not name.startswith("ablation_")}
    ranks = {name: [rank_of(system(q), study.target(q)) for q in queries] for name, system in systems.items()}
    if locked["c2"]:
        ranks["c2"] = selector_ranks(study, locked["base"], queries, study.part("train"), locked["c2"]).tolist()
    else:
        ranks["c2"] = ranks["fixed_best_hybrid"]
    report = {}
    for name, values in ranks.items():
        ndcg_vi, recall_vi = mean_over_seeds(np.atleast_2d(values))
        ndcg_en, recall_en = mean_over_seeds(np.atleast_2d(english["ranks"][name]))
        report[name] = {"vietnamese": {"ndcg@10": float(ndcg_vi.mean()), "recall@10": float(recall_vi.mean())},
                        "english": {"ndcg@10": float(ndcg_en.mean()), "recall@10": float(recall_en.mean())}}
    write(path, {"note": "secondary report; the parser, guard and C2 features are written for English",
                 "queries": len(queries), "systems": report})
    print(json.dumps(report, indent=2))


STAGES = {"tune": tune, "lock": lock, "test": test, "analyse": analyse, "vietnamese": vietnamese}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("encode", *STAGES), required=True)
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    parser.add_argument("--features", type=Path, default=FEATURES)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    if args.stage == "encode":
        encode(args)
    else:
        STAGES[args.stage](args, read(PROTOCOL))


if __name__ == "__main__":
    main()

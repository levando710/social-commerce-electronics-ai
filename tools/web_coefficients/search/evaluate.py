import argparse
import itertools
import math
import random
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from time import perf_counter

import numpy as np

from common import (
    DATA, EXPECTED_QUERIES, LANGUAGES, OUTPUT, PROTOCOL_PATH, SEED, TOP_K, WEB,
    digest, read_json, read_rows, write_json,
)
from fast_rank import PHOTO, TEXT_CHANNELS, Catalog, top_indices
from search.retrieval import BM25_LENGTH_NORMALIZATION, BM25_SATURATION
from settings import RankingConfig
from understand import INPUTS


S1, S2, S3, S4 = "S1_bm25", "S2_fusion", "S3_c1", "S4_photo"
S2_WEIGHT_GRID = (0, 0.25, 0.5, 1, 2)
EQUIVALENCE_PER_LANGUAGE = 30
BOOTSTRAP_RESAMPLES = 10_000
SIGN_FLIPS = 100_000
RESAMPLE_BATCH = 512
INTERVAL = (0.025, 0.975)
SIGNIFICANCE = 0.05
EQUIVALENCE_MIN_QUERIES = 50
METRICS = ("ndcg@10", "recall@10", "mrr", "requirements_satisfied@10")
PRIMARY = METRICS[0]
SECONDARY = METRICS[1]


def configuration(config, **changes):
    # The protocol uses C1 off, which is intentionally outside the validation for persistent web defaults.
    return config.model_copy(update=changes)


def current_settings(protocol):
    current = RankingConfig.load()
    bm25 = (BM25_SATURATION, BM25_LENGTH_NORMALIZATION)
    locked = protocol["current_web_setting"]
    if locked["bm25"] != dict(zip(("k1", "b"), bm25)) or locked["c1"] != parameters(current)["c1"]:
        raise ValueError("Current BM25 or C1 differs from the locked protocol")
    fusion = {"weights": current.weights, "k0": current.k0, "channel_depth": current.channel_depth}
    if locked["fusion"] != fusion:
        raise ValueError("Current web fusion differs from the locked protocol")
    return current, bm25


def parameters(config):
    return {"weights": config.weights, "k0": config.k0, "channel_depth": config.channel_depth,
            "c1": {key: getattr(config, key) for key in ("a", "b", "c")}}


def input_digests():
    paths = [PROTOCOL_PATH, OUTPUT / "understanding.jsonl", OUTPUT / "encoding.json", DATA / "query_vectors.npz",
             DATA / "english_vectors.npz", DATA / "vietnamese_vectors.npz"]
    paths.extend(DATA / pair[0] for pair in INPUTS.values())
    paths.append(DATA / "photo_urls.json")
    paths.extend(Path(__file__).with_name(name) for name in ("evaluate.py", "fast_rank.py"))
    paths.extend(WEB / name for name in ("main.py", "store.py", "settings.py", "config/ranking.json",
                 "config/encoders.json", "search/ranking.py", "search/retrieval.py", "search/constraints.py",
                 "search/embeddings.py", "search/spec_text.py", "search/encoders.py", "search/llm_understanding.py"))
    return {path.name: digest(path) for path in paths}


class Study:
    def __init__(self):
        self.protocol = read_json(PROTOCOL_PATH)
        self.stages = self.protocol["search"]["stages"]
        self.current, self.baseline_bm25 = current_settings(self.protocol)
        self.depth = max(self.stages[S2]["channel_depth"])
        if self.current.channel_depth > self.depth:
            raise ValueError("Equivalence depth does not cover the current setting")
        self.catalogs = {}
        for language, basename in zip(LANGUAGES, ("vietnamese", "english")):
            posts = list(read_rows(DATA / INPUTS[language][0]))
            with np.load(DATA / f"{basename}_vectors.npz", allow_pickle=False) as vectors:
                self.catalogs[language] = Catalog(posts, vectors)
        self.understood = list(read_rows(OUTPUT / "understanding.jsonl"))
        with np.load(DATA / "query_vectors.npz", allow_pickle=False) as vectors:
            if vectors["ids"].tolist() != [row["id"] for row in self.understood]:
                raise ValueError("Query and vector IDs differ")
            self.text = vectors["text"]
            self.image = vectors["image"]
            self.photo = vectors["photo"]
            self.photo_valid = vectors["photo_valid"]
        self.inputs = input_digests()

    def select(self, language, part, *, photo_only=False):
        indices = [index for index, row in enumerate(self.understood)
                   if row["language"] == language and row["part"] == part]
        if len(indices) != EXPECTED_QUERIES[part]:
            raise ValueError(f"Incomplete query split: {language} {part}")
        return [index for index in indices if self.photo_valid[index]] if photo_only else indices

    def query(self, index):
        row = self.understood[index]
        vectors = {"text": self.text[index], "image": self.image[index],
                   PHOTO: self.photo[index] if self.photo_valid[index] else None}
        return self.catalogs[row["language"]].query(row, vectors, self.depth)

    def equivalence(self):
        started = perf_counter()
        rng = random.Random(SEED)
        chosen = []
        for language in LANGUAGES:
            by_group = defaultdict(list)
            for index in self.select(language, "validation"):
                by_group[self.understood[index]["group"]].append(index)
            for group in sorted(by_group):
                chosen.extend(rng.sample(by_group[group], EQUIVALENCE_PER_LANGUAGE // len(by_group)))
        if len(chosen) < EQUIVALENCE_MIN_QUERIES:
            raise ValueError("Fidelity requires at least 50 separate queries")
        off = configuration(self.current, a=0, b=0, c=0)
        settings = {
            "current": (*self.baseline_bm25, self.current, TEXT_CHANNELS),
            "bm25_only": (0.6, 0.3, off, ("bm25",)),
            "image_only": (1.5, 0.9, configuration(off, weights={"bm25": 0, "text": 0, "image": 2},
                                                   k0=10, channel_depth=200), TEXT_CHANNELS),
            "soft_constraints": (2, 0.75, configuration(self.current, a=0.8, b=0.025, c=3.2, k0=30,
                                                        channel_depth=50), TEXT_CHANNELS),
            "with_photo": (0.9, 0.5, with_photo(self.current, 4), (*TEXT_CHANNELS, PHOTO)),
        }
        comparisons = []
        for index in chosen:
            query = self.query(index)
            for name, (k1, b, config, channels) in settings.items():
                if PHOTO in channels and not self.photo_valid[index]:
                    continue
                expected, expected_bm25 = query.reference(k1, b, config, channels)
                actual_bm25 = query.ids[query.bm25_positions(k1, b)].tolist()
                scores = query.rescore(query.fused(k1, b, config, channels), config)
                actual = query.ids[top_indices(scores, TOP_K)].tolist()
                result = {"id": query.row["id"], "setting": name, "match": actual == expected,
                          "bm25_match": actual_bm25 == expected_bm25, "top_10": actual, "web_top_10": expected}
                if not result["bm25_match"]:
                    result.update(bm25=actual_bm25, web_bm25=expected_bm25)
                comparisons.append(result)
        passed = all(row["match"] and row["bm25_match"] for row in comparisons)
        manifest = {"passed": passed, "n_queries": len(chosen), "n_comparisons": len(comparisons),
                    "inputs_sha256": self.inputs, "seconds": perf_counter() - started,
                    "settings": {key: {**parameters(config), "bm25": {"k1": k1, "b": b}, "channels": channels}
                                 for key, (k1, b, config, channels) in settings.items()}, "comparisons": comparisons}
        write_json(OUTPUT / "equivalence.json", manifest)
        print(f"Equivalence: {manifest['n_comparisons']} comparisons; passed={passed}", flush=True)
        if not passed:
            raise ValueError("The vectorized implementation differs from web ranking")

    def verify_gate(self):
        equivalence = read_json(OUTPUT / "equivalence.json")
        if (not equivalence["passed"] or equivalence["n_queries"] < EQUIVALENCE_MIN_QUERIES
                or equivalence["inputs_sha256"] != self.inputs):
            raise ValueError("Fresh passing web equivalence is required")

    def tune(self):
        self.verify_gate()
        started = perf_counter()
        validation = [self.query(index) for index in self.select("vi", "validation")]
        photo_validation = [query for query in validation if query.vectors[PHOTO] is not None]
        if not photo_validation:
            raise ValueError("No encoded Vietnamese validation photos")
        off = configuration(self.current, a=0, b=0, c=0)
        state = {"inputs_sha256": self.inputs, "selection": {
            "tie_break": "largest NDCG@10, then Recall@10, then smallest squared Euclidean distance "
                         "to the corresponding current values, then lexicographic parameter order",
            "weight_scale": "one representative per proportional class, closest to current web weights "
                            "in the original grid; the representative is used downstream",
            "s1": "web rank_posts with BM25 as the only channel, C1 off, category hard filter and current depth",
            "mrr": "all category-eligible posts; 0 for an excluded target",
            "requirements": "query mean of satisfied checks divided by returned post/check pairs in top 10; "
                            "includes category; 0 for no results, null for no parsed constraints",
        }, "stages": {}}

        def score_stage(name, candidates, queries, channels, make_config, bm25_pair, distance, fusion=None):
            start = perf_counter()
            points = []
            for values in candidates:
                config = make_config(values)
                k1, b = bm25_pair(values)
                measurements = []
                for index, query in enumerate(queries):
                    fused = query.fused(k1, b, config, channels) if fusion is None else fusion[index]
                    measurements.append(query_metrics(query, query.rescore(fused, config)))
                points.append({"values": values, "metrics": aggregate(measurements), "distance": distance(values)})
            best = min(points, key=lambda row: (-row["metrics"][PRIMARY], -row["metrics"][SECONDARY],
                                               row["distance"], tuple(row["values"].values())))
            state["stages"][name] = {"n": len(queries), "winner": best, "points": points,
                                     "seconds": perf_counter() - start}
            write_json(OUTPUT / "tuning.json", state)
            print(f"{name}: {len(points)} settings; winner {best}", flush=True)
            return best["values"]

        grid = self.stages[S1]
        bm25_config = configuration(off, weights={"bm25": self.current.weights["bm25"]})
        bm25 = score_stage(S1, ({"k1": k1, "b": b} for k1, b in itertools.product(grid["k1"], grid["b"])),
                           validation, ("bm25",), lambda _: bm25_config, lambda point: (point["k1"], point["b"]),
                           lambda point: squared_distance(point.values(), self.baseline_bm25))
        k1, b = bm25["k1"], bm25["b"]

        def fusion_config(point):
            return configuration(off, weights={name: point[name] for name in TEXT_CHANNELS},
                                 k0=point["k0"], channel_depth=point["channel_depth"])

        grid = self.stages[S2]
        if grid["weights"] != "bm25, text and image each in {0, 0.25, 0.5, 1, 2}; the all-zero vector is excluded and proportional vectors are counted once":
            raise ValueError("The S2 weight grid differs from the locked specification")
        current_weights = tuple(self.current.weights[name] for name in TEXT_CHANNELS)
        fusion = score_stage(S2, ({**dict(zip(TEXT_CHANNELS, weights)), "k0": k0, "channel_depth": depth}
                                 for weights, k0, depth in itertools.product(
                                     weight_classes(current_weights), grid["k0"], grid["channel_depth"])),
                             validation, TEXT_CHANNELS, fusion_config, lambda _: (k1, b),
                             lambda point: squared_distance(point.values(), (*current_weights, self.current.k0,
                                                                             self.current.channel_depth)))
        fused_config = fusion_config(fusion)
        fused_scores = [query.fused(k1, b, fused_config, TEXT_CHANNELS) for query in validation]
        grid = self.stages[S3]
        soft = score_stage(S3, ({"a": a, "b": unknown, "c": c} for a, unknown, c in
                                itertools.product(grid["a"], grid["b"], grid["c"]) if unknown < c),
                           validation, TEXT_CHANNELS, lambda point: configuration(fused_config, **point),
                           lambda _: (k1, b), lambda point: squared_distance(point.values(),
                                                                            parameters(self.current)["c1"].values()),
                           fused_scores)
        selected = configuration(fused_config, **soft)
        photo = score_stage(S4, ({"photo_weight": weight} for weight in self.stages[S4]["photo_weight"]),
                            photo_validation, (*TEXT_CHANNELS, PHOTO), lambda p: with_photo(selected, p["photo_weight"]),
                            lambda _: (k1, b), lambda p: (p["photo_weight"] - self.current.weights[PHOTO]) ** 2)
        state["chosen"] = {**parameters(with_photo(selected, photo["photo_weight"])), "bm25": bm25}
        state["current"] = {**parameters(self.current), "bm25": dict(zip(("k1", "b"), self.baseline_bm25))}
        state["seconds"] = perf_counter() - started
        write_json(OUTPUT / "tuning.json", state)


def squared_distance(left, right):
    return sum((actual - baseline) ** 2 for actual, baseline in zip(left, right))


def weight_classes(current):
    classes = defaultdict(list)
    for vector in itertools.product(S2_WEIGHT_GRID, repeat=len(TEXT_CHANNELS)):
        total = sum(vector)
        if total:
            signature = tuple(Fraction(weight) / Fraction(total) for weight in vector)
            classes[signature].append(vector)
    return sorted(min(values, key=lambda vector: (squared_distance(vector, current), vector))
                  for values in classes.values())


def with_photo(config, weight):
    return configuration(config, weights={**config.weights, PHOTO: weight})


def query_metrics(query, scores, details=False):
    target_rank = None
    if query.target >= 0:
        target_score = scores[query.target]
        target_rank = 1 + int(np.count_nonzero(scores > target_score))
        target_rank += int(np.count_nonzero(scores[:query.target] == target_score))
    top = top_indices(scores, TOP_K)
    hit = target_rank is not None and target_rank <= TOP_K
    share = None
    if query.requirements:
        share = float(query.counts[0, top].sum()) / (len(top) * query.requirements) if len(top) else 0.0
    result = {PRIMARY: 1.0 / math.log2(target_rank + 1) if hit else 0.0,
              SECONDARY: float(hit), "mrr": 1.0 / target_rank if target_rank else 0.0,
              METRICS[-1]: share}
    if details:
        result.update(target_rank=target_rank, top_10=query.ids[top].tolist())
    return result


def aggregate(rows):
    result = {}
    for name in METRICS:
        values = [row[name] for row in rows if row[name] is not None]
        result[name] = math.fsum(values) / len(values) if values else None
    return result


def paired_inference(rows, metric):
    selected = [(row["chosen"][metric], row["current"][metric]) for row in rows
                if row["chosen"][metric] is not None and row["current"][metric] is not None]
    n = len(selected)
    if not n:
        return {"n": 0, "delta": None, "interval95": None, "p_value": None}
    delta = np.asarray([a - b for a, b in selected], dtype=np.float64)
    observed = float(delta.mean())
    rng = np.random.default_rng(SEED)
    draws = []
    for start in range(0, BOOTSTRAP_RESAMPLES, RESAMPLE_BATCH):
        size = min(RESAMPLE_BATCH, BOOTSTRAP_RESAMPLES - start)
        draws.extend(delta[rng.integers(n, size=(size, n))].mean(axis=1))
    low, high = np.quantile(draws, INTERVAL).tolist()
    rng = np.random.default_rng(SEED)
    extreme = 0
    # An equal statistic must count as extreme even when the summation order rounds it differently.
    threshold = abs(observed) - np.finfo(np.float64).eps * 4
    for start in range(0, SIGN_FLIPS, RESAMPLE_BATCH):
        size = min(RESAMPLE_BATCH, SIGN_FLIPS - start)
        signs = 2 * rng.integers(0, 2, size=(size, n), dtype=np.int8) - 1
        flipped = (signs * delta).mean(axis=1)
        extreme += int(np.count_nonzero(np.abs(flipped) >= threshold))
    return {"n": n, "delta": observed, "interval95": [low, high], "p_value": (extreme + 1) / (SIGN_FLIPS + 1)}


def test_once(study):
    study.verify_gate()
    tuning_path = OUTPUT / "tuning.json"
    tuning = read_json(tuning_path)
    if tuning["inputs_sha256"] != study.inputs or "chosen" not in tuning:
        raise ValueError("Complete, current validation tuning is required for test")
    test_path = OUTPUT / "test.json"
    lock = {"inputs_sha256": study.inputs, "tuning_sha256": digest(tuning_path)}
    if test_path.exists():
        if read_json(test_path)["lock"] != lock:
            raise ValueError("Test has already been evaluated under a different lock")
        print("Existing test.json matches the locked validation selection", flush=True)
        return

    plan_path = OUTPUT / "test_lock.json"
    if plan_path.exists() and read_json(plan_path) != lock:
        raise ValueError("Test already started under a different lock")
    write_json(plan_path, lock)
    started = perf_counter()
    selected = tuning["chosen"]
    config = configuration(study.current, weights=selected["weights"], k0=selected["k0"],
                           channel_depth=selected["channel_depth"], **selected["c1"])
    k1, b = selected["bm25"]["k1"], selected["bm25"]["b"]
    photo_current = with_photo(config, study.current.weights[PHOTO])
    comparisons = {}
    plans = [
        ("search_vi", "vi", False, study.current, study.baseline_bm25),
        ("search_en", "en", False, study.current, study.baseline_bm25),
        ("photo_vi", "vi", True, photo_current, (k1, b)),
    ]
    for name, language, photos, current, current_bm25 in plans:
        indices = study.select(language, "test", photo_only=photos)
        if not indices:
            raise ValueError(f"No queries for {name}")
        channels = (*TEXT_CHANNELS, PHOTO) if photos else TEXT_CHANNELS
        checkpoint = OUTPUT / "test_progress" / f"{name}.json"
        rows = read_json(checkpoint) if checkpoint.exists() else {}
        current_setting = ranking_signature(current, current_bm25, channels)
        chosen_setting = ranking_signature(config, (k1, b), channels)
        identical = chosen_setting == current_setting
        for sequence, index in enumerate(indices, start=1):
            row = study.understood[index]
            if row["query_id"] in rows:
                continue
            query = study.query(index)
            candidate = query_metrics(query, query.rescore(query.fused(k1, b, config, channels), config), details=True)
            if identical:
                baseline = candidate
            else:
                baseline = query_metrics(query, query.rescore(query.fused(*current_bm25, current, channels), current),
                                         details=True)
            rows[row["query_id"]] = {"query_id": row["query_id"], "group": row["group"],
                                     "item_id": row["item_id"], "chosen": candidate, "current": baseline}
            write_json(checkpoint, rows)
            if sequence % 100 == 0:
                print(f"{name}: {sequence}/{len(indices)}", flush=True)
        values = [rows[study.understood[index]["query_id"]] for index in indices]
        comparisons[name] = {"n": len(values), "identical": identical,
                             "chosen": aggregate([row["chosen"] for row in values]),
                             "current": aggregate([row["current"] for row in values]),
                             "inference": {} if identical else {key: paired_inference(values, key) for key in METRICS},
                             "per_query": values, "chosen_config": chosen_setting, "current_config": current_setting}
    eng = comparisons["search_en"]["inference"].get(PRIMARY)
    write_json(test_path, {
        "lock": lock, "seed": SEED, "bootstrap_resamples": BOOTSTRAP_RESAMPLES, "sign_flips": SIGN_FLIPS,
        "p_value": "two-sided paired sign flip with add-one correction", "primary_metric": PRIMARY,
        "holm_family": ["search_vi", "photo_vi", "recommendation_amazon", "recommendation_retailrocket"],
        "holm_status": "awaiting joint search and recommendation family",
        "english_guard": {"significantly_below_zero": bool(eng and eng["delta"] < 0 and eng["p_value"] < SIGNIFICANCE),
                          "rule": "negative difference with two-sided sign-flip p < .05"},
        "comparisons": comparisons, "seconds": perf_counter() - started,
    })


def ranking_signature(config, bm25, channels):
    return {**parameters(configuration(config, weights={key: config.weights[key] for key in channels})),
            "bm25": dict(zip(("k1", "b"), bm25))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check web ranking fidelity, tune on validation, then test the lock.")
    parser.add_argument("step", choices=("equivalence", "tune", "test"))
    step = parser.parse_args().step
    experiment = Study()
    if step == "test":
        test_once(experiment)
    else:
        {"equivalence": experiment.equivalence, "tune": experiment.tune}[step]()

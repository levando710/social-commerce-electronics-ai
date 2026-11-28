"""Train and test asking-price models for laptops, headphones and phones (protocol price_listing_v1).

The method is chosen on validation, the test rows are read once, and a result is never overwritten.
`--export DIR` copies the categories that passed the gate to the web AI service.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import shutil

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

from phone_pricing.common.project_paths import PROCESSED_DATA_DIR, PROJECT_ROOT, configure_utf8_output
from phone_pricing.data.clean_listings import listing_from_row
from phone_pricing.features import listing_features as lf

CONFIG = PROJECT_ROOT.parent / "config/experiments/price_listing_v1.json"
OUTPUT = PROJECT_ROOT / "artifacts/price_listing_v1"
TEXT_FEATURES = ["brand", "line", "condition", "storage_type", "cpu_family", "cpu_suffix", "gpu_class",
                 "resolution", "kind", "wireless"]


def split_of(group_id, split) -> str:
    digest = hashlib.sha256(f"{split['seed']}:{int(group_id)}".encode()).hexdigest()
    position = int(digest[:12], 16) / 16**12
    if position < split["train"]:
        return "train"
    return "validation" if position < split["train"] + split["validation"] else "test"


def vocabulary(listings, config) -> dict:
    """Brands, product lines and title words, learned from the training rows only."""
    brands = sorted({lf.normalize_brand(item["brand"]) for item in listings} - {"unknown"})
    lines, words = collections.Counter(), collections.Counter()
    for item in listings:
        brand = lf.normalize_brand(item["brand"], item["title"], set(brands))
        name = " ".join(lf.model_words(brand, item["model"]))
        if name and name not in {"unknown", "khac", "dong khac"} and not name.isdigit():
            lines[name] += 1
        words.update(lf.title_tokens(item))
    return {
        "brands": brands,
        "lines": sorted(name for name, count in lines.items() if count >= config["line_min_count"]),
        "tokens": [word for word, count in words.most_common(config["title_tokens"]) if count >= 10],
    }


def table(listings, vocab, tokens: bool) -> pd.DataFrame:
    meta = {**vocab, "tokens": vocab["tokens"] if tokens else []}
    probe = lf.extract({**listings[0], "brand": "unknown"})
    meta["features"] = [*probe, "brand", "line", *("w_" + word for word in meta["tokens"])]
    return pd.DataFrame([lf.build_row(item, meta) for item in listings], columns=meta["features"])


def metrics(actual, predicted) -> dict:
    ratio = np.abs(predicted - actual) / actual
    return {
        "rows": int(len(actual)),
        "median_ape": float(np.median(ratio)),
        "within_20_percent": float(np.mean(ratio <= 0.2)),
        "mape": float(np.mean(ratio)),
        "mae_vnd": float(np.mean(np.abs(predicted - actual))),
    }


def fit_baseline(category, rows: pd.DataFrame, log_price) -> dict:
    values = collections.defaultdict(list)
    for row, target in zip(rows.to_dict("records"), log_price):
        for key in lf.baseline_keys(category, row):
            values[key].append(target)
    return {key: [float(np.median(items)), len(items)] for key, items in values.items()}


def predict_baseline(category, tables, rows: pd.DataFrame) -> np.ndarray:
    return np.array([next(tables[key][0] for key in lf.baseline_keys(category, row) if key in tables)
                     for row in rows.to_dict("records")])


def fit_catboost(candidate, config, seed, train, validation):
    model = CatBoostRegressor(
        loss_function=candidate["loss"], depth=candidate["depth"], iterations=config["iterations"],
        learning_rate=config["learning_rate"], random_seed=seed, verbose=False, allow_writing_files=False,
        thread_count=4,
    )
    model.fit(train, eval_set=validation, early_stopping_rounds=config["early_stopping"])
    return model


def train_category(category: str, config: dict, output: Path) -> dict:
    folder = output / category
    if (folder / "result.json").exists():
        raise SystemExit(f"{folder / 'result.json'} exists: the test was already read; use a new output folder")
    source = PROCESSED_DATA_DIR / f"{category}_listing_clean.csv"
    frame = pd.read_csv(source, encoding="utf-8-sig", low_memory=False)
    frame = frame[frame["usable"]].reset_index(drop=True)
    parts = frame["group_id"].map(lambda value: split_of(value, config["split"]))
    listings = [listing_from_row(category, row) for row in frame.to_dict("records")]
    price = frame["price"].to_numpy(dtype=float)
    index = {name: np.flatnonzero(parts.eq(name).to_numpy()) for name in ("train", "validation", "test")}
    vocab = vocabulary([listings[i] for i in index["train"]], config)
    tables = {tokens: table(listings, vocab, tokens) for tokens in (False, True)}
    log_price = np.log(price)
    categorical = [name for name in tables[False].columns if name in TEXT_FEATURES]

    def pool(tokens, rows):
        data = tables[tokens].iloc[rows]
        return Pool(data, log_price[rows], cat_features=categorical)

    baseline = fit_baseline(category, tables[False].iloc[index["train"]], log_price[index["train"]])
    scores = {"baseline_median_similar": metrics(
        price[index["validation"]],
        np.exp(predict_baseline(category, baseline, tables[False].iloc[index["validation"]])))}
    for candidate in config["candidates"]:
        model = fit_catboost(candidate, config, config["seeds"][0], pool(candidate["tokens"], index["train"]),
                             pool(candidate["tokens"], index["validation"]))
        scores[candidate["name"]] = metrics(
            price[index["validation"]], np.exp(model.predict(pool(candidate["tokens"], index["validation"]))))
        scores[candidate["name"]]["trees"] = int(model.tree_count_)
        print(f"  [{category}] validation {candidate['name']}: median APE {scores[candidate['name']]['median_ape']:.4f}",
              flush=True)
    selected = min(scores, key=lambda name: scores[name]["median_ape"])
    chosen = next((item for item in config["candidates"] if item["name"] == selected), None)
    tokens = bool(chosen and chosen["tokens"])

    # Test: read once, after the choice above.
    test = index["test"]
    baseline_test = metrics(price[test], np.exp(predict_baseline(category, baseline, tables[False].iloc[test])))
    models = [fit_catboost(chosen, config, seed, pool(tokens, index["train"]), pool(tokens, index["validation"]))
              for seed in config["seeds"]] if chosen else []

    def predict(data: pd.DataFrame, model=None):
        if not chosen:
            return np.exp(predict_baseline(category, baseline, data))
        return np.exp((model or models[0]).predict(Pool(data, cat_features=categorical)))

    per_seed = [metrics(price[test], predict(tables[tokens].iloc[test], model)) for model in models] or [baseline_test]
    mean = {key: float(np.mean([item[key] for item in per_seed])) for key in per_seed[0]}
    spread = {key: float(np.std([item[key] for item in per_seed])) for key in per_seed[0]}
    shipped = predict(tables[tokens].iloc[test])

    # What a web user may leave out.
    reduced = {
        "without_model_field": [{**listings[i], "model": ""} for i in test],
        "without_specs": [{**listings[i], "specs": {}} for i in test],
        "title_only": [{**listings[i], "model": "", "specs": {}, "description": ""} for i in test],
    }
    reduced = {name: metrics(price[test], predict(table(items, vocab, tokens))) for name, items in reduced.items()}

    validation = index["validation"]
    residual = log_price[validation] - np.log(predict(tables[tokens].iloc[validation]))
    low, high = (float(value) for value in np.quantile(residual, config["range_quantiles"]))
    coverage = float(np.mean((price[test] >= shipped * math.exp(low)) & (price[test] <= shipped * math.exp(high))))
    brands = tables[False].iloc[test]["brand"].to_numpy()
    by_brand = {name: metrics(price[test][brands == name], shipped[brands == name])
                for name, count in collections.Counter(brands).most_common() if count >= 20}

    limit = config["gate"]["max_median_ape"][category]
    passed = mean["median_ape"] <= limit and mean["median_ape"] <= baseline_test["median_ape"] + 1e-12
    support = collections.Counter()
    for row in tables[False].iloc[index["train"]].to_dict("records"):
        support.update({row["brand"], f"{row['brand']}|{row['line']}"})
    result = {
        "category": category,
        "data_file_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "rows": {name: int(len(rows)) for name, rows in index.items()},
        "validation": scores,
        "selected": selected,
        "test": {"mean_over_seeds": mean, "std_over_seeds": spread, "per_seed": per_seed,
                 "baseline_median_similar": baseline_test, "reduced_inputs": reduced,
                 "by_brand": by_brand, "range_coverage": coverage},
        "gate": {"max_median_ape": limit, "passed": bool(passed)},
    }
    meta = {
        "category": category, "protocol": config["name"], "method": selected,
        "features": list(tables[tokens].columns), "categorical": categorical,
        "brands": vocab["brands"], "lines": vocab["lines"], "tokens": vocab["tokens"] if tokens else [],
        "range_log": [low, high], "range_coverage": coverage, "median_ape": mean["median_ape"],
        "support": dict(support), "baseline": None if chosen else baseline,
        "trained_rows": int(len(index["train"])), "gate_passed": bool(passed),
    }
    folder.mkdir(parents=True, exist_ok=True)
    if chosen:
        models[0].save_model(str(folder / "model.cbm"))
    pd.DataFrame({"ad_id": frame["ad_id"].iloc[test], "price": price[test], "predicted": shipped.round()}).to_csv(
        folder / "test_predictions.csv", index=False)
    (folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    (folder / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{category}] selected {selected}: test median APE {mean['median_ape']:.4f} "
          f"(baseline {baseline_test['median_ape']:.4f}), within 20% {mean['within_20_percent']:.3f}, "
          f"gate {'PASSED' if passed else 'FAILED'}", flush=True)
    return result


def export(output: Path, target: Path) -> None:
    """Copy passed models and the shared feature code to the web AI service."""
    service = target.parent
    if not (service / "main.py").is_file():
        raise SystemExit(f"{service} is not the AI service folder")
    shutil.copyfile(Path(lf.__file__), service / "listing_features.py")
    for category in lf.CATEGORIES:
        meta = output / category / "meta.json"
        destination = target / category
        if destination.exists():
            shutil.rmtree(destination)
        if not meta.is_file() or not json.loads(meta.read_text(encoding="utf-8"))["gate_passed"]:
            print(f"{category}: not exported")
            continue
        destination.mkdir(parents=True)
        for name in ("meta.json", "model.cbm"):
            if (output / category / name).is_file():
                shutil.copyfile(output / category / name, destination / name)
        print(f"{category}: exported to {destination}")


def main() -> None:
    configure_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--category", choices=[*lf.CATEGORIES, "all"], default="all")
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--export", type=Path, help="model folder inside the AI service; skips training")
    args = parser.parse_args()
    if args.export:
        export(args.output, args.export.resolve())
        return
    config = json.loads(args.config.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.config, args.output / "config.json")
    for category in (lf.CATEGORIES if args.category == "all" else [args.category]):
        train_category(category, config, args.output)


if __name__ == "__main__":
    main()

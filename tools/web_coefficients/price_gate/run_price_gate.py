"""Evaluate the frozen web_coefficients_v1 price gate against a train-median guess."""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
from collections import defaultdict
from importlib import import_module
from pathlib import Path
import sys
from textwrap import dedent
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
SERVICE = ROOT / "webapp/ai-service"
MODEL_DIR = SERVICE / "price_model"
TRAINING_DIR = ROOT / "pricing/artifacts/price_listing_v1"
PROTOCOL = ROOT / "config/experiments/web_coefficients_v1.json"
OUTPUT = ROOT / "rag/artifacts/evaluation/web_coefficients_v1/price"
PARTS = ("train", "validation", "test")
EVALUATION_PARTS = ("validation", "test")
BOOTSTRAP_SEED = 20261211
BOOTSTRAP_RESAMPLES = 10_000
CONFIDENCE_LEVEL = 0.95
BOOTSTRAP_BATCH_SIZE = 256
GATE = 'not known_line and (row["brand"] == "unknown" or 2 * len(missing) >= len(WANTED[category]))'
LABELS = {"laptop": "Laptop", "phone": "Điện thoại", "headphones": "Tai nghe"}

sys.dont_write_bytecode = True
sys.path[:0] = [str(SERVICE), str(ROOT / "pricing/src")]
web = import_module("listing.price")
training = import_module("phone_pricing.training.train_listing_prices")
SLUGS = {category: slug for slug, category in web.CATEGORY_BY_SLUG.items()}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_splits(category, meta, config):
    source = training.PROCESSED_DATA_DIR / f"{category}_listing_clean.csv"
    artifact = TRAINING_DIR / category
    exported = MODEL_DIR / category
    record = load_json(artifact / "result.json")
    data_hash = sha256(source)
    meta_hash = sha256(exported / "meta.json")
    model_hash = sha256(exported / "model.cbm") if meta["baseline"] is None else None
    if (
        record["data_file_sha256"] != data_hash
        or meta_hash != sha256(artifact / "meta.json")
        or (model_hash is not None and model_hash != sha256(artifact / "model.cbm"))
        or meta["protocol"] != config["name"]
        or not meta["gate_passed"]
    ):
        raise ValueError(f"{category}: web model and training artifacts do not match")

    frame = pd.read_csv(source, encoding="utf-8-sig", low_memory=False)
    frame = frame[frame["usable"]].reset_index(drop=True)
    membership = frame["group_id"].map(lambda group: training.split_of(group, config["split"]))
    splits = {part: frame[membership.eq(part)] for part in PARTS}
    sizes = {part: len(rows) for part, rows in splits.items()}
    if sizes != record["rows"] or sizes["train"] != meta["trained_rows"] or not all(sizes.values()):
        raise ValueError(f"{category}: reconstructed split sizes do not match the training record")
    for column in ("group_id", "ad_id"):
        memberships = [set(rows[column]) for rows in splits.values()]
        if len(set.union(*memberships)) != sum(map(len, memberships)):
            raise ValueError(f"{category}: {column} appears in more than one split")
    saved_test = pd.read_csv(artifact / "test_predictions.csv")
    for column in ("ad_id", "price"):
        if not np.array_equal(splits["test"][column], saved_test[column]):
            raise ValueError(f"{category}: reconstructed test {column} does not match saved test")
    if not (np.isfinite(frame["price"]) & frame["price"].gt(0)).all():
        raise ValueError(f"{category}: evaluation requires finite positive prices")
    provenance = {
        "source": source.relative_to(ROOT).as_posix(),
        "data_sha256": data_hash,
        "web_meta_sha256": meta_hash,
        "web_model_sha256": model_hash,
        "method": meta["method"],
        "split_sizes": sizes,
        "category_train_median_vnd": float(splits["train"]["price"].median()),
        "wanted_specs": list(web.WANTED[category]),
    }
    return splits, provenance


def ungated_estimator():
    """Run the actual web method in memory, dropping exactly its early refusal branch."""
    method = web.PriceEstimator.estimate
    tree = ast.parse(dedent(inspect.getsource(method)))
    body = tree.body[0].body
    predicate = ast.dump(ast.parse(GATE, mode="eval").body)
    gates = [node for node in body if isinstance(node, ast.If) and ast.dump(node.test) == predicate]
    if (
        len(gates) != 1
        or gates[0].orelse
        or len(gates[0].body) != 1
        or not isinstance(gates[0].body[0], ast.Return)
    ):
        raise RuntimeError("PriceEstimator.estimate changed its refusal branch")
    body.remove(gates[0])
    observed_rows = []

    def record_row(listing, meta):
        row = web.lf.build_row(listing, meta)
        observed_rows.append(row)
        return row

    scope = {**method.__globals__, "lf": SimpleNamespace(**vars(web.lf))}
    scope["lf"].build_row = record_row
    exec(compile(tree, inspect.getfile(method), "exec"), scope)

    def estimate(estimator, post):
        observed_rows.clear()
        result = scope["estimate"](estimator, post)
        (row,) = observed_rows
        return result, row

    return estimate


def web_post(category, source_row):
    listing = training.listing_from_row(category, source_row)
    specs = listing["specs"]
    if specs.get("connectivity") == "wired+wireless":
        # The form offers both modes separately. Web features already prioritize wireless.
        specs["connectivity"] = "wireless"
    return {
        **{key: listing[key] for key in ("title", "description", "brand", "model", "conditionPercent")},
        "categorySlug": SLUGS[category],
        "condition": "NEW" if listing["condition"] == "new" else "GOOD",
        "specs": specs,
    }


def score_rows(category, frame, estimator, estimate, guess):
    scored = []
    for source in frame.to_dict("records"):
        post = web_post(category, source)
        predicted, features = estimate(estimator, post)
        current = estimator.estimate(post)
        known_line = features["line"] != "unknown"
        brand_known = features["brand"] != "unknown"
        missing = len(predicted["missingSpecs"])
        expected_refusal = not known_line and (
            not brand_known or 2 * missing >= len(web.WANTED[category])
        )
        expected_current = (
            {
                "available": True,
                "enough": False,
                "missingSpecs": predicted["missingSpecs"],
                "unknownBrand": not brand_known,
            }
            if expected_refusal
            else predicted
        )
        if not predicted["enough"] or current != expected_current:
            raise ValueError(f"{category}/{source['ad_id']}: web fidelity check failed")
        actual = float(source["price"])
        scored.append(
            {
                "ad_id": int(source["ad_id"]),
                "group_id": int(source["group_id"]),
                "known_line": known_line,
                "brand_known": brand_known,
                "missing": missing,
                "similar_count": predicted["similarCount"],
                "current_answered": current["enough"],
                "actual_vnd": actual,
                "predicted_vnd": predicted["price"],
                "model_ape": abs(predicted["price"] - actual) / actual,
                "guess_ape": abs(guess - actual) / actual,
            }
        )
    return scored


def metrics(rows, *, bootstrap=False):
    values = np.array([(row["model_ape"], row["guess_ape"]) for row in rows])
    median = np.median(values, axis=0).tolist() if rows else [None, None]
    result = {"rows": len(rows), "model_median_ape": median[0], "guess_median_ape": median[1]}
    if bootstrap:
        bounds = [None, None]
        if rows:
            rng = np.random.default_rng(BOOTSTRAP_SEED)
            resamples = np.empty((BOOTSTRAP_RESAMPLES, values.shape[1]))
            for start in range(0, BOOTSTRAP_RESAMPLES, BOOTSTRAP_BATCH_SIZE):
                end = min(start + BOOTSTRAP_BATCH_SIZE, BOOTSTRAP_RESAMPLES)
                indices = rng.integers(len(rows), size=(end - start, len(rows)))
                resamples[start:end] = np.median(values[indices], axis=1)
            tail = (1 - CONFIDENCE_LEVEL) / 2
            bounds = np.quantile(resamples, [tail, 1 - tail], axis=0).T.tolist()
        result.update(model_ci95=bounds[0], guess_ci95=bounds[1])
    return result


def group_key(row):
    return row["known_line"], row["brand_known"], row["missing"]


def grouped_errors(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[group_key(row)].append(row)
    return [
        {
            "known_line": known_line,
            "brand_known": brand_known,
            "missing": missing,
            **metrics(group, bootstrap=True),
        }
        for (known_line, brand_known, missing), group in sorted(grouped.items())
    ]


def refuses(rule, group):
    known_line, brand_known, missing = group
    if known_line or rule == "never_refuse":
        return False
    if rule == "unknown_line":
        return True
    return not brand_known or missing >= rule


def policy_metrics(rows, answered, *, bootstrap=False):
    return {
        "total_rows": len(rows),
        "answer_rate": len(answered) / len(rows),
        **metrics(answered, bootstrap=bootstrap),
    }


def select_rule(rows, groups, wanted_count):
    # For ties use the least restrictive rule, including on groups absent from validation.
    rules = ["never_refuse", *range(wanted_count, 0, -1), "unknown_line"]
    candidates = []
    for rule in rules:
        answered = [row for row in rows if not refuses(rule, group_key(row))]
        stats = policy_metrics(rows, answered)
        errors = sum(
            refuses(rule, group_key(group))
            != (group["model_median_ape"] >= group["guess_median_ape"])
            for group in groups
        )
        candidates.append(
            {
                "rule": rule,
                **stats,
                "mismatched_groups": errors,
                "answered_beat_guess": bool(answered)
                and stats["model_median_ape"] < stats["guess_median_ape"],
            }
        )
    winners = [candidate for candidate in candidates if candidate["mismatched_groups"] == 0]
    method = "exact_groups"
    if not winners:
        eligible = [candidate for candidate in candidates if candidate["answered_beat_guess"]]
        best_count = max((candidate["rows"] for candidate in eligible), default=None)
        winners = [candidate for candidate in eligible if candidate["rows"] == best_count]
        method = "highest_coverage_beating_guess" if winners else "no_eligible_candidate"
    return {
        "rule": winners[0]["rule"] if winners else None,
        "method": method,
        "tied_rules": [candidate["rule"] for candidate in winners],
        "candidates": candidates,
    }


def similar_errors(rows):
    known = [row for row in rows if row["known_line"]]
    return {
        "unknown_line": metrics([row for row in rows if not row["known_line"]], bootstrap=True),
        "known_line_below_threshold": metrics(
            [row for row in known if row["similar_count"] < web.FEW_SIMILAR], bootstrap=True
        ),
        "known_line_at_or_above_threshold": metrics(
            [row for row in known if row["similar_count"] >= web.FEW_SIMILAR], bootstrap=True
        ),
    }


def evaluate():
    training_config = load_json(TRAINING_DIR / "config.json")
    protocol = load_json(PROTOCOL)
    estimator = web.PriceEstimator.load(MODEL_DIR)
    if set(estimator.models) != set(SLUGS):
        raise ValueError("A web price model could not be loaded")
    feature_source = Path(training.lf.__file__)
    feature_hash = sha256(Path(web.lf.__file__))
    if sha256(feature_source) != feature_hash:
        raise ValueError("Web and training feature extraction differ")
    estimate = ungated_estimator()
    results = {
        "protocol": protocol["name"],
        "protocol_sha256": sha256(PROTOCOL),
        "price_gate_protocol": protocol["price_gate"],
        "training_protocol": training_config["name"],
        "training_config_sha256": sha256(TRAINING_DIR / "config.json"),
        "split": training_config["split"],
        "web_estimator_sha256": sha256(Path(web.__file__)),
        "feature_sha256": feature_hash,
        "bootstrap": {
            "seed": BOOTSTRAP_SEED,
            "resamples": BOOTSTRAP_RESAMPLES,
            "confidence_level": CONFIDENCE_LEVEL,
            "unit": "paired rows",
            "interval": "percentile",
            "seed_reset_per_interval": True,
        },
        "selection_scope": "per category (candidate k range depends on WANTED)",
        "tie_break": "least restrictive candidate",
        "reporting_thresholds": {"few_similar": web.FEW_SIMILAR, "rough_error": web.ROUGH_ERROR},
        "categories": {},
    }
    datasets = {}
    for category, (meta, _) in sorted(estimator.models.items()):
        splits, provenance = load_splits(category, meta, training_config)
        datasets[category] = splits
        results["categories"][category] = {
            "provenance": provenance,
            "web_metadata_median_ape": meta["median_ape"],
            "web_rough_warning": meta["median_ape"] > web.ROUGH_ERROR,
        }

    all_test, chosen_test, current_test = [], [], []
    for part in EVALUATION_PARTS:
        for category, report in results["categories"].items():
            guess = report["provenance"]["category_train_median_vnd"]
            rows = score_rows(category, datasets[category][part], estimator, estimate, guess)
            print(f"[{category}] {part}: checked {len(rows)} web predictions", flush=True)
            groups = grouped_errors(rows)
            report[part] = {
                "rows": rows,
                "groups": groups,
                "category_error": metrics(rows, bootstrap=True),
                "similar_error": similar_errors(rows),
            }
            if part == "validation":
                report["selection"] = select_rule(rows, groups, len(web.WANTED[category]))
                continue
            chosen = report["selection"]["rule"]
            current = [row for row in rows if row["current_answered"]]
            answered = (
                [] if chosen is None else [row for row in rows if not refuses(chosen, group_key(row))]
            )
            all_test.extend(rows)
            chosen_test.extend(answered)
            current_test.extend(current)
            stats = policy_metrics(rows, answered, bootstrap=True) if chosen is not None else None
            report[part]["policies"] = {
                "chosen": stats,
                "current": policy_metrics(rows, current, bootstrap=True),
            }
            report[part]["passes_adoption_check"] = passes_adoption_check(stats)
    complete = all(report["selection"]["rule"] is not None for report in results["categories"].values())
    results["test_pooled"] = {
        "chosen": policy_metrics(all_test, chosen_test, bootstrap=True) if complete else None,
        "current": policy_metrics(all_test, current_test, bootstrap=True),
    }
    results["test_pooled"]["passes_adoption_check"] = passes_adoption_check(
        results["test_pooled"]["chosen"]
    )
    return results


def passes_adoption_check(stats):
    return bool(stats and stats["rows"] and stats["model_median_ape"] <= stats["guess_median_ape"])


def pct(value):
    return "—" if value is None else f"{value:.2%}"


def ape(stats, kind):
    value = pct(stats[f"{kind}_median_ape"])
    bounds = stats.get(f"{kind}_ci95")
    return f"{value} [{pct(bounds[0])} đến {pct(bounds[1])}]" if bounds else value


def rule_label(rule):
    if isinstance(rule, int):
        return f"Không rõ dòng và (không rõ hãng hoặc thiếu ≥ {rule})"
    names = {
        None: "Chưa chọn được",
        "never_refuse": "Không chặn",
        "unknown_line": "Chặn khi không rõ dòng",
    }
    return names[rule]


def summary(results):
    categories = results["categories"]
    pooled = results["test_pooled"]
    lines = [
        "# Thực nghiệm cổng gợi ý giá",
        "",
        "## Kết quả trên test",
        "",
    ]
    if pooled["chosen"] is not None:
        chosen, current = pooled["chosen"], pooled["current"]
        lines += [
            f"Quy tắc đã chọn trả giá cho {pct(chosen['answer_rate'])} số tin, so với "
            f"{pct(current['answer_rate'])} với cổng hiện tại. APE trung vị trên các tin được "
            f"trả giá lần lượt là {pct(chosen['model_median_ape'])} và "
            f"{pct(current['model_median_ape'])}. Mốc đoán trên các tin mà quy tắc đã chọn "
            f"trả giá có APE trung vị {pct(chosen['guess_median_ape'])}.",
            "",
        ]
    lines += [
        "APE là sai số tuyệt đối chia cho giá rao thật. Mốc đoán là trung vị giá trên "
        "train cùng loại hàng, tính sai số trên đúng các tin được trả giá của mỗi quy tắc.",
        "",
        "| Loại hàng | Quy tắc | Tin được trả giá | Tỉ lệ | APE mô hình [KTC 95%] | APE đoán [KTC 95%] |",
        "|---|---|---:|---:|---:|---:|",
    ]
    test_stats = [
        (LABELS[category], report["test"]["policies"]) for category, report in categories.items()
    ]
    for category, policies in [*test_stats, ("Gộp ba loại", pooled)]:
        for policy, label in (("chosen", "Đã chọn"), ("current", "Hiện tại")):
            stats = policies[policy]
            if stats is None:
                lines.append(f"| {category} | {label} | — | — | — | — |")
                continue
            lines.append(
                f"| {category} | {label} | {stats['rows']}/{stats['total_rows']} "
                f"| {pct(stats['answer_rate'])} | {ape(stats, 'model')} | {ape(stats, 'guess')} |"
            )
    lines += [
        "",
        "Cổng hiện tại chặn khi không rõ dòng và (không rõ hãng hoặc `2 × số thiếu ≥ số thông số chính`).",
        "Protocol yêu cầu APE trung vị của các tin được trả giá trên test không cao hơn mốc đoán.",
        "",
        "## Chọn quy tắc trên validation",
        "",
        "Chọn theo từng loại hàng vì số thông số chính khác nhau. Ưu tiên quy tắc chặn đúng tất cả "
        "nhóm có APE trung vị của mô hình ≥ mốc đoán. Khi không có quy tắc khớp, ưu tiên tỉ lệ trả giá "
        "cao nhất trong số quy tắc có các tin được trả giá với APE trung vị thấp hơn mốc đoán. "
        "Nếu đồng hạng, lấy quy tắc ít chặn nhất.",
        "",
        "| Loại hàng | Quy tắc được chọn | Cách chọn | Điều kiện trên test |",
        "|---|---|---|---|",
    ]
    methods = {
        "exact_groups": "Khớp đúng các nhóm",
        "highest_coverage_beating_guess": "Trả giá nhiều nhất",
        "no_eligible_candidate": "Không có ứng viên đạt",
    }
    for category, report in categories.items():
        choice = report["selection"]
        passed = "Đạt" if report["test"]["passes_adoption_check"] else "Không đạt"
        lines.append(
            f"| {LABELS[category]} | {rule_label(choice['rule'])} | {methods[choice['method']]} | {passed} |"
        )
    lines += [
        "",
        "| Loại hàng | Ứng viên | Tỉ lệ trả giá | APE mô hình | APE đoán | Nhóm chặn lệch |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for category, report in categories.items():
        for candidate in report["selection"]["candidates"]:
            lines.append(
                f"| {LABELS[category]} | {rule_label(candidate['rule'])} "
                f"| {pct(candidate['answer_rate'])} | {ape(candidate, 'model')} "
                f"| {ape(candidate, 'guess')} | {candidate['mismatched_groups']} |"
            )

    lines += [
        "",
        "## Dữ liệu và đối chiếu",
        "",
        "Giữ các dòng `usable` trong CSV sạch và gọi `train_listing_prices.split_of` với `group_id`. "
        "Hàm băm SHA-256 chuỗi `seed:group_id` với seed 20261128. Cấu hình chia 70/15/15 theo nhóm gần trùng.",
        "",
        "SHA-256 của CSV, metadata và trọng số khớp artifact huấn luyện. Số dòng từng tập và danh sách "
        "`ad_id` cùng giá của test khớp hồ sơ đã lưu. `group_id` và `ad_id` không giao giữa các tập. "
        "So sánh với hàm web nguyên gốc trên từng tin cho kết quả trùng khi cổng hiện tại trả giá "
        "và khớp thông báo khi cổng từ chối.",
        "",
        "| Loại hàng | Mô hình web | Train | Validation | Test | Trung vị train (đ) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for category, report in categories.items():
        data = report["provenance"]
        counts = data["split_sizes"]
        lines.append(
            f"| {LABELS[category]} | `{data['method']}` | {counts['train']} | {counts['validation']} "
            f"| {counts['test']} | {data['category_train_median_vnd']:,.0f} |"
        )

    lines += [
        "",
        "## Sai số theo nhóm",
        "",
        "`results.json` có đầy đủ các nhóm theo loại hàng, dòng máy, hãng và số thông số thiếu. "
        "Dòng và hãng được tính là rõ khi đặc trưng web khác `unknown`. Số thiếu tính theo `WANTED`. "
        "Khoảng tin cậy là percentile bootstrap ghép cặp theo dòng với 10.000 lần lấy mẫu, seed 20261211.",
        "",
        "Bảng dưới đây liệt kê các nhóm có APE trung vị của mô hình bằng hoặc cao hơn mốc đoán.",
        "",
        "| Tập | Loại hàng | Rõ dòng | Rõ hãng | Thiếu | Tin | APE mô hình [KTC 95%] | APE đoán [KTC 95%] |",
        "|---|---|---|---|---:|---:|---:|---:|",
    ]
    for part in EVALUATION_PARTS:
        for category, report in categories.items():
            for group in report[part]["groups"]:
                if group["model_median_ape"] < group["guess_median_ape"]:
                    continue
                line = "Có" if group["known_line"] else "Không"
                brand = "Có" if group["brand_known"] else "Không"
                lines.append(
                    f"| {part} | {LABELS[category]} | {line} | {brand} | {group['missing']} "
                    f"| {group['rows']} | {ape(group, 'model')} | {ape(group, 'guess')} |"
                )

    lines += [
        "",
        "## Ngưỡng cảnh báo trên test",
        "",
        f"Web chỉ xét `FEW_SIMILAR={web.FEW_SIMILAR}` khi nhận ra dòng máy. "
        f"`ROUGH_ERROR={web.ROUGH_ERROR}` được so với APE trung vị trong metadata. "
        "Bảng dùng giá khi tắt cổng. Hai ngưỡng chỉ dùng để báo cáo.",
        "",
        "| Loại hàng | Tin test | APE mô hình [KTC 95%] | APE đoán [KTC 95%] | APE metadata | Web cảnh báo thô |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for category, report in categories.items():
        stats = report["test"]["category_error"]
        rough = "Có" if report["web_rough_warning"] else "Không"
        lines.append(
            f"| {LABELS[category]} | {stats['rows']} | {ape(stats, 'model')} | {ape(stats, 'guess')} "
            f"| {pct(report['web_metadata_median_ape'])} | {rough} |"
        )
    lines += [
        "",
        "| Loại hàng | Tin tương tự | Tin test | APE mô hình [KTC 95%] | APE đoán [KTC 95%] |",
        "|---|---|---:|---:|---:|",
    ]
    support = {
        "unknown_line": "Không rõ dòng",
        "known_line_below_threshold": f"< {web.FEW_SIMILAR}",
        "known_line_at_or_above_threshold": f"≥ {web.FEW_SIMILAR}",
    }
    for category, report in categories.items():
        for key, stats in report["test"]["similar_error"].items():
            lines.append(
                f"| {LABELS[category]} | {support[key]} | {stats['rows']} "
                f"| {ape(stats, 'model')} | {ape(stats, 'guess')} |"
            )

    lines += [
        "",
        "## Hạn chế",
        "",
        "- Nhãn là giá rao. Tập gồm các tin đã qua lọc và giữ các trường có sẵn trong CSV, "
        "nên có thể khác bài người bán đang soạn. Tin mới gửi `NEW`, tin đã dùng hoặc qua sửa chữa gửi "
        "`GOOD` (web quy về `used`). Tai nghe hỗ trợ cả hai kiểu kết nối dùng lựa chọn `wireless`, "
        "phù hợp với thứ tự nhận diện của web.",
        "- CatBoost dùng validation để dừng sớm và chọn mô hình. Hồ sơ huấn luyện đã dùng test "
        "để xét xuất mô hình web. Thực nghiệm chọn cổng trên validation.",
        "- Nhóm ít tin cho khoảng tin cậy kém ổn định. Bootstrap lấy mẫu theo dòng trong một tập, "
        "nên có thể đánh giá thấp bất định nếu các tin cùng `group_id` tương quan.",
        "",
        "Chạy lại từ gốc repo bằng `.venvs/pricing/Scripts/python.exe -B tools/web_coefficients/price_gate/run_price_gate.py`.",
    ]
    return "\n".join(lines) + "\n"


def main():
    results = evaluate()
    markdown = summary(results)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    (OUTPUT / "summary.md").write_text(markdown, encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

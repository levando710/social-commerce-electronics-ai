import argparse
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import patch
from zipfile import is_zipfile

import numpy as np

from data import (
    AMAZON_POSTS,
    AMAZON_VECTORS,
    RETAIL_SUMMARY,
    ROOT,
    DatasetStore,
    load_amazon,
    load_retailrocket,
    read_json,
)
from evaluation import ALPHA, BOOTSTRAPS, METRICS, SEED, SIGN_FLIPS, aggregate, holm, measure, paired
from fast import FastRecommender, TOP_K
from recommend import interest
from recommend.recommender import ContentRecommender
from settings import RankingConfig, RecommendationConfig

PROTOCOL = ROOT / "config" / "experiments" / "web_coefficients_v1.json"
OUTPUT = ROOT / "rag" / "artifacts" / "evaluation" / "web_coefficients_v1" / "recommend"
SEARCH_TEST = OUTPUT.parent / "search" / "test.json"
SEARCH_PRIMARY = "ndcg@10"
DATASETS = {"amazon": load_amazon, "retailrocket": load_retailrocket}
NAMES = {"amazon": "Amazon", "retailrocket": "RetailRocket"}
REFERENCE_USERS = 50
ROUNDS = 2
POLL_SECONDS = 5 * 60
WAIT_SECONDS = 6 * 60 * 60
MAX_LOGGED_MISMATCHES = 5
MAX_BLAS_THREADS = 2
FAMILY = ("search", "photo", "amazon", "retailrocket")


def log(message):
    print(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {message}", flush=True)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_text(value, encoding="utf-8", newline="\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def save(filename, value):
    write(OUTPUT / filename, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def load(filename, default):
    path = OUTPUT / filename
    return read_json(path) if path.is_file() else default


def search_p_values():
    if not SEARCH_TEST.is_file():
        return {}
    search = read_json(SEARCH_TEST)
    if (search["seed"], search["bootstrap_resamples"], search["sign_flips"]) != (
        SEED, BOOTSTRAPS, SIGN_FLIPS,
    ) or search["primary_metric"] != SEARCH_PRIMARY:
        raise ValueError("Search test uses different statistical settings")
    return {
        name: 1.0 if comparison["identical"] else comparison["inference"][SEARCH_PRIMARY]["p_value"]
        for name, key in (("search", "search_vi"), ("photo", "photo_vi"))
        if (comparison := search["comparisons"].get(key)) is not None
    }


def ready(name):
    if name == "amazon":
        return AMAZON_POSTS.is_file() and is_zipfile(AMAZON_VECTORS)
    return RETAIL_SUMMARY.is_file()


def dataset_info(dataset):
    return {
        "split": dataset.split,
        "users": len(dataset.users),
        "candidates_before_seen_filter": len(dataset.candidate_ids),
        "vectors": {channel: len(rows) for channel, rows in dataset.vectors.items()},
        "sources": [path.relative_to(ROOT).as_posix() for path in dataset.sources],
        **dataset.counts,
    }


def check_cases(dataset, current):
    if dataset.name == "amazon":
        changes = (
            {"text_weight": 0, "category_weight": 1, "spec_weight": 0.8,
             "doublings_apart": 1, "diversity": 0.5},
            {"text_weight": 1, "category_weight": 0, "spec_weight": 0.2,
             "doublings_apart": 4, "diversity": 1},
        )
    else:
        changes = (
            {"save_weight": 1, "message_weight": 16, "history_half_life": 0, "history_limit": 10},
            {"save_weight": 8, "message_weight": 1, "history_half_life": 5, "history_limit": 100},
        )
    return [dataset.effective(current), *(dataset.effective({**current, **change}) for change in changes)]


def check_equivalence(engine, cases):
    dataset = engine.dataset
    indices = sorted(np.random.default_rng(SEED).choice(
        len(dataset.users), size=REFERENCE_USERS, replace=False,
    ).tolist())
    store = DatasetStore(dataset)
    results = []
    for settings in cases:
        started = monotonic()
        mismatches = []
        matches = 0
        fast_ranks = list(engine.rank(settings, indices))
        config = RecommendationConfig(**{
            key: value for key, value in settings.items() if key != "doublings_apart"
        })
        web = ContentRecommender(store, config=config)
        with patch.object(interest, "DOUBLINGS_APART", settings["doublings_apart"]):
            for index, actual in zip(indices, fast_ranks):
                expected = [pid for pid, _, _ in web.recommend(index, TOP_K)]
                if expected == actual:
                    matches += 1
                elif len(mismatches) < MAX_LOGGED_MISMATCHES:
                    mismatches.append({
                        "user_id": dataset.users[index].id,
                        "web": [dataset.item_ids[pid] for pid in expected],
                        "vectorized": [dataset.item_ids[pid] for pid in actual],
                    })
        result = {
            "settings": settings,
            "users": len(indices),
            "matches": matches,
            "mismatch_examples": mismatches,
            "seconds": monotonic() - started,
        }
        log(f"{dataset.name} fidelity {matches}/{len(indices)} in {result['seconds']:.1f}s")
        results.append(result)
    return results, [dataset.users[index].id for index in indices]


def tune(engine, current, protocol):
    started = monotonic()
    dataset = engine.dataset
    indices = range(len(dataset.users))
    grids = protocol["grids"]
    decided = protocol[dataset.name]["decides"]
    coordinates = [key for key in grids if key in decided]
    settings = dataset.effective(current)
    cache = {}

    def evaluate(cfg):
        key = tuple(sorted(cfg.items()))
        if key not in cache:
            point_started = monotonic()
            points = aggregate(measure(engine, cfg, indices))
            cache[key] = {**points, "seconds": monotonic() - point_started}
            return cache[key], False
        return cache[key], True

    baseline, _ = evaluate(settings)
    steps = []
    for number in range(1, ROUNDS + 1):
        for coordinate in coordinates:
            before = settings.copy()
            trials = []
            for value in grids[coordinate]:
                cfg = {**before, coordinate: value}
                metrics, cached = evaluate(cfg)
                trials.append({"value": value, "settings": cfg, "metrics": metrics, "cached": cached})
            best = max(trials, key=lambda trial: (
                trial["metrics"]["ndcg_at_10"], trial["metrics"]["hr_at_10"],
                -abs(trial["value"] - current[coordinate]),
            ))
            settings = best["settings"]
            steps.append({
                "round": number, "coordinate": coordinate, "starting_value": before[coordinate],
                "selected_value": best["value"], "selected_metrics": best["metrics"], "trials": trials,
            })
            log(f"{dataset.name} validation R{number} {coordinate}={best['value']} "
                f"NDCG={best['metrics']['ndcg_at_10']:.8f}")
    return {
        **dataset_info(dataset), "baseline_settings": dataset.effective(current),
        "baseline_metrics": baseline, "steps": steps, "selected_settings": settings,
        "selected_metrics": evaluate(settings)[0], "unique_settings": len(cache),
        "seconds": monotonic() - started,
    }


def combine(tuning, current):
    settings = current.copy()
    for result in tuning["datasets"].values():
        for step in result["steps"]:
            key = step["coordinate"]
            settings[key] = result["selected_settings"][key]
    if settings["save_weight"] <= settings["like_weight"]:
        settings["like_weight"] = (settings["view_weight"] + settings["save_weight"]) / 2
    return settings


def strict_action_order(settings):
    return settings["view_weight"] < settings["like_weight"] < settings["save_weight"]


def evaluate_test(engine, current, combined):
    started = monotonic()
    dataset = engine.dataset
    current = dataset.effective(current)
    chosen = dataset.effective(combined)
    identical = current == chosen
    indices = range(len(dataset.users))
    old_records = measure(engine, current, indices)
    new_records = old_records if identical else measure(engine, chosen, indices)
    differences = {metric: paired(old_records, new_records, metric) for metric in METRICS}
    return {
        **dataset_info(dataset), "current_settings": current, "chosen_settings": chosen,
        "identical_settings": identical, "current": aggregate(old_records),
        "chosen": aggregate(new_records), "paired": differences,
        "per_user": [
            {"user_id": user.id, "target_item_id": dataset.item_ids[user.target],
             "current": previous, "chosen": selected}
            for user, previous, selected in zip(dataset.users, old_records, new_records)
        ],
        "seconds": monotonic() - started,
    }


def record_adoption(test, search_p, photo_p, combined):
    known = {
        name: result["paired"]["ndcg_at_10"]["p_raw"]
        for name, result in test["datasets"].items()
    }
    known.update({name: p for name, p in (("search", search_p), ("photo", photo_p)) if p is not None})
    missing = [name for name in FAMILY if name not in known]
    lower = holm({**dict.fromkeys(missing, 0.0), **known})
    upper = holm({**dict.fromkeys(missing, 1.0), **known})
    verdicts = {}
    for name, result in test["datasets"].items():
        primary = result["paired"]["ndcg_at_10"]
        if result["identical_settings"]:
            verdict = "confirmed_by_validation"
        elif primary["ci95"][0] <= 0 or lower[name] >= ALPHA:
            verdict = "keep_current"
        elif upper[name] < ALPHA:
            verdict = "passes"
        else:
            verdict = "pending_holm"
        result["adoption"] = {
            "p_holm": lower[name] if not missing else None,
            "p_holm_bounds": [lower[name], upper[name]],
            "verdict": verdict,
        }
        verdicts[name] = verdict
    if len(verdicts) < len(DATASETS):
        overall = "pending_test"
    elif "keep_current" in verdicts.values():
        overall = "keep_current"
    elif "pending_holm" in verdicts.values():
        overall = "pending_holm"
    elif all(verdict == "confirmed_by_validation" for verdict in verdicts.values()):
        overall = "confirmed_by_validation"
    else:
        overall = "passes"
    test["adoption"] = {
        "primary_metric": "ndcg_at_10", "alpha": ALPHA, "family": list(FAMILY),
        "family_p_raw": known, "missing_comparisons": missing,
        "recommendation_set_verdict": overall,
        "strict_action_order_satisfied": strict_action_order(combined),
    }


def report(tuning, test, equivalence, elapsed, pending):
    lines = ["# Thực nghiệm hệ số gợi ý bài", ""]
    if pending:
        lines += ["Chưa hoàn tất. " + " ".join(pending), ""]
    if combined := tuning.get("combined"):
        lines += [
            "## Bộ hệ số gộp được chọn", "", "| Hệ số | Hiện tại | Chọn |", "|---|---:|---:|",
            *[f"| `{key}` | {tuning['current'][key]} | {value} |" for key, value in combined.items()], "",
        ]
        if not strict_action_order(combined):
            lines += [
                "Lưới chọn `save_weight` bằng `view_weight`. Quy tắc trung điểm cho `like_weight`",
                "cùng giá trị. Cả ba hệ số bằng 1, vi phạm thứ tự nghiêm ngặt `VIEW < LIKE < SAVE`.", "",
            ]
    if tuning["datasets"]:
        lines += ["## Validation", ""]
    for name, result in tuning["datasets"].items():
        lines += [
            f"### {NAMES[name]} ({result['users']:,} người dùng)", "",
            "| Vòng | Hệ số | Giá trị chọn | NDCG@10 | HR@10 | Đa dạng |",
            "|---:|---|---:|---:|---:|---:|",
        ]
        base = result["baseline_metrics"]
        lines.append(f"| — | Bộ hiện tại | — | {metric_cells(base)} |")
        for step in result["steps"]:
            lines.append(f"| {step['round']} | `{step['coordinate']}` | {step['selected_value']} "
                         f"| {metric_cells(step['selected_metrics'])} |")
        lines.append("")
    if tuning["datasets"]:
        lines += [
            "`tuning.json` lưu điểm cho từng giá trị trong lưới. Khi NDCG@10 và HR@10 "
            "bằng nhau, ưu tiên giá trị gần mặc định web hơn. Nếu khoảng cách cũng bằng nhau, "
            "giữ giá trị xuất hiện trước trong lưới.", "",
        ]
    if test["datasets"]:
        lines += [
            "## Test", "",
            "| Tập | Bộ hệ số | NDCG@10 | HR@10 | Đa dạng |",
            "|---|---|---:|---:|---:|",
        ]
        for name, result in test["datasets"].items():
            lines += [
                f"| {NAMES[name]} ({result['users']:,}) | Hiện tại | {metric_cells(result['current'])} |",
                f"| {NAMES[name]} ({result['users']:,}) | Gộp | {metric_cells(result['chosen'])} |",
            ]
        lines += [
            "", "| Tập | Chỉ số | Gộp − hiện tại | Khoảng 95% | p thô | p Holm |",
            "|---|---|---:|---|---:|---:|",
        ]
        for name, result in test["datasets"].items():
            for metric, label in zip(METRICS, ("NDCG@10", "HR@10", "Đa dạng")):
                stats = result["paired"][metric]
                adjusted = "—"
                if metric == METRICS[0]:
                    adoption = result["adoption"]
                    if adoption["p_holm"] is not None:
                        adjusted = fmt(adoption["p_holm"])
                    else:
                        adjusted = interval(adoption["p_holm_bounds"])
                lines.append(f"| {NAMES[name]} | {label} | {fmt(stats['difference'])} "
                             f"| {interval(stats['ci95'])} | {fmt(stats['p_raw'])} | {adjusted} |")
        lines += [
            "", f"Khoảng 95% dùng bootstrap cặp {BOOTSTRAPS:,} lần. Giá trị p hai phía dùng "
            f"hoán vị dấu cặp {SIGN_FLIPS:,} lần, seed `{SEED}`.",
            "NDCG@10 là chỉ số dùng để xét áp dụng. HR@10 và độ đa dạng là chỉ số phụ.", "",
        ]
        retail_test = test["datasets"].get("retailrocket", {})
        retail_validation = tuning["datasets"].get("retailrocket", {})
        if (test_dropped := retail_test.get("dropped_target_not_in_candidates")) is not None:
            validation_dropped = retail_validation.get("dropped_target_not_in_candidates")
            if validation_dropped is None:
                validation_dropped = read_json(RETAIL_SUMMARY)["validation"][
                    "dropped_target_not_in_candidates"
                ]
            lines += [
                f"Bước chuẩn bị RetailRocket loại {validation_dropped} người dùng validation và "
                f"{test_dropped} người dùng test do đích nằm ngoài tập ứng viên.", "",
            ]
        if test["adoption"]["missing_comparisons"]:
            missing = ", ".join(test["adoption"]["missing_comparisons"])
            lines += [f"Holm dùng chung bốn phép so sánh. Còn thiếu p thô của `{missing}`. "
                      "Cột Holm ghi khoảng có thể nhận được từ các p thô đã có.", ""]
        verdict = test["adoption"]["recommendation_set_verdict"]
        conclusions = {
            "keep_current": "Kết luận theo protocol là giữ bộ hiện tại.",
            "passes": "Bộ gộp đạt điều kiện thống kê để áp dụng theo protocol.",
            "pending_holm": "Cần kết quả Holm chung để kết luận về bộ gộp.",
            "pending_test": "Cần hoàn tất cả hai tập test để kết luận về bộ gộp.",
            "confirmed_by_validation": "Validation xác nhận lại bộ hiện tại.",
        }
        lines += [conclusions[verdict], ""]
    lines += [
        "## Phạm vi kiểm tra và hạn chế", "",
        "- `search_weight` và `search_limit` giữ nguyên vì cả hai tập thiếu lịch sử tìm kiếm.",
        "- `view_weight` cố định ở 1. `like_weight` không có sự kiện tương ứng. "
        "Mọi điều chỉnh `like_weight` chỉ đến từ quy tắc trung điểm trong protocol.",
        "- Amazon coi mọi lượt đánh giá trong benchmark là `VIEW` và chỉ giữ ba nhóm hàng. "
        "Giá gốc và dữ liệu sản phẩm rời rạc giới hạn phép đo độ giống thông số.",
        "- `doublings_apart` áp dụng cho RAM, dung lượng và giá. Khoảng cách bậc chip "
        "`TIERS_APART` giữ ở 3 theo mã web, ngoài lưới của protocol.",
        "- RetailRocket dùng mọi sự kiện trước cửa sổ, kể cả sự kiện lặp trên cùng item. "
        "Store của web gộp theo tương tác mạnh nhất của mỗi bài. Bộ dữ liệu dùng thuộc tính mới nhất "
        "và vector TF-IDF/SVD chỉ có kênh text, với `text_weight=1` ở cả hai bộ.",
        "- Mỗi người dùng có một đích. Đa dạng là 1 trừ trung bình cosine giữa các bài có vector "
        "trong top 10 của chính bộ hệ số đó. Người dùng cần ít nhất hai bài có vector. "
        "Đổi `text_weight` trên Amazon cũng đổi biểu diễn dùng để đo cosine.",
        "- Hòa điểm xếp hạng giữ thứ tự `newest_first` của web. Các post tĩnh thiếu thời gian "
        "cập nhật dùng ID làm khóa phụ.",
        "", "## Thời gian chạy", "",
    ]
    for name, result in equivalence["datasets"].items():
        checks = result["cases"]
        matches = sum(case["matches"] for case in checks)
        total = sum(case["users"] for case in checks)
        seconds = sum(case["seconds"] for case in checks)
        lines.append(f"- {NAMES[name]} đối chiếu top 10 trùng {matches}/{total} lượt "
                     f"người dùng–bộ hệ số trong {seconds:.1f} giây.")
    for name, result in tuning["datasets"].items():
        lines.append(f"- Validation {NAMES[name]} mất {result['seconds']:.1f} giây.")
    for name, result in test["datasets"].items():
        lines.append(f"- Test {NAMES[name]} và tính thống kê mất {result['seconds']:.1f} giây.")
    lines += [f"- Tổng thời gian tiến trình lần này, tính cả chờ dữ liệu, {elapsed:.1f} giây.", ""]
    write(OUTPUT / "summary.md", "\n".join(lines))


def fmt(value):
    return "—" if value is None else f"{value:.6f}"


def interval(values):
    return "—" if values is None else f"[{fmt(values[0])}, {fmt(values[1])}]"


def metric_cells(metrics):
    return " | ".join(fmt(metrics[metric]) for metric in METRICS)


def main():
    parser = argparse.ArgumentParser(description="Run the locked web recommendation experiment")
    parser.add_argument("--refresh-holm", action="store_true", help="Update Holm without scoring test")
    parser.add_argument("--search-p", type=float, help="Raw Vietnamese search test NDCG@10 p-value")
    parser.add_argument("--photo-p", type=float, help="Raw photo test NDCG@10 p-value")
    args = parser.parse_args()
    for value in (args.search_p, args.photo_p):
        if value is not None and not 0 <= value <= 1:
            parser.error("p-values must be in [0, 1]")

    started = monotonic()
    deadline = started + WAIT_SECONDS
    protocol = read_json(PROTOCOL)
    current = {**RankingConfig.load().recommendation.model_dump(),
               "doublings_apart": interest.DOUBLINGS_APART}
    locked = protocol["current_web_setting"]["recommendation"]
    if any(current[key] != value for key, value in locked.items()):
        raise ValueError("Current web recommendation settings differ from the locked baseline")
    base = {"protocol": PROTOCOL.relative_to(ROOT).as_posix(), "seed": SEED}
    equivalence = load("equivalence.json", {**base, "datasets": {}, "top_k": TOP_K})
    tuning = load("tuning.json", {**base, "datasets": {}, "current": current, "rounds": ROUNDS})
    if tuning["current"] != current or tuning["rounds"] != ROUNDS:
        raise ValueError("Saved tuning differs from the locked baseline or number of rounds")
    tuning["selection_order"] = ["ndcg_at_10", "hr_at_10", "distance_to_web_default", "grid_order"]
    test = load("test.json", {
        **base, "datasets": {}, "bootstraps": BOOTSTRAPS, "sign_flips": SIGN_FLIPS,
        "interval": "paired user percentile bootstrap, 95%",
        "p_value": "two-sided Monte Carlo paired sign flip with plus-one correction",
    })
    previous = {**test.get("adoption", {}).get("family_p_raw", {}), **search_p_values()}
    search_p = previous.get("search") if args.search_p is None else args.search_p
    photo_p = previous.get("photo") if args.photo_p is None else args.photo_p
    if args.refresh_holm:
        if not test["datasets"]:
            parser.error("Holm requires existing test results")
        record_adoption(test, search_p, photo_p, tuning["combined"])
        save("test.json", test)
        report(tuning, test, equivalence, test.get("wall_seconds", 0), [])
        return

    while len(tuning["datasets"]) < len(DATASETS):
        for name, loader in DATASETS.items():
            if name in tuning["datasets"] or not ready(name):
                continue
            dataset = loader("validation")
            log(f"{name} validation input {dataset_info(dataset)}")
            engine = FastRecommender(dataset)
            cases, sample_ids = check_equivalence(engine, check_cases(dataset, current))
            equivalence["datasets"][name] = {
                **dataset_info(dataset), "sample_user_ids": sample_ids, "cases": cases,
            }
            save("equivalence.json", equivalence)
            if not all(case["matches"] == case["users"] for case in cases):
                raise RuntimeError(f"{name} vectorized ranking failed equivalence")
            tuning["datasets"][name] = tune(engine, current, protocol["recommendation"])
            save("tuning.json", tuning)
            engine.content.cache_clear()
            del engine, dataset
        waiting = [name for name in DATASETS if name not in tuning["datasets"]]
        if not waiting:
            break
        pending = [f"Đang chờ dữ liệu {NAMES[name]}." for name in waiting]
        remaining = deadline - monotonic()
        if remaining <= 0:
            missing = {"amazon": AMAZON_VECTORS, "retailrocket": RETAIL_SUMMARY}
            pending = [f"Hết thời hạn chờ tệp `{missing[name].relative_to(ROOT).as_posix()}`."
                       for name in waiting]
            report(tuning, test, equivalence, monotonic() - started, pending)
            raise SystemExit("Required experiment inputs did not arrive within six hours")
        report(tuning, test, equivalence, monotonic() - started, pending)
        log(f"Waiting for inputs: {', '.join(waiting)}")
        sleep(min(POLL_SECONDS, remaining))

    combined = combine(tuning, current)
    if tuning.get("combined", combined) != combined:
        raise RuntimeError("Saved combined settings differ from completed validation")
    tuning["combined"] = combined
    save("tuning.json", tuning)
    amazon_check = equivalence["datasets"]["amazon"]
    if not any(case["settings"] == combined and case["matches"] == case["users"]
               for case in amazon_check["cases"]):
        engine = FastRecommender(load_amazon("validation"))
        cases, _ = check_equivalence(engine, [combined])
        amazon_check["cases"].extend(cases)
        save("equivalence.json", equivalence)
        if cases[0]["matches"] != cases[0]["users"]:
            raise RuntimeError("Amazon combined settings failed equivalence")
        engine.content.cache_clear()
        del engine

    for name, loader in DATASETS.items():
        if name in test["datasets"]:
            overrides = {"text_weight": 1.0} if name == "retailrocket" else {}
            saved = test["datasets"][name]
            if (saved["current_settings"] != {**current, **overrides}
                    or saved["chosen_settings"] != {**combined, **overrides}):
                raise RuntimeError(f"{name} test was already scored under different settings")
            continue
        dataset = loader("test")
        log(f"{name} test input {dataset_info(dataset)}")
        engine = FastRecommender(dataset)
        test["datasets"][name] = evaluate_test(engine, current, combined)
        record_adoption(test, search_p, photo_p, combined)
        test["wall_seconds"] = monotonic() - started
        save("test.json", test)
        engine.content.cache_clear()
        del engine, dataset
    available_p = search_p_values()
    record_adoption(
        test,
        available_p.get("search", search_p) if args.search_p is None else search_p,
        available_p.get("photo", photo_p) if args.photo_p is None else photo_p,
        combined,
    )
    save("test.json", test)
    report(tuning, test, equivalence, test["wall_seconds"], [])


if __name__ == "__main__":
    # Leave capacity for concurrent input-preparation jobs without changing their BLAS settings.
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=min(MAX_BLAS_THREADS, os.cpu_count() or 1), user_api="blas"):
        main()

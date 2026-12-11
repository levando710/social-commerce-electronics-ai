"""Post-hoc check, outside the locked protocol: keep the words-to-image channel at a small weight.

web_coefficients_v1 picked image = 0 on validation. This script reuses the same queries, vectors and metrics to
compare that locked choice with the same setting plus image = 0.25 (and 0.5 for context). It reads the locked
tuning result and writes only to its own folder, so the frozen files of the experiment stay untouched.
"""
import math
from pathlib import Path
from time import perf_counter

import evaluate
from common import ROOT, OUTPUT, read_json, write_json
from fast_rank import PHOTO, TEXT_CHANNELS
from settings import RankingConfig

RESULT = ROOT / "rag/artifacts/evaluation/web_coefficients_v1_posthoc_image"
ALTERNATIVES = (0.25, 0.5)


def locked_current(protocol):
    """The setting the protocol locked as 'current' (ranking.json 1.10.0), independent of today's web files."""
    locked = protocol["current_web_setting"]
    config = RankingConfig.load().model_copy(update={**locked["fusion"], **locked["c1"]})
    return config, (locked["bm25"]["k1"], locked["bm25"]["b"])


def subset_means(rows, keep):
    chosen = [row for row in rows if keep(row)]
    if not chosen:
        return None
    return {"n": len(chosen), "locked": evaluate.aggregate([row["locked"] for row in chosen]),
            "alternative": evaluate.aggregate([row["alternative"] for row in chosen])}


def main():
    started = perf_counter()
    evaluate.current_settings = locked_current
    study = evaluate.Study()
    tuning = read_json(OUTPUT / "tuning.json")
    selected = tuning["chosen"]
    locked = evaluate.configuration(study.current, weights=selected["weights"], k0=selected["k0"],
                                    channel_depth=selected["channel_depth"], **selected["c1"])
    k1, b = selected["bm25"]["k1"], selected["bm25"]["b"]
    colour_ids = {row["id"] for row in study.understood
                  if any(c["name"] == "color" and c["operator"] == "eq" for c in row["constraints"])}

    result = {"note": "Post-hoc analysis outside the locked web_coefficients_v1 protocol. Not part of its Holm family.",
              "locked_setting": {**evaluate.parameters(locked), "bm25": selected["bm25"]},
              "tuning_sha256": evaluate.digest(OUTPUT / "tuning.json"), "comparisons": {}}
    plans = [("validation_vi", "vi", "validation", False), ("search_vi", "vi", "test", False),
             ("search_en", "en", "test", False), ("photo_vi", "vi", "test", True)]
    for weight in ALTERNATIVES:
        alternative = evaluate.configuration(locked, weights={**locked.weights, "image": weight})
        for name, language, part, photos in plans:
            channels = (*TEXT_CHANNELS, PHOTO) if photos else TEXT_CHANNELS
            rows = []
            for index in study.select(language, part, photo_only=photos):
                query = study.query(index)
                row = study.understood[index]
                rows.append({
                    "query_id": row["query_id"], "colour": row["id"] in colour_ids,
                    "locked": evaluate.query_metrics(query, query.rescore(query.fused(k1, b, locked, channels), locked)),
                    "alternative": evaluate.query_metrics(
                        query, query.rescore(query.fused(k1, b, alternative, channels), alternative)),
                })
            paired = [{"chosen": row["alternative"], "current": row["locked"]} for row in rows]
            result["comparisons"][f"image_{weight}:{name}"] = {
                "n": len(rows),
                "locked": evaluate.aggregate([row["locked"] for row in rows]),
                "alternative": evaluate.aggregate([row["alternative"] for row in rows]),
                "difference_alternative_minus_locked": {
                    key: evaluate.paired_inference(paired, key) for key in evaluate.METRICS},
                "colour_queries": subset_means(rows, lambda row: row["colour"]),
                "appearance_queries": subset_means(rows, lambda row: "appearance" in row["query_id"]),
                "per_query": rows,
            }
            print(f"image={weight} {name}: done", flush=True)
    result["seconds"] = perf_counter() - started
    write_json(RESULT / "results.json", result)

    lines = ["# Kênh ảnh theo chữ: phân tích bổ sung", "",
             "Phân tích này nằm ngoài protocol đã khóa của `web_coefficients_v1` và không thuộc họ Holm. "
             "Cấu hình gốc là bộ thắng của thí nghiệm (ảnh theo chữ = 0). Cấu hình thay thế giữ mọi hệ số khác "
             "và chỉ đổi trọng số ảnh theo chữ. Chênh lệch = thay thế − gốc; CI95 bootstrap cặp, p hoán vị dấu hai phía.",
             "", "| Ảnh theo chữ | Tập | Số câu | NDCG@10 gốc | NDCG@10 thay thế | Chênh lệch [CI95] | p | Recall@10 gốc → thay thế |",
             "|---|---|---:|---:|---:|---|---:|---|"]
    for key, item in result["comparisons"].items():
        weight, name = key.split(":")
        d = item["difference_alternative_minus_locked"]["ndcg@10"]
        low, high = d["interval95"]
        lines.append(f"| {weight[6:]} | {name} | {item['n']} | {item['locked']['ndcg@10']:.4f} | "
                     f"{item['alternative']['ndcg@10']:.4f} | {d['delta']:+.4f} [{low:+.4f}, {high:+.4f}] | "
                     f"{d['p_value']:.4f} | {item['locked']['recall@10']:.4f} → {item['alternative']['recall@10']:.4f} |")
    lines += ["", "Câu hỏi có ràng buộc màu và câu hỏi về ngoại hình:", "",
              "| Ảnh theo chữ | Tập | Nhóm | Số câu | NDCG@10 gốc → thay thế | Recall@10 gốc → thay thế |", "|---|---|---|---:|---|---|"]
    for key, item in result["comparisons"].items():
        weight, name = key.split(":")
        for label, group in (("màu", item["colour_queries"]), ("ngoại hình", item["appearance_queries"])):
            if group:
                lines.append(f"| {weight[6:]} | {name} | {label} | {group['n']} | "
                             f"{group['locked']['ndcg@10']:.4f} → {group['alternative']['ndcg@10']:.4f} | "
                             f"{group['locked']['recall@10']:.4f} → {group['alternative']['recall@10']:.4f} |")
    lines += ["", f"Thời gian chạy {result['seconds'] / 60:.1f} phút. Script: "
              "`tools/web_coefficients/search/posthoc_image_weight.py`."]
    (RESULT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print((RESULT / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()

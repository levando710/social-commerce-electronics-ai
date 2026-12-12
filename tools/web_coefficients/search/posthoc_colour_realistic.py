"""Words-to-image weight when listings miss their colour at the rate seen on Cho Tot. Outside the locked protocol.

posthoc_no_colour.py removed the colour from every listing, which is harsher than a real marketplace. Here each
listing loses its colour (colour field and colour words in title and description) with the probability that a Cho Tot
listing of the same category states no colour anywhere. The rates come from the price-model crawl in pricing/data
(phone 12,033 listings, laptop 9,387, headphones 2,745):

    dien-thoai 0.107, laptop 0.736, tai-nghe 0.275

Which listings lose their colour is fixed by a hash of the seed and the listing id, so a rerun gives the same data.

Rule, written down before any run (see RULE below):
1. Candidates for the image weight: 0, 0.25 (in use, ranking 1.12.0), 0.5, 1. Every other coefficient is the
   protocol's locked choice.
2. Choose on the Vietnamese validation queries only: the candidate with the highest mean NDCG@10.
3. Change the weight in use only if that candidate beats 0.25 on validation with the paired CI95 above 0.
   Otherwise 0.25 stays.
4. Then run the test parts once and report them as they come; the test results do not change the choice.
Secondary measure, reported but not used to choose: share of right-colour listings in the top 10 of colour queries,
judged on the listing before its colour was removed.
"""
import hashlib
import os
from time import perf_counter

import numpy as np

import evaluate
from common import DATA, OUTPUT, ROOT, read_rows, write_json
from fast_rank import PHOTO, TEXT_CHANNELS, Catalog, top_indices
from posthoc_image_weight import locked_current
from posthoc_no_colour import text_vectors, without_colour
from search.constraints import SATISFIED, VIOLATED, check_constraint
from understand import INPUTS

RESULT = ROOT / "rag/artifacts/evaluation/web_coefficients_v1_posthoc_colour_realistic"
SEED = 20261212
MISSING_RATE = {"dien-thoai": 0.107, "laptop": 0.736, "tai-nghe": 0.275}
CANDIDATES = ("0", "0.25", "0.5", "1")
IN_USE = "0.25"
TOP = 10
RULE = ("Choose on Vietnamese validation by mean NDCG@10 among image weights 0, 0.25, 0.5, 1. Replace 0.25 only if "
        "the best candidate beats it with paired CI95 above 0; otherwise keep 0.25. Test parts are run once after "
        "the choice and do not change it.")


def loses_colour(post):
    digest = hashlib.sha256(f"{SEED}:{post['postId']}".encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2 ** 64 < MISSING_RATE[post["categorySlug"]]


def realistic_catalogs():
    """Catalogs where a share of listings, per category, has no colour; the rest stay as they were."""
    catalogs, coverage = {}, {}
    for language, basename in zip(("vi", "en"), ("vietnamese", "english")):
        original = list(read_rows(DATA / INPUTS[language][0]))
        stripped = [without_colour(post) for post in original]
        stripped_text = text_vectors(language, stripped)  # cached by posthoc_no_colour.py
        with np.load(DATA / f"{basename}_vectors.npz", allow_pickle=False) as saved:
            vectors = {key: saved[key] for key in ("ids", "post_ids", "image", "image_valid", "text")}
        lost = np.array([loses_colour(post) for post in original])
        posts = [s if gone else o for o, s, gone in zip(original, stripped, lost)]
        vectors["text"] = np.where(lost[:, None], stripped_text, vectors["text"]).astype(np.float32)
        catalogs[language] = Catalog(posts, vectors)
        coverage[language] = {
            category: {"listings": int(sum(p["categorySlug"] == category for p in original)),
                       "colour_removed": int(sum(gone for p, gone in zip(original, lost)
                                                 if p["categorySlug"] == category))}
            for category in MISSING_RATE}
    return catalogs, coverage


def main():
    started = perf_counter()
    evaluate.current_settings = locked_current
    study = evaluate.Study()
    original = dict(study.catalogs)
    realistic, coverage = realistic_catalogs()
    selected = evaluate.read_json(OUTPUT / "tuning.json")["chosen"]
    locked = evaluate.configuration(study.current, weights=selected["weights"], k0=selected["k0"],
                                    channel_depth=selected["channel_depth"], **selected["c1"])
    k1, b = selected["bm25"]["k1"], selected["bm25"]["b"]
    settings = {key: evaluate.configuration(locked, weights={**locked.weights, "image": float(key)})
                for key in CANDIDATES}

    def run(index, config, channels):
        study.catalogs = realistic
        query = study.query(index)
        scores = query.rescore(query.fused(k1, b, config, channels), config)
        row = study.understood[index]
        out = {"metrics": evaluate.query_metrics(query, scores)}
        colour = next((c for c in row["constraints"] if c["name"] == "color" and c["operator"] == "eq"), None)
        if colour is not None:
            posts = original[row["language"]].posts
            states = [check_constraint(posts[int(query.ids[p])], colour)["state"] for p in top_indices(scores, TOP)]
            right, wrong = states.count(SATISFIED), states.count(VIOLATED)
            out["colour"] = {"right": right, "wrong": wrong,
                             "share": right / (right + wrong) if right + wrong else None}
        return out

    def part(language, section, photos):
        channels = (*TEXT_CHANNELS, PHOTO) if photos else TEXT_CHANNELS
        rows = []
        for index in study.select(language, section, photo_only=photos):
            results = {key: run(index, config, channels) for key, config in settings.items()}
            rows.append({"query_id": study.understood[index]["query_id"], **results})
        return summarise(rows)

    def summarise(rows):
        means = {key: evaluate.aggregate([row[key]["metrics"] for row in rows]) for key in CANDIDATES}
        versus = {}
        for reference in ("0", IN_USE):
            versus[reference] = {key: evaluate.paired_inference(
                [{"chosen": row[key]["metrics"], "current": row[reference]["metrics"]} for row in rows], "ndcg@10")
                for key in CANDIDATES if key != reference}
        coloured = [row for row in rows if "colour" in row[CANDIDATES[0]]]
        colour = {"n": len(coloured)}
        if coloured:
            for key in CANDIDATES:
                shares = [row[key]["colour"]["share"] for row in coloured if row[key]["colour"]["share"] is not None]
                colour[key] = {"right_share": float(np.mean(shares)),
                               "right_per_10": float(np.mean([row[key]["colour"]["right"] for row in coloured]))}
            colour["vs_0"] = {key: evaluate.paired_inference(
                [{"chosen": {"share": row[key]["colour"]["share"]}, "current": {"share": row["0"]["colour"]["share"]}}
                 for row in coloured], "share") for key in CANDIDATES if key != "0"}
        return {"n": len(rows), "means": means, "ndcg_vs": versus, "colour": colour, "per_query": rows}

    result = {"note": "Post-hoc analysis outside the locked web_coefficients_v1 protocol. Listings lose their colour "
                      "at the Cho Tot rate of their category.", "rule": RULE, "seed": SEED,
              "missing_rate": MISSING_RATE, "colour_removed": coverage,
              "locked_setting": {**evaluate.parameters(locked), "bm25": selected["bm25"]}}

    # Step 1: validation only, then the choice.
    validation = part("vi", "validation", False)
    best = max(CANDIDATES, key=lambda key: validation["means"][key]["ndcg@10"])
    if best != IN_USE:
        low = validation["ndcg_vs"][IN_USE][best]["interval95"][0]
        chosen = best if low > 0 else IN_USE
    else:
        chosen = IN_USE
    result["validation_vi"] = validation
    result["choice"] = {"best_on_validation": best, "chosen": chosen}
    print(f"validation: best {best}, chosen {chosen}", flush=True)

    # Step 2: test parts, run once.
    for name, language, section, photos in (("search_vi", "vi", "test", False), ("search_en", "en", "test", False),
                                            ("photo_vi", "vi", "test", True)):
        result[name] = part(language, section, photos)
        print(f"{name}: done", flush=True)
    result["seconds"] = perf_counter() - started
    write_json(RESULT / "results.json", result)
    write_summary(result)


def write_summary(result):
    lines = ["# Kênh ảnh theo chữ khi tin thiếu màu theo tỷ lệ thật của Chợ Tốt", "",
             "Phân tích ngoài protocol đã khóa của `web_coefficients_v1`. Mỗi tin bị xóa màu (ô màu và từ chỉ màu trong "
             "tiêu đề, mô tả) với xác suất bằng tỷ lệ tin Chợ Tốt cùng loại không ghi màu ở đâu: điện thoại 10,7%, "
             "laptop 73,6%, tai nghe 27,5%. Các hệ số khác giữ đúng lựa chọn của protocol.", "",
             "**Luật chọn (ghi trước khi chạy):** chọn trên validation tiếng Việt theo NDCG@10 trung bình trong các mức "
             "0; 0,25; 0,5; 1. Chỉ thay mức 0,25 đang dùng khi mức tốt nhất hơn 0,25 với CI95 cặp nằm trên 0. Tập test "
             "chạy một lần sau khi đã chọn và không làm đổi lựa chọn. CI95 bootstrap cặp, p hoán vị dấu hai phía, chưa "
             "hiệu chỉnh.", "",
             "| Ngôn ngữ | Loại | Số tin | Tin bị xóa màu |", "|---|---|---:|---:|"]
    for language, categories in result["colour_removed"].items():
        for category, item in categories.items():
            lines.append(f"| {language} | {category} | {item['listings']} | {item['colour_removed']} "
                         f"({item['colour_removed'] / item['listings']:.1%}) |")
    choice = result["choice"]
    lines += ["", f"**Kết quả chọn:** mức tốt nhất trên validation là {choice['best_on_validation']}; "
                  f"hệ số được chọn: **{choice['chosen']}**.", "",
              "| Tập | Số câu | NDCG@10 mức 0 | 0,25 | 0,5 | 1 | 0,25 − 0 [CI95] | p | 0,5 − 0,25 [CI95] | p | "
              "1 − 0,25 [CI95] | p |", "|---|---:|---:|---:|---:|---:|---|---:|---|---:|---|---:|"]

    def cell(d):
        low, high = d["interval95"]
        return f"{d['delta']:+.4f} [{low:+.4f}, {high:+.4f}] | {d['p_value']:.3f}"

    names = ("validation_vi", "search_vi", "search_en", "photo_vi")
    for name in names:
        item = result[name]
        m = item["means"]
        lines.append(f"| {name} | {item['n']} | " + " | ".join(f"{m[k]['ndcg@10']:.4f}" for k in CANDIDATES) + " | "
                     + " | ".join((cell(item["ndcg_vs"]["0"]["0.25"]), cell(item["ndcg_vs"][IN_USE]["0.5"]),
                                   cell(item["ndcg_vs"][IN_USE]["1"]))) + " |")
    lines += ["", "Tỷ lệ bài đúng màu trong top 10 (chỉ câu hỏi có yêu cầu màu, chấm theo tin gốc):", "",
              "| Tập | Số câu | Mức 0 | 0,25 | 0,5 | 1 | 0,25 − 0 [CI95] | p | Bài đúng màu/10 (0 → 0,25 → 0,5 → 1) |",
              "|---|---:|---:|---:|---:|---:|---|---:|---|"]
    for name in names:
        c = result[name]["colour"]
        if not c["n"]:
            continue
        d = c["vs_0"]["0.25"]
        low, high = d["interval95"]
        lines.append(f"| {name} | {c['n']} | " + " | ".join(f"{c[k]['right_share']:.3f}" for k in CANDIDATES)
                     + f" | {d['delta']:+.3f} [{low:+.3f}, {high:+.3f}] | {d['p_value']:.3f} | "
                     + " → ".join(f"{c[k]['right_per_10']:.2f}" for k in CANDIDATES) + " |")
    lines += ["", f"Thời gian chạy {result['seconds'] / 60:.1f} phút. Script: "
              "`tools/web_coefficients/search/posthoc_colour_realistic.py`."]
    (RESULT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {RESULT / 'summary.md'}")


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    main()

"""Post-hoc check, outside the locked protocol: share of the top 10 in the colour the shopper asked for.

NDCG@10 counts only the one target product, so it cannot see a ranking that brings many listings of the right colour
to the top. This script takes the colour queries, ranks the colour-free listings (see posthoc_no_colour.py) with the
words-to-image weight 0, 0.25 and 0.5, and judges each of the top 10 against the listing's colour before it was
removed. Listings whose original colour was not stated cannot be judged and are reported apart.
"""
import os

import numpy as np

import evaluate
from common import OUTPUT, write_json
from fast_rank import PHOTO, TEXT_CHANNELS, top_indices
from posthoc_image_weight import locked_current
from posthoc_no_colour import ALTERNATIVES, RESULT, colour_free_catalogs
from search.constraints import SATISFIED, VIOLATED, check_constraint

TOP = 10


def main():
    evaluate.current_settings = locked_current
    study = evaluate.Study()
    original = dict(study.catalogs)
    stripped, _ = colour_free_catalogs()
    selected = evaluate.read_json(OUTPUT / "tuning.json")["chosen"]
    locked = evaluate.configuration(study.current, weights=selected["weights"], k0=selected["k0"],
                                    channel_depth=selected["channel_depth"], **selected["c1"])
    k1, b = selected["bm25"]["k1"], selected["bm25"]["b"]
    settings = {"0": locked, **{str(weight): evaluate.configuration(locked, weights={**locked.weights, "image": weight})
                                for weight in ALTERNATIVES}}

    def judged(index, catalogs, config, channels, colour):
        """Per query: listings of the asked colour, of another colour, and of unknown colour in the top 10."""
        study.catalogs = catalogs
        query = study.query(index)
        scores = query.rescore(query.fused(k1, b, config, channels), config)
        posts = original[study.understood[index]["language"]].posts
        states = [check_constraint(posts[int(query.ids[position])], colour)["state"]
                  for position in top_indices(scores, TOP)]
        return {"right": states.count(SATISFIED), "wrong": states.count(VIOLATED),
                "unknown": len(states) - states.count(SATISFIED) - states.count(VIOLATED)}

    plans = [("validation_vi", "vi", "validation", False), ("search_vi", "vi", "test", False),
             ("search_en", "en", "test", False), ("photo_vi", "vi", "test", True)]
    result = {"note": "Post-hoc analysis outside the locked protocol. Colour of each top-10 listing judged on the "
                      "listing before its colour was removed.", "comparisons": {}}
    for name, language, part, photos in plans:
        channels = (*TEXT_CHANNELS, PHOTO) if photos else TEXT_CHANNELS
        rows = []
        for index in study.select(language, part, photo_only=photos):
            row = study.understood[index]
            colour = next((c for c in row["constraints"] if c["name"] == "color" and c["operator"] == "eq"), None)
            if colour is None:
                continue
            entry = {"query_id": row["query_id"], "with_colour_0": judged(index, original, locked, channels, colour)}
            for key, config in settings.items():
                entry[f"no_colour_{key}"] = judged(index, stripped, config, channels, colour)
            rows.append(entry)

        def share(key):
            # Share of the judged listings (right or wrong colour) that have the right colour, per query.
            # A query whose top 10 holds no judged listing has no share and is left out.
            return [row[key]["right"] / (row[key]["right"] + row[key]["wrong"])
                    if row[key]["right"] + row[key]["wrong"] else None for row in rows]

        means = {key: {"right_share": float(np.mean([v for v in share(key) if v is not None])),
                       "right_per_10": float(np.mean([row[key]["right"] for row in rows])),
                       "unknown_per_10": float(np.mean([row[key]["unknown"] for row in rows]))}
                 for key in ("with_colour_0", *(f"no_colour_{k}" for k in settings))}
        base = share("no_colour_0")
        tests = {}
        for weight in map(str, ALTERNATIVES):
            paired = [{"chosen": {"share": value}, "current": {"share": reference}}
                      for value, reference in zip(share(f"no_colour_{weight}"), base)]
            tests[weight] = evaluate.paired_inference(paired, "share")
        result["comparisons"][name] = {"n": len(rows), "means": means, "difference_vs_0": tests, "per_query": rows}
        print(f"{name}: {len(rows)} colour queries", flush=True)
    write_json(RESULT / "colour_match.json", result)

    lines = ["# Tỷ lệ bài đúng màu trong top 10 khi tin đăng không ghi màu", "",
             "Phân tích ngoài protocol. Chỉ xét câu hỏi có yêu cầu màu. Màu của mỗi bài trong top 10 được chấm theo tin "
             "gốc trước khi xóa màu; tỷ lệ đúng màu = bài đúng màu / (bài đúng màu + bài sai màu), bài gốc không ghi màu "
             "không được chấm. Chênh lệch so với mức 0 trên dữ liệu đã xóa màu; CI95 bootstrap cặp, p hoán vị dấu hai "
             "phía, chưa hiệu chỉnh.", "",
             "| Tập | Số câu | Còn màu, mức 0 | Đã xóa màu, mức 0 | Mức 0,25 | Chênh lệch 0,25 [CI95] | p | Mức 0,5 | "
             "Chênh lệch 0,5 [CI95] | p |", "|---|---:|---:|---:|---:|---|---:|---:|---|---:|"]
    for name, item in result["comparisons"].items():
        m = item["means"]
        cells = []
        for weight in map(str, ALTERNATIVES):
            d = item["difference_vs_0"][weight]
            low, high = d["interval95"]
            cells.append(f"{m[f'no_colour_{weight}']['right_share']:.3f} | {d['delta']:+.3f} [{low:+.3f}, {high:+.3f}] | "
                         f"{d['p_value']:.3f}")
        lines.append(f"| {name} | {item['n']} | {m['with_colour_0']['right_share']:.3f} | "
                     f"{m['no_colour_0']['right_share']:.3f} | " + " | ".join(cells) + " |")
    lines += ["", "Số bài đúng màu trung bình trong top 10 (còn màu mức 0 → xóa màu mức 0 → 0,25 → 0,5):", ""]
    for name, item in result["comparisons"].items():
        m = item["means"]
        lines.append(f"- {name}: " + " → ".join(f"{m[key]['right_per_10']:.2f}" for key in
                                                 ("with_colour_0", "no_colour_0", "no_colour_0.25", "no_colour_0.5")))
    lines += ["", "Script: `tools/web_coefficients/search/posthoc_no_colour_match.py`."]
    (RESULT / "colour_match.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print((RESULT / "colour_match.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    main()

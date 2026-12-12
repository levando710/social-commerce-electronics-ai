"""Post-hoc check, outside the locked protocol: listings whose seller wrote no colour.

In the experiment data most listings state their colour, in the colour field or in the text, so the words-to-image
channel was never needed to find a colour. This script removes every colour from the listings (the colour field and
colour words in the title and description), encodes the listing text again, and compares the words-to-image weight
0 (the protocol's choice) with 0.25 (the web's choice) and 0.5. Photos, queries and the protocol's other coefficients
stay as they are. It writes only to its own folder, so the frozen files of the experiment stay untouched.
"""
import os
import re
from time import perf_counter

import numpy as np

import evaluate
from common import DATA, OUTPUT, ROOT, read_rows, write_json
from fast_rank import PHOTO, TEXT_CHANNELS, Catalog
from posthoc_image_weight import locked_current
from understand import INPUTS

RESULT = ROOT / "rag/artifacts/evaluation/web_coefficients_v1_posthoc_no_colour"
ALTERNATIVES = (0.25, 0.5)

VI_COLOUR = (r"xanh(?: (?:lá cây|lá|dương|lam|ngọc|rêu|navy|đen))?|đen|trắng|xám(?: than| đậm| kim loại)?|bạc|đỏ|"
             r"hồng(?! ngoại)|tím|nâu|vàng(?: hồng)?|be|kem")
EN_COLOUR = (r"black|white|gr[ae]y|silver|gold|yellow|red|pink|purple|violet|orange|green|blue|navy|graphite|"
             r"midnight|starlight|rose|beige|brown|teal|bordeaux|onyx")
PATTERNS = (
    # "màu đen", "Màu sắc: xanh dương", "màu cam": the colour word and the word "màu" in front of it.
    re.compile(rf"\bmàu(?: sắc)?\s*[:\-]?\s*(?:{VI_COLOUR}|cam)\b", re.IGNORECASE),
    # A colour word on its own, e.g. "iPhone 14 128GB tím". "cam" alone is left: it also starts "cam kết".
    re.compile(rf"(?<!\w)(?:{VI_COLOUR})(?!\w)", re.IGNORECASE),
    re.compile(rf"\b(?:{EN_COLOUR})\b", re.IGNORECASE),
)


def strip_colour(text):
    if not text:
        return text
    for pattern in PATTERNS:
        text = pattern.sub("", text)
    text = re.sub(r"\(\s*\)|,\s*(?=[,.)])", "", text)
    return re.sub(r"[ \t]+(?=[,.])", "", re.sub(r"[ \t]{2,}", " ", text)).strip(" ,")


def without_colour(post):
    specs = {key: value for key, value in post["specs"].items() if key != "color"}
    return {**post, "specs": specs, "title": strip_colour(post["title"]),
            "description": strip_colour(post.get("description"))}


def has_colour(post):
    text = " ".join(str(post.get(field) or "") for field in ("title", "description"))
    return bool(post["specs"].get("color")) or any(pattern.search(text) for pattern in PATTERNS)


def text_vectors(language, posts):
    """Listing text vectors for the colour-free listings, cached in this analysis' own folder."""
    from search.embeddings import document_text
    from search.encoders import EncoderConfig, LocalEncoder

    path = RESULT / f"{language}_text_vectors.npz"
    ids = [post["postId"] for post in posts]
    if path.exists():
        with np.load(path, allow_pickle=False) as saved:
            if saved["post_ids"].tolist() == ids:
                return saved["text"]
    encoder = LocalEncoder(EncoderConfig.load().models)
    encoder.load()
    vectors = []
    for index, post in enumerate(posts, 1):
        vectors.append(encoder.embed_document(document_text(post)))
        if index % 500 == 0 or index == len(posts):
            print(f"{language}: encoded {index}/{len(posts)} listings", flush=True)
    matrix = np.stack(vectors).astype(np.float32)
    RESULT.mkdir(parents=True, exist_ok=True)
    np.savez(path, post_ids=np.asarray(ids), text=matrix)
    return matrix


def colour_free_catalogs():
    catalogs, coverage = {}, {}
    for language, basename in zip(("vi", "en"), ("vietnamese", "english")):
        original = list(read_rows(DATA / INPUTS[language][0]))
        posts = [without_colour(post) for post in original]
        coverage[language] = {"listings": len(posts),
                              "with_colour_before": sum(has_colour(post) for post in original),
                              "with_colour_after": sum(has_colour(post) for post in posts)}
        with np.load(DATA / f"{basename}_vectors.npz", allow_pickle=False) as saved:
            vectors = {key: saved[key] for key in ("ids", "post_ids", "image", "image_valid")}
        vectors["text"] = text_vectors(language, posts)
        catalogs[language] = Catalog(posts, vectors)
    return catalogs, coverage


def main():
    started = perf_counter()
    evaluate.current_settings = locked_current
    study = evaluate.Study()
    original = dict(study.catalogs)
    stripped, coverage = colour_free_catalogs()
    selected = evaluate.read_json(OUTPUT / "tuning.json")["chosen"]
    locked = evaluate.configuration(study.current, weights=selected["weights"], k0=selected["k0"],
                                    channel_depth=selected["channel_depth"], **selected["c1"])
    k1, b = selected["bm25"]["k1"], selected["bm25"]["b"]
    colour_ids = {row["id"] for row in study.understood
                  if any(c["name"] == "color" and c["operator"] == "eq" for c in row["constraints"])}
    settings = {"0": locked, **{str(weight): evaluate.configuration(locked, weights={**locked.weights, "image": weight})
                                for weight in ALTERNATIVES}}

    def run(index, catalogs, config, channels):
        study.catalogs = catalogs
        query = study.query(index)
        return evaluate.query_metrics(query, query.rescore(query.fused(k1, b, config, channels), config))

    result = {"note": "Post-hoc analysis outside the locked web_coefficients_v1 protocol. Not part of its Holm family. "
                      "Listings have no colour field and no colour words; queries, photos and other coefficients are "
                      "unchanged.",
              "locked_setting": {**evaluate.parameters(locked), "bm25": selected["bm25"]},
              "colour_coverage": coverage, "comparisons": {}}
    plans = [("validation_vi", "vi", "validation", False), ("search_vi", "vi", "test", False),
             ("search_en", "en", "test", False), ("photo_vi", "vi", "test", True)]
    for name, language, part, photos in plans:
        channels = (*TEXT_CHANNELS, PHOTO) if photos else TEXT_CHANNELS
        rows = []
        for index in study.select(language, part, photo_only=photos):
            row = study.understood[index]
            rows.append({"query_id": row["query_id"], "colour": row["id"] in colour_ids,
                         "with_colour_0": run(index, original, locked, channels),
                         **{f"no_colour_{key}": run(index, stripped, config, channels)
                            for key, config in settings.items()}})
        groups = {"all": rows, "colour": [row for row in rows if row["colour"]],
                  "appearance": [row for row in rows if "appearance" in row["query_id"]]}
        item = {}
        for group, chosen in groups.items():
            if not chosen:
                continue
            item[group] = {"n": len(chosen),
                           "means": {key: evaluate.aggregate([row[key] for row in chosen])
                                     for key in ("with_colour_0", *(f"no_colour_{k}" for k in settings))},
                           "difference_vs_0": {
                               weight: {metric: evaluate.paired_inference(
                                   [{"chosen": row[f"no_colour_{weight}"], "current": row["no_colour_0"]}
                                    for row in chosen], metric) for metric in ("ndcg@10", "recall@10")}
                               for weight in map(str, ALTERNATIVES)}}
        item["per_query"] = rows
        result["comparisons"][name] = item
        print(f"{name}: done", flush=True)
    result["seconds"] = perf_counter() - started
    write_json(RESULT / "results.json", result)

    labels = {"all": "tất cả", "colour": "hỏi màu", "appearance": "ngoại hình"}
    lines = ["# Kênh ảnh theo chữ khi tin đăng không ghi màu", "",
             "Phân tích này nằm ngoài protocol đã khóa của `web_coefficients_v1` và không thuộc họ Holm. "
             "Mọi tin đăng bị xóa ô màu và các từ chỉ màu trong tiêu đề, mô tả; vector chữ của tin được mã hóa lại. "
             "Câu hỏi, ảnh và các hệ số khác giữ nguyên. Chênh lệch so với mức 0 trên cùng dữ liệu đã xóa màu; "
             "CI95 bootstrap cặp, p hoán vị dấu hai phía, chưa hiệu chỉnh.", "",
             "| Ngôn ngữ | Tin có màu trước | Tin còn dấu màu sau khi xóa |", "|---|---:|---:|"]
    for language, item in coverage.items():
        lines.append(f"| {language} | {item['with_colour_before']}/{item['listings']} | "
                     f"{item['with_colour_after']}/{item['listings']} |")
    lines += ["", "| Tập | Nhóm | Số câu | NDCG@10 còn màu, mức 0 | Đã xóa màu, mức 0 | Mức 0,25 | Chênh lệch 0,25 [CI95] | p | "
              "Mức 0,5 | Chênh lệch 0,5 [CI95] | p |", "|---|---|---:|---:|---:|---:|---|---:|---:|---|---:|"]
    for name, item in result["comparisons"].items():
        for group in ("all", "colour", "appearance"):
            if group not in item:
                continue
            entry = item[group]
            means = entry["means"]
            cells = []
            for weight in map(str, ALTERNATIVES):
                d = entry["difference_vs_0"][weight]["ndcg@10"]
                low, high = d["interval95"]
                cells.append(f"{means[f'no_colour_{weight}']['ndcg@10']:.4f} | {d['delta']:+.4f} "
                             f"[{low:+.4f}, {high:+.4f}] | {d['p_value']:.3f}")
            lines.append(f"| {name} | {labels[group]} | {entry['n']} | {means['with_colour_0']['ndcg@10']:.4f} | "
                         f"{means['no_colour_0']['ndcg@10']:.4f} | " + " | ".join(cells) + " |")
    lines += ["", f"Thời gian chạy {result['seconds'] / 60:.1f} phút. Script: "
              "`tools/web_coefficients/search/posthoc_no_colour.py`."]
    (RESULT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print((RESULT / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    main()

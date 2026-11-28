"""Appendix tables of the product-group study, computed from saved results only (nothing is trained or re-tuned).

Three things the main report leaves out: spread over seeds with user-level intervals, how validation NDCG@10 moves
with each hyperparameter of the registered grid, and test HR@10 split by how much training data the target item and
the user have.  The last split was chosen after the results were known, so it explains and does not confirm.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from phone_assistant.evaluation.analysis.analyze_group_study import PROTOCOL, load_ranks, per_user
from phone_assistant.recommendation.recsys_data import InteractionData, ROOT

NAMES = {
    "popularity": "Phổ biến", "content_profile": "Hồ sơ nội dung",
    "content_profile_cold": "Hồ sơ nội dung (chỉnh cho sản phẩm mới)", "lightgcn": "LightGCN", "vbpr": "VBPR",
    "bm3": "BM3", "graph_text_only": "Đồ thị, chỉ chữ", "graph_multimodal": "Đồ thị đa phương thức",
    "graph_multimodal_gcl": "Đa phương thức + tương phản", "graph_gated": "C5: cổng theo ngành",
    "graph_shared_gate": "Đối chứng: một cổng chung", "cold_mapping_text_and_image": "C3: ánh xạ chữ + ảnh",
    "cold_mapping_text_only": "C3: chỉ chữ", "cold_mapping_image_only": "C3: chỉ ảnh",
}
SLICES = {"all": "Tất cả", "phone": "Điện thoại", "laptop": "Laptop", "headphones": "Tai nghe",
          "warm": "Đã có tương tác", "cold": "Sản phẩm mới"}
PARAMETERS = (("dim", "Chiều embedding", (16, 32, 64, 128)), ("learning_rate", "Tốc độ học", (0.001, 0.005, 0.01)),
              ("reg", "Hệ số điều chuẩn", (0.00001, 0.0001, 0.001)), ("layers", "Số lớp đồ thị", (1, 2, 3)))
TARGET_BINS = (("0 (sản phẩm mới)", 0, 0), ("1", 1, 1), ("2 đến 4", 2, 4), ("từ 5", 5, None))
HISTORY_BINS = (("đến 5", 0, 5), ("6 đến 10", 6, 10), ("11 đến 20", 11, 20), ("trên 20", 21, None))


def number(value, digits=3):
    """Percent with a decimal comma."""
    return f"{100 * value:.{digits}f}".replace(".", ",")


def plain(value):
    return f"{value:.10f}".rstrip("0").rstrip(".").replace(".", ",")


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|---" * len(header) + "|",
                      *("| " + " | ".join(row) + " |" for row in rows)])


def bins(values, edges):
    """One boolean mask per (label, low, high); high None means no upper limit."""
    return [(label, (values >= low) & (values <= high if high is not None else True)) for label, low, high in edges]


def uncertainty_tables(rows, metric):
    """Mean ± seed standard deviation [95% user bootstrap interval] per method and slice."""
    found = {(row["method"], row["slice"]): row for row in rows if row["metric"] == metric}

    def cell(row):
        return (f"{number(float(row['mean']), 2)} ± {number(float(row['sd_over_seeds']), 2)} "
                f"[{number(float(row['ci95_low']), 2)}; {number(float(row['ci95_high']), 2)}]")

    body = [[label, *(cell(found[method, part]) for part in SLICES)] for method, label in NAMES.items()
            if (method, "all") in found]
    return table(["Phương pháp", *SLICES.values()], body)


def tuning_runs(directory):
    """method -> list of (setting, best validation NDCG@10) from the saved tuning histories."""
    result = {}
    for path in sorted(Path(directory).glob("*/g*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        scores = [entry["validation"]["ndcg@10"] for entry in run["history"] if "validation" in entry]
        result.setdefault(run["method"], []).append((run["setting"], max(scores)))
    return result


def sensitivity(runs, base, parameter, values):
    """Validation score when only ``parameter`` differs from the base setting; None where the grid has no such run."""
    result = []
    for value in values:
        wanted = {**base, parameter: value}
        result.append(next((score for setting, score in runs if setting == wanted), None))
    return result


def sensitivity_tables(runs, base):
    parts = []
    for parameter, title, values in PARAMETERS:
        body = [[NAMES.get(method, method),
                 *("–" if score is None else number(score) for score in sensitivity(found, base, parameter, values))]
                for method, found in runs.items()]
        parts.append(f"**{title}** (các tham số khác giữ ở giá trị gốc)\n\n"
                     + table(["Mô hình", *(plain(value) for value in values)], body))
    return "\n\n".join(parts)


def strata_table(ranks, masks):
    body = [[NAMES[method], *(number(per_user(values, "hr@10")[mask].mean(), 2) for _, mask in masks)]
            for method, values in ranks.items() if method in NAMES]
    return table(["Phương pháp", *(f"{label} ({int(mask.sum()):,} người)".replace(",", ".") for label, mask in masks)],
                 body)


def describe(data, protocol, evaluation, cold_mapping, metrics, output):
    ranks, _ = load_ranks(evaluation, cold_mapping, protocol)
    with Path(metrics).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    target_degree = data.item_degree[data.pairs["test"][:, 1]]
    history = np.bincount(data.pairs["train"][:, 0], minlength=data.n_users)[data.pairs["test"][:, 0]]
    text = f"""# Phụ lục: phân tích bổ sung cho thí nghiệm gợi ý

Sinh tự động từ kết quả đã lưu bằng `describe_group_study`; không huấn luyện lại và không chỉnh tham số. Mọi mô hình học
chạy 5 seed; "phổ biến" và "hồ sơ nội dung" không huấn luyện nên không có độ lệch giữa seed. Mỗi người dùng có một mục
tiêu test nên **Recall@10 bằng HR@10**.

## 1. Trung bình, độ lệch chuẩn giữa seed và khoảng tin cậy 95%

Định dạng: trung bình ± độ lệch chuẩn [khoảng bootstrap trên người dùng], đơn vị %.

### HR@10 (= Recall@10)

{uncertainty_tables(rows, "hr@10")}

### NDCG@10

{uncertainty_tables(rows, "ndcg@10")}

## 2. Độ nhạy tham số

NDCG@10 trên **validation** (đơn vị %), một seed, tại epoch tốt nhất. Cấu hình gốc: chiều 64, 2 lớp, tốc độ học 0,001,
điều chuẩn 0,0001. Mỗi lần chạy chỉ trúng khoảng một trăm người trong top-10, nên chênh lệch nhỏ có thể là nhiễu.

**Lưu ý về BM3:** trong cài đặt, phần phạt điều chuẩn được chia cho số sản phẩm nên quá nhỏ để có tác dụng; ba mức điều
chuẩn cho cùng kết quả, tức BM3 chỉ được thử 10 cấu hình khác nhau thay vì 12. BM3 không là baseline của phép so chính
nào.

{sensitivity_tables(tuning_runs(evaluation / "tune"), protocol["base"])}

## 3. Phân tích theo lượng dữ liệu (phân tích thăm dò)

Các cách chia này được chọn **sau khi đã biết kết quả**, dùng để giải thích, không dùng để kết luận một đề xuất đạt.
Đơn vị: HR@10, %.

### Theo số tương tác huấn luyện của sản phẩm mục tiêu

{strata_table(ranks, bins(target_degree, TARGET_BINS))}

### Theo số tương tác huấn luyện của người dùng

{strata_table(ranks, bins(history, HISTORY_BINS))}
"""
    output = Path(output)
    if output.exists():
        raise FileExistsError("Use a new output file")
    output.write_text(text, encoding="utf-8")
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--split", type=Path, default=ROOT / "data/external/benchmarks/product_groups_v1")
    parser.add_argument("--evaluation", type=Path, default=ROOT / "artifacts/evaluation/group_study_v1")
    parser.add_argument("--cold-mapping", type=Path, default=ROOT / "artifacts/evaluation/group_study_cold_mapping_v1")
    parser.add_argument("--metrics", type=Path,
                        default=ROOT / "artifacts/evaluation/group_study_analysis_v1/metrics.csv")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    describe(InteractionData(args.split), protocol, args.evaluation, args.cold_mapping, args.metrics, args.output)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()

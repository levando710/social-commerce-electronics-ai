"""Vẽ lại Hình 2.3, 2.6 và 2.8 của báo cáo theo cùng kiểu với Hình 2.4, 2.5, 2.7: chữ Times, dấu phẩy thập phân,
tên mô hình tiếng Việt như trong bảng.

Nguồn số liệu:
- Hình 2.3: các bảng kết quả gợi ý trong docs/reports/BAO_CAO_NGHIEN_CUU_GNN_GCL_MULTIMODAL_RAG.md (trung bình và độ
  lệch chuẩn ba seed; cùng nguồn với rag/src/phone_assistant/reporting/figures/generate_result_charts.py).
- Hình 2.6: Recall@10 từng kênh trên 780 câu test của retrieval_study_v1 (mục 2.7.3 của báo cáo).
- Hình 2.8: rag/artifacts/evaluation/group_study_analysis_v1/primary_comparisons.json.

Chạy:  python docs/hinh/bao_cao/chuong2/ve_bieu_do_chuong2.py   (cần matplotlib)
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MultipleLocator  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REPORT = ROOT / "docs/reports/BAO_CAO_NGHIEN_CUU_GNN_GCL_MULTIMODAL_RAG.md"
C5 = ROOT / "rag/artifacts/evaluation/group_study_analysis_v1/primary_comparisons.json"
BLUE, ORANGE, GREY, INK = "#2b6cb0", "#dd6b20", "#a3aebf", "#111111"
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 12, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 100, "savefig.dpi": 200,
                     "axes.grid": True, "grid.color": "#e5e5e5", "axes.axisbelow": True})


def comma(digits):
    return FuncFormatter(lambda value, _: f"{0.0 if abs(value) < 1e-12 else value:.{digits}f}".replace(".", ","))


def save(fig, name):
    fig.savefig(HERE / f"{name}.png", bbox_inches="tight")
    plt.close(fig)
    print(name)


def table_after(caption):
    lines = REPORT.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("**Bảng") and caption in line)
    rows = []
    for line in lines[start + 1:]:
        if line.startswith("|"):
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
        elif rows:
            break
    return {row[0]: row for row in rows[2:]}


# ---- Hình 2.3: HR@10 của các phương pháp gợi ý trên ba bộ dữ liệu ----
MODELS = [("Popularity", "Phổ biến"), ("lightgcn", "LightGCN"), ("vbpr", "VBPR"), ("bm3", "BM3"),
          ("graph_text_only", "Đồ thị chỉ chữ"), ("graph_multimodal", "Đồ thị đa phương thức"),
          ("graph_multimodal_gcl", "Đa phương thức + GCL")]
DATASETS = [("Kết quả gợi ý Electronics trung bình", "Electronics", 0.02),
            ("Kết quả gợi ý trên Amazon Baby_Products", "Baby_Products", 0.02),
            ("Kết quả gợi ý trên MIND-small", "MIND-small", 0.01)]
fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.2), sharey=True, constrained_layout=True)
for ax, (caption, title, step) in zip(axes, DATASETS):
    table = table_after(caption)
    for position, (key, _) in enumerate(MODELS):
        if key not in table:
            ax.text(0.0005, position, "không áp dụng", va="center", fontsize=9, color="#777777")
            continue
        value = float(table[key][1])
        error = float(table[key][2]) if table[key][2] not in ("—", "") else 0.0
        color = GREY if key == "Popularity" else (BLUE if key.startswith("graph") else ORANGE)
        ax.barh(position, value, xerr=error or None, color=color, height=0.62, ecolor=INK, capsize=3)
        ax.text(value + error + step * 0.12, position, f"{value:.4f}".replace(".", ","), va="center", fontsize=9.5)
    ax.set_title(title, fontsize=12)
    ax.xaxis.set_major_locator(MultipleLocator(step))
    ax.xaxis.set_major_formatter(comma(2))
    ax.set_xlim(0, step * 3.6)
    ax.set_xlabel("HR@10")
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(range(len(MODELS)), [name for _, name in MODELS])
axes[0].invert_yaxis()
fig.text(0.0, -0.04, "Thanh sai số: độ lệch chuẩn qua ba seed; Phổ biến không phụ thuộc seed. MIND-small chỉ có chữ "
         "nên không chạy các mô hình dùng ảnh.", fontsize=9.5, color="#444444")
save(fig, "hinh_2_3_goi_y_ba_bo_du_lieu")

# ---- Hình 2.6: Recall@10 của từng kênh truy hồi khi dùng riêng ----
channels = [("BM25", 0.177), ("BM25F", 0.183), ("e5", 0.083), ("MiniLM", 0.041), ("CLIP (ảnh)", 0.033)]
fig, ax = plt.subplots(figsize=(7.5, 3.4))
bars = ax.barh([name for name, _ in channels], [value for _, value in channels],
               color=[BLUE, BLUE, GREY, GREY, GREY], height=0.75)
for bar, (_, value) in zip(bars, channels):
    ax.text(value + 0.002, bar.get_y() + bar.get_height() / 2, f"{value:.3f}".replace(".", ","), va="center",
            fontsize=11)
ax.invert_yaxis()
ax.xaxis.set_major_locator(MultipleLocator(0.05))
ax.xaxis.set_major_formatter(comma(2))
ax.set_xlim(0, 0.21)
ax.set_xlabel("Recall@10 khi dùng riêng từng kênh (780 câu test)")
save(fig, "hinh_2_6_recall_tung_kenh")

# ---- Hình 2.8: chênh lệch NDCG@10 của C5 so với hai baseline ----
rows = [row for row in json.loads(C5.read_text(encoding="utf-8")) if row["proposal"] == "C5_group_modality_gate"]
groups = [("phone", "Điện thoại"), ("laptop", "Laptop"), ("headphones", "Tai nghe")]
fig, ax = plt.subplots(figsize=(7.5, 3.6))
for offset, baseline, color, label in ((-0.12, "graph_multimodal", BLUE, "so với đa phương thức"),
                                       (0.12, "graph_text_only", ORANGE, "so với chỉ chữ")):
    for index, (slice_, _) in enumerate(groups):
        row = next(r for r in rows if r["slice"] == slice_ and r["baseline"] == baseline)
        diff, (low, high) = row["difference"] * 100, (bound * 100 for bound in row["ci95"])
        ax.errorbar(diff, index + offset, xerr=[[diff - low], [high - diff]], fmt="o", color=color, capsize=4,
                    markersize=7, label=label if index == 0 else None)
ax.axvline(0, color=INK, linewidth=1)
ax.set_yticks(range(len(groups)), [name for _, name in groups])
ax.invert_yaxis()
ax.xaxis.set_major_locator(MultipleLocator(0.5))
ax.xaxis.set_major_formatter(comma(1))
ax.set_xlabel("Chênh lệch NDCG@10 của C5 (điểm %), khoảng tin cậy 95%")
ax.legend(loc="lower right", fontsize=10, frameon=False)
save(fig, "hinh_2_8_c5_theo_nganh")

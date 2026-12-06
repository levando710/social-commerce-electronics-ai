"""Vẽ các biểu đồ thực nghiệm cho slide. Số liệu của C1, C2 và định giá lấy từ báo cáo kết quả của nhóm (ghi trong
docs/hinh/README.md); số liệu mô phỏng gợi ý và độ phủ danh mục đọc từ webapp/docs/ket_qua/*.json.

Chạy:  python -X utf8 docs/hinh/ve_hinh_thuc_nghiem.py   (cần matplotlib)
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent.parent / "webapp" / "docs" / "ket_qua"
BLUE, GREEN, ORANGE, GREY, RED = "#2563eb", "#15803d", "#d97706", "#94a3b8", "#dc2626"
plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(HERE / f"{name}.png")
    plt.close(fig)
    print(name)


def label_bars(ax, bars, fmt="{:.3f}", pad=0.01):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + pad, fmt.format(bar.get_height()),
                ha="center", va="bottom", fontsize=11)


# 1. C1: tỷ lệ vị trí thỏa mọi yêu cầu (báo cáo ket_qua_truy_hoi_c1_c2.md)
systems = ["BM25", "Hybrid\nkhông kiểm", "Lọc cứng,\nbỏ bài vi phạm", "Lọc cứng,\nbỏ cả bài chưa rõ", "C1"]
satisfied = [0.403, 0.410, 0.483, 0.530, 0.526]
fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar(systems, satisfied, color=[GREY, GREY, GREY, ORANGE, BLUE])
label_bars(ax, bars)
ax.set_ylabel("Tỷ lệ vị trí top-10 thỏa mọi yêu cầu")
ax.set_ylim(0, 0.65)
ax.set_title("C1 hơn BM25 và hybrid, ngang lọc cứng chặt (200 câu test)")
save(fig, "c1_ty_le_thoa")

# 2. Từng kênh (Recall@10 trên test)
channels = ["BM25", "BM25F", "MiniLM", "e5", "CLIP ảnh"]
recall = [0.177, 0.183, 0.041, 0.083, 0.033]
fig, ax = plt.subplots(figsize=(8, 4.6))
bars = ax.bar(channels, recall, color=[BLUE, BLUE, GREEN, GREEN, ORANGE])
label_bars(ax, bars)
ax.set_ylabel("Recall@10")
ax.set_ylim(0, 0.23)
ax.set_title("Từng kênh đứng riêng (780 câu test, danh mục Amazon tiếng Anh)")
save(fig, "c2_tung_kenh")

# 3. Tiếng Anh và tiếng Việt
labels = ["BM25", "Hybrid\nkhông kiểm", "C1"]
english, vietnamese = [0.177, 0.187, 0.235], [0.096, 0.100, 0.138]
fig, ax = plt.subplots(figsize=(8, 4.6))
width = 0.36
b1 = ax.bar([i - width / 2 for i in range(3)], english, width, label="Tiếng Anh", color=BLUE)
b2 = ax.bar([i + width / 2 for i in range(3)], vietnamese, width, label="Tiếng Việt (viết lại)", color=ORANGE)
label_bars(ax, b1)
label_bars(ax, b2)
ax.set_xticks(range(3), labels)
ax.set_ylabel("Recall@10")
ax.set_ylim(0, 0.29)
ax.legend()
ax.set_title("Điểm tiếng Việt thấp hơn nhiều")
save(fig, "tieng_viet_so_voi_tieng_anh")

# 4. Định giá: sai số giữa của mô hình và mốc trung vị
categories = ["Laptop", "Điện thoại", "Tai nghe"]
model, baseline = [12.5, 12.8, 32.9], [19.1, 12.8, 34.7]
fig, ax = plt.subplots(figsize=(8, 4.6))
b1 = ax.bar([i - width / 2 for i in range(3)], model, width, label="Mô hình được chọn", color=BLUE)
b2 = ax.bar([i + width / 2 for i in range(3)], baseline, width, label="Mốc trung vị máy tương tự", color=GREY)
label_bars(ax, b1, "{:.1f}%", 0.4)
label_bars(ax, b2, "{:.1f}%", 0.4)
ax.set_xticks(range(3), categories)
ax.set_ylabel("Sai số giữa (%)")
ax.set_ylim(0, 40)
ax.legend()
ax.set_title("Gợi ý giá: laptop tốt hơn mốc, điện thoại bằng mốc, tai nghe yếu")
save(fig, "dinh_gia_sai_so")

# 5. Mô phỏng người dùng: gợi ý
simulation = json.loads((RESULTS / "mo_phong_goi_y.json").read_text(encoding="utf-8"))
names = ["random", "popular", "forget off, diversify off", "forget on, diversify off", "forget on, diversify on (web)"]
shown = ["Ngẫu nhiên", "Phổ biến", "Không giảm dần,\nkhông đa dạng", "Giảm dần", "Giảm dần + đa dạng\n(bản trên web)"]
fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
for ax, key, title in ((axes[0], "stable", "Sở thích ổn định"), (axes[1], "drift", "Sở thích đổi giữa chừng")):
    values = [simulation[key][name]["hit"] for name in names]
    errors = [[simulation[key][name]["hit"] - simulation[key][name]["hit_ci"][0] for name in names],
              [simulation[key][name]["hit_ci"][1] - simulation[key][name]["hit"] for name in names]]
    bars = ax.bar(shown, values, yerr=errors, capsize=4, color=[GREY, GREY, ORANGE, BLUE, GREEN])
    label_bars(ax, bars, pad=0.04)
    ax.set_title(title)
    ax.tick_params(axis="x", labelsize=9)
axes[0].set_ylabel("Hit@10 (khoảng tin cậy 95%)")
axes[0].set_ylim(0, 1.12)
fig.suptitle("Mô phỏng 300 người dùng giả lập trên 125 bài của kho demo")
save(fig, "goi_y_mo_phong")

# 6. Độ phủ của danh mục mẫu máy
coverage = json.loads((RESULTS / "danh_muc_phu.json").read_text(encoding="utf-8"))
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
cats = [("dien-thoai", "Điện thoại"), ("laptop", "Laptop"), ("tai-nghe", "Tai nghe")]
shares = [coverage["by_category"][c]["matched"] / coverage["by_category"][c]["total"] * 100 for c, _ in cats]
bars = axes[0].bar([label for _, label in cats], shares, color=[BLUE, GREEN, ORANGE])
for bar, (c, _) in zip(bars, cats):
    matched, total = coverage["by_category"][c]["matched"], coverage["by_category"][c]["total"]
    axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5, f"{matched}/{total}", ha="center")
axes[0].set_ylabel("Bài khớp một mẫu trong danh mục (%)")
axes[0].set_ylim(0, 70)
axes[0].set_title(f"Danh mục {coverage['catalogue_models']} mẫu nhận ra {coverage['matched']}/{coverage['posts']} bài")
fields = [("panelType", "Loại màn hình"), ("refreshHz", "Tần số quét"), ("batteryMah", "Pin (mAh)"),
          ("wiredChargeW", "Công suất sạc"), ("mainCameraMp", "Camera chính"), ("batteryWh", "Pin laptop (Wh)"),
          ("weightKg", "Cân nặng laptop")]
y = range(len(fields))
axes[1].barh([i + 0.2 for i in y], [coverage["specs_before"][f] for f, _ in fields], 0.4, color=GREY, label="Trước (người bán ghi)")
axes[1].barh([i - 0.2 for i in y], [coverage["specs_after"][f] for f, _ in fields], 0.4, color=BLUE, label="Sau (thêm từ danh mục)")
axes[1].set_yticks(list(y), [label for _, label in fields])
axes[1].invert_yaxis()
axes[1].set_xlabel("Số bài có giá trị")
axes[1].legend()
axes[1].set_title("Thông số điền thêm được")
save(fig, "danh_muc_do_phu")

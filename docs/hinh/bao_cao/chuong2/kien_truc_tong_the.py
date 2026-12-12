"""Unified offline/online architecture figure, laid out by hand for an A4 portrait page (writes PNG and SVG).

Solid boxes run on the web platform; dashed grey boxes and arrows exist only in the research part (Chapter 2).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

HERE = Path(__file__).parent
plt.rcParams["font.family"] = "DejaVu Sans"
fig = plt.figure(figsize=(6.5, 8.75), dpi=300)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(-9, 126)
ax.axis("off")

LEFT, RIGHT, WIDTH, HEIGHT = 7, 59, 35, 8.2
boxes = {}


RESEARCH = "#8a8a8a"


def box(name, x, y, text, fill="white", width=WIDTH, height=HEIGHT, research=False):
    ax.add_patch(FancyBboxPatch((x, y), width, height, boxstyle="round,pad=0,rounding_size=0.9", lw=0.8,
                                ec=RESEARCH if research else "#222222", fc="#fafafa" if research else fill,
                                linestyle=(0, (3, 2)) if research else "-", zorder=2))
    ax.text(x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=6.4, zorder=3, linespacing=1.35,
            color="#555555" if research else "black")
    boxes[name] = (x, y, width, height)


def side(name, where):
    x, y, w, h = boxes[name]
    return {"top": (x + w / 2, y + h), "bottom": (x + w / 2, y), "left": (x, y + h / 2), "right": (x + w, y + h / 2)}[where]


def arrow(start, end, label=None, dashed=False, rad=0.0, at=None, color="#333333"):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=7, lw=0.8, color=color,
                                 linestyle=(0, (4, 3)) if dashed else "-", connectionstyle=f"arc3,rad={rad}",
                                 zorder=1))
    if label:
        x, y = at or ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        ax.text(x, y, label, fontsize=5.8, ha="center", va="center", zorder=4,
                bbox={"fc": "white", "ec": "none", "pad": 0.6})


def route(points, label=None, at=None, dashed=False, color="#333333"):
    """A right-angled connector through the given points, with the arrow head on the last segment."""
    xs, ys = zip(*points[:-1])
    ax.plot(xs, ys, color=color, lw=0.8, ls=(0, (4, 3)) if dashed else "-", zorder=1)
    arrow(points[-2], points[-1], dashed=dashed, color=color)
    if label:
        ax.text(*at, label, fontsize=5.8, ha="center", va="center", zorder=4,
                bbox={"fc": "white", "ec": "none", "pad": 0.6})


for x, title in ((1.5, "OFFLINE: chuẩn bị và huấn luyện"), (55.5, "ONLINE: phục vụ một lượt")):
    ax.add_patch(Rectangle((x, 2), 43, 120, fc="#f3f5f7", ec="#777777", lw=0.8, zorder=0))
    ax.text(x + 21.5, 124, title, ha="center", va="center", fontsize=7.8, fontweight="bold")

box("data", LEFT, 111, "Dữ liệu D: chữ $M_i$, ảnh $V_i$,\nthông số $S_i$, trải nghiệm $R_i$")
box("norm", LEFT, 98.5, "Chuẩn hóa văn bản,\ntách thông số")
box("encode", LEFT, 86, "Mã hóa: chữ MiniLM (384 chiều)\nảnh CLIP (512 chiều)")
box("index", LEFT, 73.5, "Chỉ mục BM25 và\nchỉ mục vector chữ, ảnh", "#e6edf5")
box("attrs", LEFT, 54, "Thuộc tính có cấu trúc\n(giá, RAM, bộ nhớ, màu…)", "#e6edf5")
box("graph", LEFT, 39, "Đồ thị dị thể: người dùng, sản phẩm,\nchữ, ảnh, thông số + cạnh $I_u$ (train)", research=True)
box("train", LEFT, 27, "Huấn luyện GNN: BPR + tương phản,\ncổng theo ngành (C5)", research=True)
box("emb", LEFT, 15, "Embedding người dùng và\nsản phẩm (16 đến 128 chiều)", research=True)
box("ridge", LEFT, 3.5, "Ánh xạ ridge: nội dung → embedding\ncho sản phẩm mới (C3)", research=True)

box("query", RIGHT, 111, "Câu hỏi $q_t$, lịch sử $H_t$,\nngười dùng $u$")
box("understand", RIGHT, 97, "Hiểu câu hỏi")
box("retrieve", RIGHT, 73.5, "Ba kênh truy hồi: BM25, vector chữ,\nvector ảnh (100 bài mỗi kênh); nền tảng\nthêm kênh ảnh người hỏi gửi kèm")
box("fuse", RIGHT, 63, "Hợp nhất RRF có trọng số cố định\n(bộ chọn C2 chỉ ở thí nghiệm)", height=7)
box("guard", RIGHT, 50, "Kiểm ràng buộc ba trạng thái\nvà chấm điểm mềm (C1)")
box("evidence", RIGHT, 38.5, "Chọn bằng chứng", height=6.5)
box("answer", RIGHT, 27, "Sinh câu trả lời $A_t$\n(mô hình ngôn ngữ hoặc theo mẫu)", height=7)
box("recommend", RIGHT, 9, "Gợi ý trên bảng tin → $R_u$\n(nền tảng: hồ sơ nội dung từ\nvector chữ và ảnh)", height=9)

for a, b in (("data", "norm"), ("norm", "encode"), ("encode", "index")):
    arrow(side(a, "bottom"), side(b, "top"))
for a, b in (("graph", "train"), ("train", "emb"), ("emb", "ridge")):
    arrow(side(a, "bottom"), side(b, "top"), color=RESEARCH)
route([side("norm", "left"), (4, 102.6), (4, 58.1), side("attrs", "left")])
route([side("index", "left"), (3, 77.6), (3, 44.5), (7, 44.5)], color=RESEARCH)
arrow(side("attrs", "bottom"), side("graph", "top"), color=RESEARCH)

arrow(side("query", "bottom"), side("understand", "top"))
arrow(side("understand", "bottom"), side("retrieve", "top"), "$C_t$, $P_t$")
arrow(side("retrieve", "bottom"), side("fuse", "top"), "$K_t$", at=(80, 71.8))
arrow(side("fuse", "bottom"), side("guard", "top"), "điểm RRF", at=(84, 60.6))
arrow(side("guard", "bottom"), side("evidence", "top"), "$F_t$")
arrow(side("evidence", "bottom"), side("answer", "top"), "$E_t$")

arrow(side("index", "right"), side("retrieve", "left"))
arrow(side("attrs", "right"), (59, 55.5))
arrow(side("emb", "right"), (59, 14.5), "embedding", at=(49.5, 17.4), dashed=True, color=RESEARCH)
arrow(side("ridge", "right"), (59, 11), "sản phẩm mới", at=(49.5, 8.3), dashed=True, color=RESEARCH)
arrow(side("emb", "right"), (59, 52.5), "Co-Guiding\nRecSys → RAG", dashed=True, at=(49.8, 33), color=RESEARCH)
route([(94, 54.1), (96.6, 54.1), (96.6, 13.5), side("recommend", "right")], dashed=True, color=RESEARCH)
ax.text(96.6, 34, "Co-Guiding RAG → RecSys", rotation=90, fontsize=5.8, ha="center", va="center", zorder=4,
        bbox={"fc": "white", "ec": "none", "pad": 0.6})

# Legend: what the platform runs and what stays in the research part.
ax.add_patch(FancyBboxPatch((4, -6.5), 6, 3, boxstyle="round,pad=0,rounding_size=0.5", lw=0.8, ec="#222222",
                            fc="white", zorder=2))
ax.text(11.5, -5, "chạy trên nền tảng (Chương 3)", fontsize=6.2, va="center")
ax.add_patch(FancyBboxPatch((52, -6.5), 6, 3, boxstyle="round,pad=0,rounding_size=0.5", lw=0.8, ec=RESEARCH,
                            fc="#fafafa", linestyle=(0, (3, 2)), zorder=2))
ax.text(59.5, -5, "chỉ trong nghiên cứu (mục 2.6–2.7)", fontsize=6.2, va="center", color="#555555")

for extension in ("png", "svg"):
    fig.savefig(HERE / f"kien_truc_tong_the.{extension}")
print("saved")

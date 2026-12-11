# -*- coding: utf-8 -*-
"""Pipeline chatbox vẽ theo bố cục của nhóm: hàng lập chỉ mục có kho DB, hàng câu hỏi với bốn kênh, hàng kết quả.

Tên thẻ là tên kỹ thuật trong dịch vụ AI; dòng "→" là kiểu dữ liệu thành phần trả về; dòng màu xanh lơ "Store:" là
bảng của kho Store (SQLite) mà thành phần đó đọc hoặc ghi.

Chạy:  python -X utf8 docs/hinh/so_do/ve_chatbox_theo_luong.py     (cần Chrome hoặc Edge để chụp PNG)
Ra: 6a_pipeline_chatbox.svg và .png (đè bản cũ).
"""
from ve_engine import *

W = 2100
T, BD, ST = 24, 19, 18          # cỡ chữ: tiêu đề, mô tả, dòng Store
LT, LB, LS = 30, 25, 24         # cao dòng
CYAN, CYAN_BG = "#0e7490", "#e6f6fa"
INK = "#334155"
parts, pos = [], {}
colors_used = {INK, CYAN, BLUE, TEAL, BROWN, PURPLE, DARK}


def band(y, h, color, title):
    parts.insert(0, f'<rect x="24" y="{y}" width="{W - 48}" height="{h}" rx="16" fill="{BG[color]}"/>')
    parts.append(f'<text x="48" y="{y + 36}" font-size="23" font-weight="bold" fill="{color}">{esc(title)}</text>')


def need(w, title, body, store):
    tl = wrap(title, w - 50, T)
    bl = [x for b in body for x in wrap(b, w - 50, BD)]
    sl = wrap(store, w - 50, ST) if store else []
    return tl, bl, sl, len(tl) * LT + len(bl) * LB + len(sl) * LS + 30


def row(y, specs, min_h=0):
    """specs: (id, x, w, tiêu đề, [mô tả], màu, nét đứt?, dòng Store). Trả về chiều cao hàng."""
    laid = [(s, need(s[2], s[3], s[4], s[7])) for s in specs]
    h = max([min_h] + [n[3] for _, n in laid])
    for (cid, x, w, title, body, color, dashed, store), (tl, bl, sl, _) in laid:
        pos[cid] = (x, y, w, h)
        dash = ' stroke-dasharray="9 6"' if dashed else ""
        parts.append(f'<rect x="{x + 3}" y="{y + 4}" width="{w}" height="{h}" rx="9" fill="#00000014"/>')
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#fff" '
                     f'stroke="{color if dashed else "#dbe1ea"}" stroke-width="{2 if dashed else 1.4}"{dash}/>')
        parts.append(f'<rect x="{x}" y="{y + 10}" width="9" height="{h - 20}" rx="3" fill="{color}"/>')
        total = len(tl) * LT + len(bl) * LB + len(sl) * LS
        ty = y + (h - total) / 2 + 22
        for line in tl:
            parts.append(f'<text x="{x + 28}" y="{ty}" font-size="{T}" font-weight="bold" fill="#111827">{esc(line)}</text>')
            ty += LT
        for line in bl:
            parts.append(f'<text x="{x + 28}" y="{ty - 1}" font-size="{BD}" fill="#475569">{esc(line)}</text>')
            ty += LB
        for line in sl:
            parts.append(f'<text x="{x + 28}" y="{ty - 1}" font-size="{ST}" font-style="italic" fill="{CYAN}">{esc(line)}</text>')
            ty += LS
    return h


def edge(cid, side, f=0.5):
    x, y, w, h = pos[cid]
    return {"l": (x, y + h * f), "r": (x + w, y + h * f), "t": (x + w * f, y), "b": (x + w * f, y + h)}[side]


def arrow(points, color=INK, dashed=False, both=False, head=True):
    path = "M" + " L".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="9 7"' if dashed else ""
    start = f' marker-start="url(#h{color[1:]})"' if both else ""
    parts.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.6"{dash} '
                 f'{f"marker-end=" + chr(34) + "url(#h" + color[1:] + ")" + chr(34) if head else ""}{start}/>')


def label(x, y, text, color=INK, anchor="middle", size=17):
    lines = text.split("\n")
    for i, line in enumerate(lines):
        yy = y - (len(lines) - 1 - i) * (size + 3)
        w = len(line) * size * 0.5 + 12
        x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
        parts.append(f'<rect x="{x0 - 2}" y="{yy - size}" width="{w + 4}" height="{size + 6}" fill="#ffffffe0"/>')
        parts.append(f'<text x="{x}" y="{yy}" font-size="{size}" font-style="italic" fill="{color}" '
                     f'text-anchor="{anchor}">{esc(line)}</text>')


def cylinder(x, y, w, h, title, lines):
    ry = 20
    parts.append(f'<ellipse cx="{x + w / 2}" cy="{y + h - ry}" rx="{w / 2}" ry="{ry}" fill="{CYAN_BG}" stroke="{CYAN}" stroke-width="2.4"/>')
    parts.append(f'<rect x="{x}" y="{y + ry}" width="{w}" height="{h - 2 * ry}" fill="{CYAN_BG}"/>')
    parts.append(f'<line x1="{x}" y1="{y + ry}" x2="{x}" y2="{y + h - ry}" stroke="{CYAN}" stroke-width="2.4"/>')
    parts.append(f'<line x1="{x + w}" y1="{y + ry}" x2="{x + w}" y2="{y + h - ry}" stroke="{CYAN}" stroke-width="2.4"/>')
    parts.append(f'<ellipse cx="{x + w / 2}" cy="{y + ry}" rx="{w / 2}" ry="{ry}" fill="{CYAN_BG}" stroke="{CYAN}" stroke-width="2.4"/>')
    ty = y + ry + 44
    parts.append(f'<text x="{x + w / 2}" y="{ty}" font-size="27" font-weight="bold" fill="{CYAN}" text-anchor="middle">{esc(title)}</text>')
    for line in lines:
        ty += 30
        parts.append(f'<text x="{x + w / 2}" y="{ty}" font-size="{BD}" fill="#155e75" text-anchor="middle">{esc(line)}</text>')


# ------------------------------------------------------------------ tiêu đề
parts.append(f'<text x="24" y="60" font-size="42" font-weight="bold" fill="#0f172a">Pipeline chatbox: từ thao tác của người dùng đến câu trả lời</text>')
parts.append(f'<text x="24" y="100" font-size="22" fill="#475569">Tên thẻ là tên kỹ thuật · dòng “→” là kết quả trả về · '
             f'dòng xanh lơ “Store:” là dữ liệu trong kho Store (SQLite) mà thành phần đọc hoặc ghi</text>')
parts.append(f'<rect x="{W - 430}" y="34" width="20" height="20" fill="#fff" stroke="{SLATE}" stroke-width="2" stroke-dasharray="5 3"/>')
parts.append(f'<text x="{W - 402}" y="51" font-size="18" fill="#111827">Nét đứt = dự phòng hoặc chỉ khi có ảnh</text>')

# ------------------------------------------------------------------ 1. lập chỉ mục
b1 = 124
band_y1 = b1
y = b1 + 56
hs = row(y, [("s1", 60, 360, "Người bán đăng, sửa bài", ["bài đăng: tiêu đề, hãng, mẫu, thông số, ảnh", "bài ẩn, đã bán, nhóm kín: bị xóa khỏi Store"], BLUE, False, None),
             ("s2", 470, 410, "Encoders", ["MiniLM: vector chữ", "CLIP: vector ảnh"], BLUE, False, None)])
y2 = y + hs + 34
hd = row(y2, [("d1", 60, 360, "Quản trị thêm tài liệu hướng dẫn", ["tài liệu hướng dẫn"], BLUE, False, None),
              ("d2", 470, 410, "Tách đoạn", ["chia tài liệu thành các đoạn"], BLUE, False, None)])
arrow([edge("s1", "r"), edge("s2", "l")], BLUE)
arrow([edge("d1", "r"), edge("d2", "l")], BLUE)
cyl_x, cyl_w = 1250, 560
cyl_y, cyl_h = y - 6, (y2 + hd) - y + 12
cylinder(cyl_x, cyl_y, cyl_w, cyl_h, "Store (SQLite)", ["bài đăng · vector chữ · vector ảnh", "tài liệu · đoạn tài liệu",
                                                         "phiên chat · lịch sử tìm · sự kiện · lượt LLM"])
sy, dy = edge("s2", "r")[1], edge("d2", "r")[1]
arrow([edge("s2", "r"), (cyl_x, sy)], CYAN)
label((edge("s2", "r")[0] + cyl_x) / 2, sy - 10, "ghi bài đăng, vector", CYAN)
arrow([edge("d2", "r"), (cyl_x, dy)], CYAN)
label((edge("d2", "r")[0] + cyl_x) / 2, dy - 10, "ghi tài liệu, đoạn", CYAN)
band1_end = y2 + hd + 30
band(band_y1, band1_end - band_y1, BLUE, "LẬP CHỈ MỤC · chạy riêng, trước khi có câu hỏi")

# ------------------------------------------------------------------ 2. người mua hỏi
b2 = band1_end + 26
y = b2 + 56
hb = row(y, [
    ("b1", 60, 230, "Người mua hỏi", ["câu hỏi, có thể kèm ảnh"], TEAL, False, None),
    ("b2", 326, 260, "Small talk", ["chào hỏi, cảm ơn → trả câu cố định (khi không kèm ảnh)"], TEAL, False, None),
    ("ld", 622, 340, "Nạp bài đăng và vector", ["đọc một lần từ Store, dùng cho các bước sau"], TEAL, False,
     "Store: đọc bài đăng, vector"),
    ("b3", 998, 430, "LLM Understanding", ["→ Understanding: điều kiện, nhu cầu, ý định, cụm tìm", "mã kiểm lại kết quả; lỗi thì dùng luật"], TEAL, False,
     "Store: đọc phiên, đếm lượt LLM"),
    ("b4", 1464, 300, "Intent router", ["guide (có tài liệu phù hợp) hoặc search"], TEAL, False, None)])
for a_, b_ in (("b1", "b2"), ("b2", "ld"), ("ld", "b3"), ("b3", "b4")):
    arrow([edge(a_, "r"), edge(b_, "l")], TEAL)
# kho -> Nạp bài đăng và vector
ldx = edge("ld", "t")[0]
cyl_mid = cyl_y + cyl_h / 2
arrow([(cyl_x + cyl_w / 2, cyl_y + cyl_h), (cyl_x + cyl_w / 2, y - 24), (ldx, y - 24), (ldx, y)], CYAN, dashed=True)
label(1180, y - 30, "đọc bài đăng, vector", CYAN)
rowb_bottom = y + hb
y6 = rowb_bottom + 70
h6 = row(y6, [
    ("b5", 700, 520, "Session context", ["gộp điều kiện với các lượt trước, câu hỏi ngắn nối với câu tìm trước", "bài khác loại hàng bị loại"], TEAL, False, "Store: ghi phiên"),
    ("b6", 1380, 550, "Knowledge passages (BM25)", ["tìm đoạn tài liệu; LLM diễn giải kèm nguồn, hoặc trích nguyên đoạn"], TEAL, False,
     "Store: đọc tài liệu, đoạn; đếm lượt LLM")])
mid = rowb_bottom + 35
sx, gx = edge("b4", "b", 0.25)[0], edge("b4", "b", 0.75)[0]
arrow([(sx, rowb_bottom), (sx, mid), (edge("b5", "t")[0], mid), edge("b5", "t")], TEAL)
label(1250, mid + 24, "search", TEAL)
arrow([(gx, rowb_bottom), (gx, y6)], TEAL)
label(gx + 12, rowb_bottom + 50, "guide", TEAL, "start")
bus = y6 + h6 + 46
chy = bus + 48
xs = [60, 520, 980, 1440]
chw = 400
hc = row(chy, [
    ("c1", xs[0], chw, "BM25Retriever", ["khớp từ khóa; trọng số 1"], BROWN, False, None),
    ("c2", xs[1], chw, "VectorRetriever · text", ["MiniLM, vector chữ; trọng số 1"], BROWN, False, None),
    ("c3", xs[2], chw, "VectorRetriever · image", ["CLIP, chữ tìm ảnh; trọng số 0,5"], BROWN, False, None),
    ("c4", xs[3], chw, "VectorRetriever · photo", ["CLIP, ảnh người mua gửi; trọng số 1"], BROWN, True, None)])
bx = edge("b5", "b")[0]
arrow([(bx, y6 + h6), (bx, bus)], TEAL, head=False)
arrow([(xs[0] + chw * 0.5, bus), (xs[3] + chw * 0.5, bus)], TEAL, head=False)
label(bx + 14, bus - 14, "cụm tìm, ảnh", TEAL, "start")
for x in xs:
    arrow([(x + chw * 0.5, bus), (x + chw * 0.5, chy)], TEAL)
out = chy + hc + 44
band2_end = out + 30
band(b2, band2_end - b2, TEAL, "KHI NGƯỜI MUA HỎI · hiểu câu hỏi, bốn kênh truy hồi")

# ------------------------------------------------------------------ 3. xếp hạng và trả lời
b3 = band2_end + 26
y = b3 + 56
w4 = 420
r1 = row(y, [
    ("l1", 60, w4, "Danh sách 4 kênh", ["mỗi kênh một thứ hạng"], PURPLE, False, None),
    ("l2", 60 + (w4 + 60), w4, "RRF Fusion", ["gộp thứ hạng của các kênh"], PURPLE, False, None),
    ("l3", 60 + 2 * (w4 + 60), w4, "C1 Constraint Scoring", ["chấm từng điều kiện cho mọi bài đúng loại hàng: thỏa, chưa rõ, vi phạm", "thông số thiếu lấy từ danh mục mẫu máy"],
     PURPLE, False, None),
    ("l4", 60 + 3 * (w4 + 60), w4, "Cảnh báo thông số", ["→ results: 10 bài kèm bằng chứng và cảnh báo"], PURPLE, False,
     "Store: ghi lịch sử tìm")])
for a, b in (("l1", "l2"), ("l2", "l3"), ("l3", "l4")):
    arrow([edge(a, "r"), edge(b, "l")], PURPLE)
# kênh → danh sách 4 kênh
ox = xs[0] + chw * 0.88
arrow([(xs[3] + chw * 0.88, chy + hc), (xs[3] + chw * 0.88, out), (edge("l1", "t", 0.8)[0], out), edge("l1", "t", 0.8)], BROWN)
for x in xs[:3]:
    arrow([(x + chw * 0.88, chy + hc), (x + chw * 0.88, out)], BROWN)
y2 = y + r1 + 56
w5 = 345
xs5 = [60 + i * (w5 + 40) for i in range(5)]
r2 = row(y2, [
    ("a1", xs5[0], w5, "Chuẩn bị bằng chứng", ["bài đã chọn và kết quả từng điều kiện"], DARK, False, None),
    ("a2", xs5[1], w5, "LLM Generate", ["viết câu trả lời → answer"], DARK, False, "Store: đếm lượt LLM"),
    ("a3", xs5[2], w5, "Answer validation", ["chỉ nhắc bài đang hiện, không đường dẫn"], DARK, False, None),
    ("a4", xs5[3], w5, "Câu trả lời mẫu", ["khi không có LLM, LLM lỗi hoặc kiểm không đạt"], DARK, True, None),
    ("ui", xs5[4], w5, "Khung chat", ["thẻ bài hiện trước, câu trả lời hiện sau"], PINK, False, None)])
mid = edge("l4", "b")[1] + (y2 - edge("l4", "b")[1]) / 2
arrow([edge("l4", "b"), (edge("l4", "b")[0], mid), (edge("a1", "t")[0], mid), edge("a1", "t")], PURPLE)
label((edge("l4", "b")[0] + edge("a1", "t")[0]) / 2, mid - 6, "results", PURPLE)
arrow([edge("a1", "r"), edge("a2", "l")], DARK)
arrow([edge("a2", "r"), edge("a3", "l")], DARK)
arrow([edge("a3", "r"), edge("a4", "l")], DARK, dashed=True)
arrow([edge("a4", "r"), edge("ui", "l")], DARK, dashed=True)
ub = y2 + r2 + 30
arrow([edge("a3", "b", 0.3), (edge("a3", "b", 0.3)[0], ub), (edge("ui", "b", 0.3)[0], ub), edge("ui", "b", 0.3)], DARK)
label((edge("a3", "b", 0.3)[0] + edge("ui", "b", 0.3)[0]) / 2, ub - 6, "answer", DARK)
band3_end = ub + 30
band(b3, band3_end - b3, PURPLE, "XẾP HẠNG VÀ TRẢ LỜI")


# hai nhánh trả lời ngay (không tìm bài) đi theo lề phải xuống Khung chat
rail_x = 1990
yk = pos["b6"][1] + pos["b6"][3] / 2
ys = rowb_bottom + 12
uy = pos["ui"][1] + pos["ui"][3] / 2
arrow([edge("b6", "r"), (rail_x, yk), (rail_x, uy), edge("ui", "r")], TEAL)
parts.append(f'<path d="M{edge("b2", "b")[0]},{rowb_bottom} L{edge("b2", "b")[0]},{ys} L{rail_x},{ys} L{rail_x},{yk}" '
             f'fill="none" stroke="{TEAL}" stroke-width="2.6" stroke-dasharray="9 7"/>')
label(700, ys + 22, "chào hỏi: trả câu cố định, kết thúc", TEAL)

H = int(band3_end + 24)
markers = "".join(f'<marker id="h{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" '
                  f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in colors_used)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">'
       f'<defs>{markers}</defs><rect width="{W}" height="{H}" fill="#fff"/>' + "".join(parts) + "</svg>")
(OUT / "6a_pipeline_chatbox.svg").write_text(svg, encoding="utf-8")
to_png("6a_pipeline_chatbox", W, H)
print("xong 6a_pipeline_chatbox", W, H)

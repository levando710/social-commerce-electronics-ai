# -*- coding: utf-8 -*-
"""Vẽ sơ đồ "Pipeline tổng thể" của phần AI theo mã hiện tại (webapp/ai-service), rồi chụp thành PNG.

Chạy:  python -X utf8 docs/so_do/ve_pipeline_tong_the.py
Nét đứt là phần chưa có trong mã hoặc mới ở mức thử nghiệm.
"""
import textwrap
from html import escape
from pathlib import Path

import shutil
import subprocess
import tempfile

OUT = Path(__file__).resolve().parent


def to_png(name, width, height):
    exe = next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if Path(p).exists()),
               shutil.which("chrome") or shutil.which("msedge"))
    if not exe:
        print("Không thấy Chrome/Edge, chỉ có file SVG.")
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--user-data-dir={profile}", f"--window-size={width},{height}",
                        f"--screenshot={OUT / (name + '.png')}", (OUT / f"{name}.svg").as_uri()],
                       check=True, capture_output=True, timeout=90)
W, H = 2400, 1430
FONT = "Segoe UI, Arial, sans-serif"

OFFLINE, LOAD, RAG, REC, PRICE, OUTC, NEW = ("#b45309", "#1d4ed8", "#0f766e", "#6d28d9", "#be185d", "#111827",
                                              "#c2410c")
STORE = "#334155"
parts = []


def esc(s):
    return escape(s, quote=False)


def add(s):
    parts.append(s)


def wrap(text, width_px, size):
    chars = max(8, int(width_px / (size * 0.5)))
    lines = []
    for piece in text.split("\n"):
        lines += textwrap.wrap(piece, chars, break_long_words=False) or [""]
    return lines


def lane(y, h, label, color, bg):
    add(f'<rect x="34" y="{y}" width="130" height="{h}" rx="14" fill="{color}"/>')
    cx, cy = 99, y + h / 2
    add(f'<text x="{cx}" y="{cy}" font-size="22" font-weight="bold" fill="#fff" text-anchor="middle" '
        f'transform="rotate(-90 {cx} {cy})" letter-spacing="1">{esc(label)}</text>')
    add(f'<rect x="186" y="{y}" width="2038" height="{h}" rx="14" fill="{bg}"/>')


def panel(x, y, w, h, title, color, bg):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{bg}"/>')
    add(f'<text x="{x + 22}" y="{y + 36}" font-size="23" font-weight="bold" fill="{color}">{esc(title)}</text>')


def card(x, y, w, h, color, title, body="", dashed=False, size=16):
    dash = ' stroke-dasharray="9 6"' if dashed else ""
    add(f'<rect x="{x + 3}" y="{y + 4}" width="{w}" height="{h}" rx="9" fill="#00000014"/>')
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#fff" stroke="{color if dashed else "#dbe1ea"}" '
        f'stroke-width="{2 if dashed else 1.4}"{dash}/>')
    add(f'<rect x="{x}" y="{y + 10}" width="9" height="{h - 20}" rx="3" fill="{color}"/>')
    title_lines = wrap(title, w - 52, 21)
    body_lines = wrap(body, w - 52, size) if body else []
    total = len(title_lines) * 26 + len(body_lines) * 21
    top = y + (h - total) / 2 + 19
    for line in title_lines:
        add(f'<text x="{x + 28}" y="{top}" font-size="20" font-weight="bold" fill="#111827">{esc(line)}</text>')
        top += 26
    for line in body_lines:
        add(f'<text x="{x + 28}" y="{top - 2}" font-size="{size}" fill="#475569">{esc(line)}</text>')
        top += 21


def line(points, color="#334155", dashed=False, width=2.6, head=True):
    path = "M" + " L".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="9 7"' if dashed else ""
    marker = f' marker-end="url(#h{color[1:]})"' if head else ""
    add(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}"{dash}{marker}/>')


def note(x, y, content, color="#475569", anchor="middle", italic=True, size=16):
    style = ' font-style="italic"' if italic else ""
    add(f'<rect x="{x - len(content) * 4.3 - 6 if anchor == "middle" else x - 6}" y="{y - 16}" '
        f'width="{len(content) * 8.6 + 12}" height="22" fill="#ffffffd9"/>')
    add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{style}>{esc(content)}</text>')


# ---------------------------------------------------------------- tiêu đề, chú thích
add('<text x="34" y="62" font-size="45" font-weight="bold" fill="#0f172a">Pipeline tổng thể: Multi-RAG + Hệ gợi ý + Giá</text>')
add('<text x="34" y="104" font-size="23" fill="#475569">TechSwap AI Service  ·  từ chuẩn bị offline trên Kaggle '
    'đến câu trả lời trên web  ·  khớp mã ai-service 1.10.0</text>')
legend_x = 1260
for label, color, dashed in (("Offline", OFFLINE, False), ("Nạp dữ liệu", LOAD, False), ("Multi-RAG", RAG, False),
                             ("Gợi ý", REC, False), ("Giá, cảnh báo", PRICE, False), ("Chưa làm", NEW, True)):
    add(f'<rect x="{legend_x}" y="30" width="22" height="22" fill="{color}"/>')
    add(f'<text x="{legend_x + 32}" y="48" font-size="19" fill="#111827">{esc(label)}</text>')
    legend_x += 38 + len(label) * 11 + 24
add('<text x="1260" y="92" font-size="17" font-style="italic" fill="#475569">nét đứt = chưa có trong mã hoặc mới '
    'ở mức thử nghiệm</text>')

# ---------------------------------------------------------------- 1. OFFLINE
lane(134, 166, "① OFFLINE", OFFLINE, "#fff6e5")
xs = [210 + i * 338 for i in range(6)]
card(xs[0], 156, 300, 122, OFFLINE, "Dataset", "bài đăng mẫu và dữ liệu nghiên cứu")
card(xs[1], 156, 300, 122, OFFLINE, "Build features", "văn bản · ảnh (rag/features)")
card(xs[2], 156, 300, 122, OFFLINE, "Encoders", "MiniLM (chữ) · CLIP (ảnh), cấu hình encoders.json")
card(xs[3], 156, 300, 122, OFFLINE, "price_model", "mô hình giá CatBoost hoặc trung vị theo loại hàng")
for i in range(2):
    line([(xs[i] + 300, 217), (xs[i + 1], 217)], OFFLINE)

# ---------------------------------------------------------------- 2. NẠP DỮ LIỆU
lane(326, 206, "② NẠP DỮ LIỆU", LOAD, "#e8eefc")
lx = [210 + i * 500 for i in range(4)]
card(lx[0], 370, 440, 118, LOAD, "Web TechSwap", "Spring Boot: bài đăng · tài liệu hướng dẫn · sự kiện người dùng")
card(lx[1], 370, 440, 118, LOAD, "API nội bộ /v1", "PUT posts, documents · POST events, searches, chat")
card(lx[2], 370, 440, 118, LOAD, "Lập chỉ mục", "vector chữ (MiniLM) · vector ảnh (CLIP) · dòng thông số ghép vào chữ")
card(lx[3], 370, 440, 118, STORE, "Kho nội bộ · store.py (SQLite)", "bài + thông số · vector · sự kiện · lịch sử tìm · đoạn tài liệu · ràng buộc chat")
for i in range(3):
    line([(lx[i] + 440, 429), (lx[i + 1], 429)], LOAD)
line([(1036, 278), (1036, 340), (1430, 340), (1430, 370)], OFFLINE)
note(1230, 330, "cấu hình encoder", OFFLINE)

# ---------------------------------------------------------------- 3. SERVING
lane(558, 616, "③ SERVING", RAG, "#fff")
add('<rect x="186" y="558" width="2038" height="616" rx="14" fill="#fff"/>')
panel(186, 558, 1236, 616, "Multi-RAG · tìm kiếm và trợ lý chat   (search/ · assistant/)", RAG, "#e4f5f1")
ax = [210, 508, 806, 1104]
card(ax[0], 606, 270, 106, RAG, "Câu hỏi", "chữ + ảnh người dùng gửi")
card(ax[1], 606, 270, 106, RAG, "Hiểu câu hỏi", "LLM đọc trước, mã kiểm lại; luật dự phòng; 58 nhu cầu")
card(ax[2], 606, 270, 106, RAG, "Định tuyến", "chào hỏi · hướng dẫn · tìm hàng · giữ điều kiện theo phiên", size=15)
card(ax[3], 606, 270, 106, RAG, "Tài liệu hướng dẫn", "BM25 trên đoạn tài liệu")
for i in range(3):
    line([(ax[i] + 270, 659), (ax[i + 1], 659)], RAG)
add(f'<text x="1090" y="758" font-size="16" font-weight="bold" fill="{RAG}" text-anchor="middle">4 kênh song song · retrieval</text>')
chx = [345, 643, 941, 1239]
line([(941, 712), (941, 732), (345, 732)], RAG, head=False)
line([(941, 732), (1239, 732)], RAG, head=False)
for c in chx:
    line([(c, 732), (c, 770)], RAG)
card(ax[0], 772, 270, 90, RAG, "BM25", "từ khóa, có dòng thông số")
card(ax[1], 772, 270, 90, RAG, "Vector chữ", "MiniLM, trọng số 1")
card(ax[2], 772, 270, 90, RAG, "Vector ảnh", "CLIP từ câu chữ, trọng số 0,5")
card(ax[3], 772, 270, 90, RAG, "Ảnh người dùng", "CLIP, ảnh gửi vào chat, trọng số 1")
for c in chx:
    line([(c, 862), (c, 884)], RAG, head=False)
line([(345, 884), (1239, 884)], RAG, head=False)
line([(490, 884), (490, 906)], RAG)
card(210, 908, 340, 84, RAG, "Hợp nhất RRF · ranking.py", "Σ trọng số / (60 + hạng)")
card(580, 908, 480, 84, RAG, "Chấm điểm C1 · ranking.py", "RRF + 0,2·thỏa − 0,1·chưa rõ − 0,8·vi phạm", size=15)
card(1090, 908, 280, 84, STORE, "Danh mục mẫu máy", "189 mẫu, có nguồn · catalog.py", size=15)
line([(550, 950), (580, 950)], RAG)
line([(1090, 950), (1060, 950)], STORE)
card(210, 1020, 1160, 54, RAG, "Ứng viên + bằng chứng (top-N)", "thông số người bán thiếu thì lấy từ danh mục 189 mẫu máy, có nguồn", size=15)
line([(820, 992), (820, 1020)], RAG)
card(810, 1092, 560, 68, RAG, "Tạo câu trả lời · llm.py", "mô hình ngôn ngữ viết từ kết quả đã xếp", size=15)
card(210, 1092, 560, 68, RAG, "Kiểm tra câu trả lời · answers.py", "chỉ trích bài đang hiện, không đường dẫn; lỗi thì dùng câu mẫu", size=14)
line([(1090, 1074), (1090, 1092)], RAG)
line([(810, 1126), (770, 1126)], RAG)
line([(1374, 659), (1398, 659), (1398, 1047), (1370, 1047)], RAG, dashed=True)
# Kho -> kênh tìm
line([(1740, 488), (1740, 544), (1434, 544), (1434, 817), (1374, 817)], STORE)
note(1590, 536, "đọc vector · bài · tài liệu", STORE)

# gợi ý
panel(1446, 558, 778, 360, "Hệ gợi ý   (recommend/)", REC, "#efeafd")
rx = 1470
card(rx, 602, 730, 64, REC, "Sự kiện hành vi", "xem · thích · lưu · nhắn tin, và điều kiện các lần tìm gần đây", size=15)
card(rx, 678, 730, 64, REC, "Hồ sơ sở thích dài hạn · interest.py", "trọng số từng tín hiệu, giảm dần theo thời gian", size=15)
card(rx, 754, 730, 64, REC, "Chấm điểm ứng viên · recommender.py", "nội dung (chữ + ảnh) · loại hàng · cấu hình–giá", size=15)
card(rx, 830, 730, 64, REC, "Đa dạng hóa · lý do + cơ sở", "mỗi gợi ý kèm lý do", size=15)
for yy in (666, 742, 818):
    line([(1835, yy), (1835, yy + 12)], REC)
line([(2100, 488), (2100, 602)], STORE)
note(2092, 548, "đọc sự kiện", STORE, anchor="end")

# giá, cảnh báo
panel(1446, 934, 778, 240, "Giá và cảnh báo tin đăng   (listing/)", PRICE, "#fdeaf2")
card(1470, 982, 350, 160, PRICE, "Gợi ý giá", "rút đặc trưng tin đăng, rồi CatBoost hoặc trung vị: giá và khoảng giá", size=14)
card(1850, 982, 350, 160, PRICE, "Cảnh báo tin đăng", "luật viết tay: pin, giá lệch, thiếu thông tin", size=15)

# ---------------------------------------------------------------- 4. ĐẦU RA
lane(1200, 194, "④ ĐẦU RA", OUTC, "#eef0f4")
card(210, 1224, 460, 148, OUTC, "Khung chat AI", "câu trả lời kèm bài phù hợp, bằng chứng, trạng thái ràng buộc")
card(700, 1224, 460, 148, OUTC, "Mục “Gợi ý cho bạn”", "bảng tin: bài gợi ý kèm lý do")
card(1190, 1224, 460, 148, OUTC, "Form đăng bài", "giá gợi ý, khoảng giá, cảnh báo")
card(1690, 1224, 510, 148, NEW, "Chưa làm: hợp nhất", "gộp ứng viên của search và recommend, LLM xếp lại tối đa 3 bài (hướng G-CRS giai đoạn 3)", dashed=True, size=15)
line([(440, 1160), (440, 1224)], RAG)
line([(1470, 862), (1434, 862), (1434, 1186), (930, 1186), (930, 1224)], REC)
note(1180, 1180, "sở thích + ứng viên gợi ý", REC)
line([(1650, 1142), (1650, 1224)], PRICE)
add(f'<text x="1676" y="1198" font-size="15" font-style="italic" fill="{PRICE}">giá + cảnh báo</text>')
line([(1420, 1372), (1420, 1396), (2308, 1396), (2308, 429), (2150, 429)], "#94a3b8", dashed=True)
add('<text x="2340" y="900" font-size="17" font-style="italic" fill="#64748b" text-anchor="middle" '
    'transform="rotate(90 2340 900)">vòng phản hồi: xem · thích · lưu · nhắn · tìm  →  POST /v1/events, /v1/searches  →  kho</text>')

# ---------------------------------------------------------------- xuất
markers = "".join(
    f'<marker id="h{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" '
    f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
    for c in (OFFLINE, LOAD, RAG, REC, PRICE, STORE, "#94a3b8", "#334155"))
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="{FONT}"><defs>{markers}</defs><rect width="{W}" height="{H}" fill="#fff"/>'
       + "".join(parts) + "</svg>")
(OUT / "6_pipeline_tong_the.svg").write_text(svg, encoding="utf-8")
to_png("6_pipeline_tong_the", W, H)
print("xong")

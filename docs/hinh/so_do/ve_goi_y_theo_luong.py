# -*- coding: utf-8 -*-
"""Pipeline gợi ý vẽ theo luồng: gợi ý bài cho người mua (content-based) và gợi ý giá cho người bán.
Không vẽ phần huấn luyện mô hình giá. Chạy:  python -X utf8 docs/hinh/so_do/ve_goi_y_theo_luong.py
Ra: 6b_pipeline_goi_y.svg và .png (đè bản cũ)."""
from ve_luong import *

parts.append('<text x="24" y="60" font-size="42" font-weight="bold" fill="#0f172a">Pipeline gợi ý: gợi ý bài và gợi ý giá</text>')
parts.append('<text x="24" y="100" font-size="22" fill="#475569">Từ thao tác của người dùng đến kết quả · '
             'dòng xanh lơ “Store:” là dữ liệu trong kho Store (SQLite) mà thành phần đọc hoặc ghi</text>')

# ------------------------------------------------------------------ gợi ý bài
A = 124
y = A + 56
h1 = row(y, [("a1", 60, 560, "Người mua mở chi tiết bài, thích, lưu, nhắn người bán", ["mỗi thao tác là một sự kiện"], BLUE, False, None)])
y2 = y + h1 + 34
h2 = row(y2, [("a2", 60, 560, "Người mua tìm kiếm", ["bằng trợ lý hoặc trang tìm"], BLUE, False, None)])
cyl_x, cyl_w = 1250, 560
cyl_y, cyl_h = y - 6, (y2 + h2) - y + 12
cylinder(cyl_x, cyl_y, cyl_w, cyl_h, "Store (SQLite)", ["sự kiện · lịch sử tìm", "bài đăng · vector chữ · vector ảnh"])
for cid, text in (("a1", "ghi sự kiện"), ("a2", "ghi lịch sử tìm")):
    ay = edge(cid, "r")[1]
    arrow([edge(cid, "r"), (cyl_x, ay)], CYAN)
    label((edge(cid, "r")[0] + cyl_x) / 2, ay - 10, text, CYAN)

y3 = y2 + h2 + 60
h3 = row(y3, [
    ("a3", 60, 470, "Người mua mở bảng tin (feed)", ["tải trang đầu; backend giữ kết quả gợi ý 60 giây"], BLUE, False, None),
    ("a4", 620, 600, "Nạp dữ liệu", ["sự kiện và lịch sử tìm của người này, mọi bài đăng và vector"], BLUE, False,
     "Store: đọc sự kiện, lịch sử tìm, bài đăng, vector")])
arrow([edge("a3", "r"), edge("a4", "l")], BLUE)
mid_y = edge("a4", "r")[1]
arrow([(cyl_x + cyl_w / 2, cyl_y + cyl_h), (cyl_x + cyl_w / 2, mid_y), edge("a4", "r")], CYAN, dashed=True)
label(cyl_x + cyl_w / 2 + 14, cyl_y + cyl_h + 34, "đọc một lần", CYAN, "start")

y4 = y3 + h3 + 56
w4 = 420
x4 = [60 + i * (w4 + 60) for i in range(4)]
h4 = row(y4, [
    ("p1", x4[0], w4, "Trọng số hành vi", ["xem 1 · thích 2 · lưu 3 · nhắn 4; giảm dần, nửa sau 20 sự kiện mới hơn"], PURPLE, False, None),
    ("p2", x4[1], w4, "Hồ sơ sở thích", ["tổng có trọng số vector nội dung của các bài đã quan tâm (MiniLM chữ, CLIP ảnh)"], PURPLE, False, None),
    ("p3", x4[2], w4, "Chấm điểm nội dung", ["độ giống nội dung giữa hồ sơ và bài chưa xem (không tính bài của mình), cộng điểm loại hàng, cấu hình, giá, lần tìm"],
     BROWN, False, None),
    ("p4", x4[3], w4, "Đa dạng hóa (MMR)", ["bài quá giống bài đã chọn bị đẩy xuống"], BROWN, False, None)])
mid = edge("a4", "b")[1] + (y4 - edge("a4", "b")[1]) / 2
arrow([edge("a4", "b"), (edge("a4", "b")[0], mid), (edge("p1", "t")[0], mid), edge("p1", "t")], BLUE)
for a, b in (("p1", "p2"), ("p2", "p3"), ("p3", "p4")):
    arrow([edge(a, "r"), edge(b, "l")], PURPLE if a == "p1" else BROWN)

y5 = y4 + h4 + 56
h5 = row(y5, [
    ("o1", x4[0], w4, "Mỗi mẫu máy một bài", ["mỗi mẫu máy một bài trước, các bài cùng mẫu xếp sau"], BROWN, False, None),
    ("o2", x4[1], w4, "Trộn vào bảng tin", ["bỏ bài đã lưu, đã thích, quá 30 ngày; mỗi trang 10 bài: 4 theo thời gian, 6 gợi ý"], DARK, False, None),
    ("o3", x4[2], w4, "Bảng tin", ["bài gợi ý có nhãn “Gợi ý cho bạn” và lý do"], DARK, False, None)])
mid = edge("p4", "b")[1] + (y5 - edge("p4", "b")[1]) / 2
arrow([edge("p4", "b"), (edge("p4", "b")[0], mid), (edge("o1", "t")[0], mid), edge("o1", "t")], BROWN)
arrow([edge("o1", "r"), edge("o2", "l")], DARK)
arrow([edge("o2", "r"), edge("o3", "l")], DARK)
# ghi chú về tính chất content-based
nx, nw = 60, 1940
note_lines = ["Content-based: gợi ý dựa trên nội dung bài đăng và hành vi của chính người dùng",
              "Không dùng hành vi của người khác; bài mới đăng có nội dung là được gợi ý ngay",
              "Người chưa có lịch sử, khách chưa đăng nhập hoặc AI lỗi: bảng tin chỉ hiện bài theo thời gian"]
y6 = y5 + h5 + 40
nh = 130
parts.append(f'<rect x="{nx}" y="{y6}" width="{nw}" height="{nh}" rx="9" fill="#fffbeb" stroke="#b45309" stroke-width="2" stroke-dasharray="9 6"/>')
ty = y6 + (nh - (len(note_lines) * 30)) / 2 + 22
for i, line in enumerate(note_lines):
    parts.append(f'<text x="{nx + 24}" y="{ty}" font-size="{T if i == 0 else BD}" font-weight="{"bold" if i == 0 else "normal"}" '
                 f'fill="{"#92400e" if i == 0 else "#78350f"}">{esc(line)}</text>')
    ty += 30 if i else 34
bandA_end = y6 + nh + 30
band(A, bandA_end - A, PURPLE, "GỢI Ý BÀI · cho người mua")

# ------------------------------------------------------------------ gợi ý giá
B = bandA_end + 26
y = B + 56
wb = 380
xb = [60, 480, 900, 1320]
hb1 = row(y, [
    ("g1", xb[0], wb, "Người bán điền form, bấm “Gợi ý giá”", ["loại hàng, hãng, mẫu, tình trạng, thông số"], PINK, False, None),
    ("g2", xb[1], wb, "Trích đặc trưng", ["từ form và mô tả"], PINK, False, None),
    ("g3", xb[2], wb, "Kiểm đủ thông tin", ["không nhận ra dòng máy, thiếu hãng hoặc thông số chính thì chưa đưa giá"], PINK, False, None),
    ("g4", xb[3], wb, "Mô hình giá", ["laptop, tai nghe: CatBoost; điện thoại: trung vị các máy tương tự"], PINK, False, None)])
for a, b in (("g1", "g2"), ("g2", "g3"), ("g3", "g4")):
    arrow([edge(a, "r"), edge(b, "l")], PINK)
mx, mw = 1770, 280
cylinder(mx, y - 4, mw, hb1 + 8, "Mô hình giá", ["đã huấn luyện sẵn"])
arrow([(mx, y + hb1 / 2), edge("g4", "r")], CYAN, dashed=True)
label((mx + edge("g4", "r")[0]) / 2, y + hb1 / 2 - 10, "nạp", CYAN)
y2 = y + hb1 + 56
hb2 = row(y2, [
    ("g5", xb[2], wb, "Báo thiếu thông tin", ["chỉ ra cần điền gì, chưa đưa giá"], PINK, True, None),
    ("g6", xb[3], wb, "Ô gợi ý giá trên form", ["→ giá, khoảng giá, sai số, số tin cùng dòng, cảnh báo; chỉ để tham khảo"], DARK, False, None)])
arrow([edge("g3", "b"), edge("g5", "t")], PINK, dashed=True)
label(edge("g3", "b")[0] + 14, y + hb1 + 36, "thiếu", PINK, "start")
arrow([edge("g4", "b"), edge("g6", "t")], PINK)
label(edge("g4", "b")[0] + 14, y + hb1 + 36, "đủ", PINK, "start")
bandB_end = y2 + hb2 + 30
band(B, bandB_end - B, PINK, "GỢI Ý GIÁ · cho người bán · không qua Store")

finish("6b_pipeline_goi_y", bandB_end)

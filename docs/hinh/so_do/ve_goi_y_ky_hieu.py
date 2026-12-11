# -*- coding: utf-8 -*-
"""Pipeline gợi ý, bản đơn giản: gợi ý bài (content-based) và gợi ý giá, không có phần huấn luyện.
Chạy:  python -X utf8 docs/hinh/so_do/ve_goi_y_ky_hieu.py     Ra: 6b_pipeline_goi_y_ky_hieu.svg và .png"""
import ve_ky_hieu as k
from ve_ky_hieu import row, edge, arrow, label, cylinder, band, legend, finish, parts, pos, INK, ACC, GREY

W = 2100
k.reset()
parts.append('<text x="24" y="58" font-size="40" font-weight="bold" fill="#0f172a">Pipeline gợi ý</text>')
parts.append(f'<text x="24" y="96" font-size="21" fill="{GREY}">Gợi ý bài cho người mua và gợi ý giá cho người bán · tên thẻ là tên kỹ thuật</text>')
legend(W)

# ------------------------------------------------------------ gợi ý bài
A = 124
y = A + 56
h1 = row(y, [("a1", "actor", 60, 640, "Người mua mở chi tiết bài, thích, lưu, nhắn người bán", ["mỗi thao tác là một sự kiện"], False, None)])
y2 = y + h1 + 34
h2 = row(y2, [("a2", "actor", 60, 640, "Người mua tìm kiếm", ["bằng trợ lý hoặc trang tìm"], False, None)])
cx, cw = 1250, 560
cy, ch = y - 6, (y2 + h2) - y + 12
cylinder(cx, cy, cw, ch, "Store (SQLite)", ["sự kiện · lịch sử tìm", "bài đăng · vector chữ · vector ảnh"])
for cid, text in (("a1", "ghi sự kiện"), ("a2", "ghi lịch sử tìm")):
    ay = edge(cid, "r")[1]
    arrow([edge(cid, "r"), (cx, ay)], ACC)
    label((edge(cid, "r")[0] + cx) / 2, ay - 10, text, ACC)

y3 = y2 + h2 + 70
h3 = row(y3, [
    ("a3", "actor", 60, 560, "Người mua mở bảng tin (feed)", ["tải trang đầu; backend giữ kết quả gợi ý 60 giây"], False, None),
    ("a4", "proc", 690, 640, "Nạp dữ liệu", ["sự kiện và lịch sử tìm của người này, mọi bài đăng và vector"], False,
     "Store: đọc sự kiện, lịch sử tìm, bài đăng, vector")])
arrow([edge("a3", "r"), edge("a4", "l")])
mid_y = edge("a4", "r")[1]
arrow([(cx + cw / 2, cy + ch), (cx + cw / 2, mid_y), edge("a4", "r")], ACC, dashed=True)
label(cx + cw / 2 + 14, cy + ch + 34, "đọc một lần", ACC, "start")

y4 = y3 + h3 + 60
w4 = 420
x4 = [60 + i * (w4 + 60) for i in range(4)]
h4 = row(y4, [
    ("p1", "proc", x4[0], w4, "Trọng số hành vi", ["xem 1 · thích 2 · lưu 3 · nhắn 4; giảm dần, nửa sau 20 sự kiện mới hơn"], False, None),
    ("p2", "proc", x4[1], w4, "Hồ sơ sở thích", ["tổng có trọng số vector nội dung của các bài đã quan tâm (MiniLM chữ, CLIP ảnh)"], False, None),
    ("p3", "proc", x4[2], w4, "Chấm điểm nội dung", ["độ giống nội dung giữa hồ sơ và bài chưa xem (không tính bài của mình), cộng điểm loại hàng, cấu hình, giá, lần tìm"], False, None),
    ("p4", "proc", x4[3], w4, "Đa dạng hóa (MMR)", ["bài quá giống bài đã chọn bị đẩy xuống"], False, None)])
mid = edge("a4", "b")[1] + (y4 - edge("a4", "b")[1]) / 2
arrow([edge("a4", "b"), (edge("a4", "b")[0], mid), (edge("p1", "t")[0], mid), edge("p1", "t")])
for a, b in (("p1", "p2"), ("p2", "p3"), ("p3", "p4")):
    arrow([edge(a, "r"), edge(b, "l")])

y5 = y4 + h4 + 60
h5 = row(y5, [
    ("o1", "proc", x4[0], w4, "Mỗi mẫu máy một bài", ["mỗi mẫu máy một bài trước, các bài cùng mẫu xếp sau"], False, None),
    ("o2", "proc", x4[1], w4, "Trộn vào bảng tin", ["bỏ bài đã lưu, đã thích, quá 30 ngày; mỗi trang 10 bài: 4 theo thời gian, 6 gợi ý"], False, None),
    ("o3", "ui", x4[2], w4, "Bảng tin", ["bài gợi ý có nhãn “Gợi ý cho bạn” và lý do"], False, None)])
mid = edge("p4", "b")[1] + (y5 - edge("p4", "b")[1]) / 2
arrow([edge("p4", "b"), (edge("p4", "b")[0], mid), (edge("o1", "t")[0], mid), edge("o1", "t")])
arrow([edge("o1", "r"), edge("o2", "l")])
arrow([edge("o2", "r"), edge("o3", "l")])

# ghi chú tính chất content-based
note = ["Content-based: gợi ý dựa trên nội dung bài đăng và hành vi của chính người dùng",
        "Không dùng hành vi của người khác; bài mới đăng có nội dung là được gợi ý ngay",
        "Người chưa có lịch sử, khách chưa đăng nhập hoặc AI lỗi: bảng tin chỉ hiện bài theo thời gian"]
y6 = y5 + h5 + 40
nh = 124
parts.append(f'<rect x="60" y="{y6}" width="1940" height="{nh}" rx="6" fill="#fff" stroke="#9ca3af" stroke-width="1.6"/>')
ty = y6 + 36
for i, line in enumerate(note):
    parts.append(f'<text x="84" y="{ty}" font-size="{22 if i == 0 else 18}" font-weight="{"bold" if i == 0 else "normal"}" '
                 f'fill="{"#111827" if i == 0 else GREY}">{line}</text>')
    ty += 32 if i == 0 else 28
A_end = y6 + nh + 30
band(W, A, A_end - A, "GỢI Ý BÀI · cho người mua")

# ------------------------------------------------------------ gợi ý giá
B = A_end + 26
y = B + 56
hb1 = row(y, [
    ("g1", "actor", 60, 420, "Người bán điền form, bấm “Gợi ý giá”", ["loại hàng, hãng, mẫu, tình trạng, thông số"], False, None),
    ("g2", "proc", 540, 260, "Trích đặc trưng", ["từ form và mô tả"], False, None),
    ("g3", "decision", 860, 360, "Đủ thông tin?", ["có nhận ra dòng máy, hãng, thông số chính"], False, None, 170),
    ("g4", "model", 1280, 420, "Mô hình giá", ["laptop, tai nghe: CatBoost", "điện thoại: trung vị các máy tương tự"], False, None)])
for a, b in (("g1", "g2"), ("g2", "g3"), ("g3", "g4")):
    arrow([edge(a, "r"), edge(b, "l")])
label((edge("g3", "r")[0] + edge("g4", "l")[0]) / 2, edge("g3", "r")[1] - 9, "đủ", INK)
mx, mw = 1790, 250
cylinder(mx, y - 8, mw, hb1 + 16, "Tệp mô hình", ["giá, đã huấn luyện sẵn"])
arrow([(mx, y + hb1 / 2), edge("g4", "r")], ACC, dashed=True)
label((mx + edge("g4", "r")[0]) / 2, y + hb1 / 2 - 10, "nạp", ACC)
y2 = y + hb1 + 50
hb2 = row(y2, [
    ("g5", "data", 860, 360, "Báo thiếu thông tin", ["chỉ ra cần điền gì, chưa đưa giá"], True, None),
    ("g6", "data", 1280, 420, "Gợi ý giá", ["giá, khoảng giá, sai số, số tin cùng dòng, cảnh báo"], False, None),
    ("ui", "ui", 1760, 280, "Form đăng bài", ["hiện ở ô gợi ý giá, chỉ để tham khảo"], False, None)])
arrow([edge("g3", "b"), edge("g5", "t")], dashed=True)
label(edge("g3", "b")[0] + 12, y2 - 14, "thiếu", INK, "start")
arrow([edge("g4", "b"), edge("g6", "t")])
arrow([edge("g6", "r"), edge("ui", "l")])
ub = y2 + hb2 + 28
arrow([edge("g5", "b", 0.3), (edge("g5", "b", 0.3)[0], ub), (edge("ui", "b", 0.3)[0], ub), edge("ui", "b", 0.3)], dashed=True)
B_end = ub + 30
band(W, B, B_end - B, "GỢI Ý GIÁ · cho người bán · không qua Store")

finish("6b_pipeline_goi_y_ky_hieu", W, int(B_end + 24))

# -*- coding: utf-8 -*-
"""Pipeline chatbox, bản đơn giản: một màu, mỗi loại thành phần một hình (xem ve_ky_hieu.py).
Chạy:  python -X utf8 docs/hinh/so_do/ve_chatbox_ky_hieu.py     Ra: 6a_pipeline_chatbox_ky_hieu.svg và .png"""
import ve_ky_hieu as k
from ve_ky_hieu import row, edge, arrow, label, cylinder, band, legend, finish, parts, pos, INK, ACC, GREY

W = 2100
k.reset()
parts.append(f'<text x="24" y="58" font-size="40" font-weight="bold" fill="#0f172a">Pipeline chatbox</text>')
parts.append(f'<text x="24" y="96" font-size="21" fill="{GREY}">Từ thao tác của người dùng đến câu trả lời · tên thẻ là tên kỹ thuật</text>')
legend(W)

# ------------------------------------------------------------ 1. lập chỉ mục
B1 = 124
y = B1 + 56
hs = row(y, [("s1", "actor", 60, 420, "Người bán đăng, sửa bài", ["bài ẩn, đã bán, nhóm kín: xóa khỏi Store"], False, None),
             ("s2", "model", 560, 380, "Encoders", ["MiniLM: 1 vector chữ", "CLIP: 1 vector mỗi ảnh, tối đa 4 ảnh"], False, None)])
y2 = y + hs + 34
hd = row(y2, [("d1", "actor", 60, 420, "Quản trị thêm tài liệu hướng dẫn", [], False, None),
              ("d2", "proc", 560, 380, "Tách đoạn", ["chia tài liệu thành các đoạn"], False, None)])
arrow([edge("s1", "r"), edge("s2", "l")])
arrow([edge("d1", "r"), edge("d2", "l")])
cx, cw = 1250, 560
cy, ch = y - 6, (y2 + hd) - y + 12
cylinder(cx, cy, cw, ch, "Store (SQLite)", ["bài đăng · vector chữ · vector ảnh", "tài liệu · đoạn tài liệu",
                                            "phiên chat · lịch sử tìm · sự kiện · lượt LLM"])
for cid, text in (("s2", "ghi bài đăng, vector"), ("d2", "ghi tài liệu, đoạn")):
    ay = edge(cid, "r")[1]
    arrow([edge(cid, "r"), (cx, ay)], ACC)
    label((edge(cid, "r")[0] + cx) / 2, ay - 10, text, ACC)
B1_end = y2 + hd + 30
band(W, B1, B1_end - B1, "LẬP CHỈ MỤC · chạy riêng, trước khi có câu hỏi")

# ------------------------------------------------------------ 2. người mua hỏi
B2 = B1_end + 26
y = B2 + 56
hb = row(y, [
    ("b1", "actor", 60, 300, "Người mua hỏi", ["câu hỏi, có thể kèm ảnh"], False, None),
    ("b2", "decision", 415, 280, "Small talk?", ["chào hỏi, cảm ơn"], False, None, 150),
    ("ld", "proc", 765, 340, "Nạp bài đăng và vector", ["đọc một lần từ Store, dùng cho các bước sau"], False, "Store: đọc bài đăng, vector"),
    ("b3", "model", 1160, 420, "LLM Understanding", ["mã kiểm lại kết quả; lỗi thì dùng luật"], False, "Store: đọc phiên, đếm lượt LLM"),
    ("un", "data", 1635, 380, "Understanding", ["điều kiện, nhu cầu, ý định, cụm tìm"], False, None)])
for a, b in (("b1", "b2"), ("ld", "b3"), ("b3", "un")):
    arrow([edge(a, "r"), edge(b, "l")])
arrow([edge("b2", "r"), edge("ld", "l")])
label((edge("b2", "r")[0] + edge("ld", "l")[0]) / 2, edge("b2", "r")[1] - 9, "không", INK)
ldx = edge("ld", "t")[0]
arrow([(cx + cw / 2, cy + ch), (cx + cw / 2, y - 22), (ldx, y - 22), (ldx, pos["ld"][1])], ACC, dashed=True)
label(1180, y - 28, "đọc bài đăng, vector", ACC)
rowb_bottom = y + hb
y6 = rowb_bottom + 80
h6 = row(y6, [
    ("b5", "proc", 1040, 520, "Session context", ["gộp điều kiện với các lượt trước; câu hỏi ngắn nối với câu tìm trước",
                                                   "bài khác loại hàng bị loại"], False, "Store: ghi phiên"),
    ("b4", "decision", 1675, 300, "Intent router", ["guide hay search?"], False, None, 150)])
arrow([edge("un", "b"), edge("b4", "t")])
arrow([edge("b4", "l"), edge("b5", "r")])
label((edge("b4", "l")[0] + edge("b5", "r")[0]) / 2, edge("b5", "r")[1] - 9, "search", INK)
bus = y6 + max(h6, 150) + 70
chy = bus + 44
xs, chw = [60, 440, 820, 1200], 360
hc = row(chy, [
    ("c1", "proc", xs[0], chw, "BM25Retriever", ["khớp từ khóa; trọng số 2"], False, None),
    ("c2", "model", xs[1], chw, "VectorRetriever · text", ["MiniLM, vector chữ; trọng số 0,25"], False, None),
    ("c3", "model", xs[2], chw, "VectorRetriever · image", ["CLIP, chữ tìm ảnh; trọng số 0,25"], False, None),
    ("c4", "model", xs[3], chw, "VectorRetriever · photo", ["CLIP, ảnh người mua gửi; trọng số 4"], True, None),
    ("b6", "proc", 1640, 380, "Knowledge passages (BM25)", ["tìm đoạn tài liệu; LLM diễn giải kèm nguồn, hoặc trích nguyên đoạn"], False,
     "Store: đọc tài liệu, đoạn; đếm lượt LLM")])
bx = edge("b5", "b")[0]
arrow([(bx, pos["b5"][1] + pos["b5"][3]), (bx, bus)], head=False)
arrow([(xs[0] + chw / 2, bus), (xs[3] + chw / 2, bus)], head=False)
label(bx + 12, bus - 14, "cụm tìm, ảnh", INK, "start")
for x in xs:
    arrow([(x + chw / 2, bus), (x + chw / 2, pos["c1"][1] if x == xs[0] else pos["c" + str(xs.index(x) + 1)][1])])
arrow([edge("b4", "b"), edge("b6", "t")])
label(edge("b4", "b")[0] + 12, edge("b4", "b")[1] + 60, "guide", INK, "start")
out = chy + hc + 44
B2_end = out + 30
band(W, B2, B2_end - B2, "KHI NGƯỜI MUA HỎI · hiểu câu hỏi, bốn kênh truy hồi")

# ------------------------------------------------------------ 3. xếp hạng và trả lời
B3 = B2_end + 26
y = B3 + 56
r1 = row(y, [
    ("l1", "data", 60, 360, "Danh sách 4 kênh", ["mỗi kênh một thứ hạng"], False, None),
    ("l2", "proc", 460, 250, "RRF Fusion", ["gộp thứ hạng của các kênh"], False, None),
    ("l3", "proc", 760, 430, "C1 Constraint Scoring", ["chấm từng điều kiện cho mọi bài đúng loại hàng: thỏa, chưa rõ, vi phạm",
                                                         "thông số thiếu lấy từ danh mục mẫu máy"], False, None),
    ("l4", "proc", 1240, 270, "Cảnh báo thông số", ["thêm cảnh báo cho từng bài"], False, None),
    ("rs", "data", 1560, 340, "results", ["10 bài kèm bằng chứng và cảnh báo"], False, "Store: ghi lịch sử tìm")])
for a, b in (("l1", "l2"), ("l2", "l3"), ("l3", "l4"), ("l4", "rs")):
    arrow([edge(a, "r"), edge(b, "l")])
# kênh -> danh sách 4 kênh
l1x = 350
for i, x in enumerate(xs):
    arrow([(x + chw / 2, pos["c" + str(i + 1)][1] + pos["c" + str(i + 1)][3]), (x + chw / 2, out)], head=False)
arrow([(xs[3] + chw / 2, out), (xs[0] + chw / 2, out)], head=False)
arrow([(l1x, out), (l1x, pos["l1"][1])])
y2 = y + r1 + 60
r2 = row(y2, [
    ("a1", "proc", 60, 280, "Chuẩn bị bằng chứng", ["bài đã chọn và kết quả từng điều kiện"], False, None),
    ("a2", "model", 400, 280, "LLM Generate", ["viết câu trả lời"], False, "Store: đếm lượt LLM"),
    ("a3", "decision", 740, 380, "Answer validation", ["kiểm câu trả lời"], False, None, 150),
    ("a4", "proc", 1240, 290, "Câu trả lời mẫu", ["khi không có LLM, LLM lỗi hoặc kiểm không đạt"], True, None),
    ("ui", "ui", 1610, 340, "Khung chat", ["thẻ bài hiện trước, câu trả lời hiện sau"], False, None)])
mid = edge("rs", "b")[1] + (y2 - edge("rs", "b")[1]) / 2 - 10
arrow([edge("rs", "b"), (edge("rs", "b")[0], mid), (edge("a1", "t")[0], mid), edge("a1", "t")])
arrow([edge("a1", "r"), edge("a2", "l")])
arrow([edge("a2", "r"), edge("a3", "l")])
arrow([edge("a3", "r"), edge("a4", "l")], dashed=True)
label((edge("a3", "r")[0] + edge("a4", "l")[0]) / 2, edge("a3", "r")[1] - 9, "không đạt", INK)
arrow([edge("a4", "r"), edge("ui", "l")], dashed=True)
ub = y2 + r2 + 50
a3b = edge("a3", "b")
arrow([a3b, (a3b[0], ub), (edge("ui", "b", 0.3)[0], ub), edge("ui", "b", 0.3)])
label((a3b[0] + edge("ui", "b", 0.3)[0]) / 2, ub - 7, "đạt: answer", INK)
parts.append(f'<text x="{a3b[0] - 12}" y="{a3b[1] + 24}" font-size="16" fill="{GREY}" text-anchor="end">chỉ nhắc bài đang hiện, không đường dẫn</text>')
B3_end = ub + 30
band(W, B3, B3_end - B3, "XẾP HẠNG VÀ TRẢ LỜI")

# hai nhánh trả lời ngay (không tìm bài) đi theo lề phải xuống Khung chat
rail = 2042
yk = pos["b6"][1] + pos["b6"][3] / 2
ys = rowb_bottom + 16
uy = pos["ui"][1] + pos["ui"][3] / 2
arrow([edge("b6", "r"), (rail, yk), (rail, uy), edge("ui", "r")])
sx = edge("b2", "b")[0]
parts.append(f'<path d="M{sx},{edge("b2", "b")[1]} L{sx},{ys} L{rail},{ys} L{rail},{yk}" fill="none" stroke="{INK}" '
             f'stroke-width="2.2" stroke-dasharray="8 6"/>')
label(sx + 14, ys + 26, "có: trả câu cố định, kết thúc", INK, "start")

finish("6a_pipeline_chatbox_ky_hieu", W, int(B3_end + 24))

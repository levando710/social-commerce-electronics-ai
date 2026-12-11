# -*- coding: utf-8 -*-
"""Vẽ lại các sơ đồ của báo cáo theo kiểu đơn giản: hộp trắng, mũi tên chỉ đi thẳng hoặc gấp góc vuông.

Chạy:  python -X utf8 docs/hinh/bao_cao/ve_so_do_bao_cao.py
Ra (đè lên bản cũ, giữ nguyên tên):
  chuong1/phat_bieu_bai_toan, chuong2/kien_truc_tong_the, chuong3/uc_tong_quat, chuong3/uc_tro_ly, chuong3/csdl
Các sơ đồ tuần tự (tt_*) và lớp (thuc_the_*, lop_phan_tich) vẫn do PlantUML vẽ (.puml), mũi tên của chúng vốn thẳng.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "so_do"))
from ve_engine import Diagram, FONT, esc, to_png, wrap  # noqa: E402

INK, LINE, GRAY, PALE = "#111827", "#334155", "#475569", "#f1f5f9"


class Canvas:
    """Vẽ tay các hình không theo làn: use case và cơ sở dữ liệu."""

    def __init__(self, width, height):
        self.W, self.H, self.parts = width, height, []

    def rect(self, x, y, w, h, fill="#fff", stroke=LINE, sw=1.8, rx=8, dashed=False):
        dash = ' stroke-dasharray="9 6"' if dashed else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
                          f'stroke-width="{sw}"{dash}/>')

    def text(self, x, y, s, size=18, bold=False, anchor="start", fill=INK, italic=False):
        style = ' font-style="italic"' if italic else ""
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{"bold" if bold else "normal"}" '
                          f'fill="{fill}" text-anchor="{anchor}"{style}>{esc(s)}</text>')

    def label(self, cx, cy, w, h, s, size=18, bold=False):
        """Chữ xuống dòng, căn giữa trong hộp (cx, cy là tâm)."""
        lines = wrap(s, w - 24, size)
        top = cy - len(lines) * (size + 5) / 2 + size
        for i, line in enumerate(lines):
            self.text(cx, top + i * (size + 5) - 3, line, size, bold, "middle")

    def line(self, points, head="arrow", dashed=False):
        path = "M" + " L".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="9 7"' if dashed else ""
        marker = f' marker-end="url(#{head})"' if head else ""
        self.parts.append(f'<path d="{path}" fill="none" stroke="{LINE}" stroke-width="2"{dash}{marker}/>')

    def save(self, name, out_dir):
        markers = ('<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                   'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#334155"/></marker>'
                   '<marker id="tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" '
                   'orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#fff" stroke="#334155" stroke-width="1.5"/></marker>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.W}" height="{self.H}" viewBox="0 0 {self.W} '
               f'{self.H}" font-family="{FONT}"><defs>{markers}</defs><rect width="{self.W}" height="{self.H}" '
               f'fill="#fff"/>' + "".join(self.parts) + "</svg>")
        (out_dir / f"{name}.svg").write_text(svg, encoding="utf-8")
        to_png(name, self.W, int(self.H), out_dir)
        print("xong", name, self.W, int(self.H))


# ===================================================================== phát biểu bài toán
d = Diagram("phat_bieu_bai_toan", 1000, "Phát biểu bài toán",
            "Mỗi lượt tư vấn: đầu vào → xử lý → đầu ra", out_dir=HERE / "chuong1", plain=True)
d.lane("ĐẦU VÀO", None, [
    [("a1", "Đầu vào mỗi lượt", "người dùng, câu hỏi hiện tại, lịch sử hội thoại, tương tác đã có, bài đăng (chữ, ảnh, thông số)")]])
d.lane("XỬ LÝ", None, [
    [("s1", "Hiểu câu hỏi", "ra điều kiện và ý định"),
     ("s2", "Truy hồi", "tìm tập bài ứng viên"),
     ("s3", "Kiểm điều kiện, xếp hạng", "thỏa, chưa rõ hay vi phạm")],
    [("s4", "Chọn bằng chứng", "từ các bài đã xếp"),
     ("s5", "Sinh câu trả lời", "dựa trên bằng chứng")]])
d.lane("ĐẦU RA", None, [
    [("o1", "Đầu ra", "danh sách bài đã xếp hạng, bằng chứng và điều chưa rõ, câu trả lời có viện dẫn")]])
d.lane("BẢNG TIN", None, [
    [("g1", "Tương tác người dùng và bài đăng", "xem, thích, lưu, nhắn tin"),
     ("g2", "Danh sách gợi ý trên bảng tin", "chạy riêng, không cần câu hỏi")]])
d.link("a1", "s1")
d.link("s1", "s2")
d.link("s2", "s3")
d.link("s3", "s4")
d.link("s4", "s5")
d.link("s5", "o1")
d.link("g1", "g2")
d.render()

# ===================================================================== kiến trúc tổng quát
d = Diagram("kien_truc_tong_the", 1100, "Kiến trúc tổng quát",
            "Chuẩn bị trước (offline) và phục vụ một lượt (online)", out_dir=HERE / "chuong2", plain=True)
d.lane("OFFLINE", None, [
    [("a1", "Dữ liệu bài đăng", "chữ, ảnh, thông số"),
     ("a2", "Chuẩn hóa", "văn bản và tách thông số"),
     ("a3", "Mã hóa", "chữ: MiniLM (384 số); ảnh: CLIP (512 số)"),
     ("a4", "Chỉ mục", "từ khóa BM25, vector chữ, vector ảnh")]])
d.lane("ONLINE", None, [
    [("b1", "Câu hỏi", "chữ, có thể kèm ảnh"),
     ("b2", "Hiểu câu hỏi", "điều kiện, ý định, cụm chữ tìm"),
     ("b3", "Ba kênh truy hồi", "BM25, vector chữ, vector ảnh")],
    [("b4", "Hợp nhất thứ hạng", "RRF"),
     ("b5", "Kiểm điều kiện", "chấm điểm mềm (C1)"),
     ("b6", "Chọn bằng chứng", "từ các bài đã xếp")],
    [("b7", "Sinh câu trả lời", "mô hình ngôn ngữ viết, mã kiểm lại; không đạt thì dùng câu mẫu")]])
d.lane("NGHIÊN CỨU", None, [
    [("n1", "Mô hình gợi ý dạng đồ thị (đã thử, không đưa lên web)", "kết quả và lý do bỏ ở slide tổng hợp", True)]])
for a, b in (("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("b1", "b2"), ("b2", "b3"), ("b3", "b4"), ("b4", "b5"),
             ("b5", "b6"), ("b6", "b7")):
    d.link(a, b)
d.link("a4", "b3")
d.render()


# ===================================================================== use case
def use_case(name, W, H, rows_y, boundary, title, items, actors, buses, extra):
    c = Canvas(W, H)
    bx, by, bw, bh = boundary
    c.rect(bx, by, bw, bh, fill="#fff", stroke=GRAY, sw=1.6, rx=6)
    c.text(bx + bw / 2, by + 28, title, 21, True, "middle")
    for (x, w, row, s) in items:
        y = rows_y(row)
        c.rect(x, y - 26, w, 52, fill=PALE, rx=26)
        c.label(x + w / 2, y, w, 52, s, 18)
    for (x, y, w, h, s) in actors:
        c.rect(x, y - h / 2, w, h, fill="#e2e8f0", rx=3)
        c.label(x + w / 2, y, w, h, s, 18, True)
    for pts, head, dashed in buses:
        c.line(pts, head, dashed)
    for (x, y, s, size, anchor) in extra:
        c.text(x, y, s, size, False, anchor, GRAY, True)
    return c


# ---- tổng quát
Y = lambda r: 170 + r * 66  # noqa: E731
UC = [("Xem bảng tin, bài đăng", 0), ("Tìm và lọc bài đăng", 1), ("Đăng ký, đăng nhập", 2),
      ("Đăng và quản lý bài bán", 3), ("Tương tác xã hội (theo dõi, bình luận, lưu, chia sẻ)", 4),
      ("Nhắn tin, nhận thông báo", 5), ("Đánh giá, báo cáo vi phạm", 6), ("Hỏi trợ lý mua sắm", 7),
      ("Xem gợi ý sản phẩm", 8), ("Xem gợi ý giá khi đăng bài", 9), ("Quản lý nhóm", 10),
      ("Quản trị hệ thống (người dùng, báo cáo, danh mục, lập lại chỉ mục AI)", 11)]
items = [(385, 745, r, s) for s, r in UC]
AX, AW = 30, 250
actors = [(AX, Y(1), AW, 56, "Khách"), (AX, Y(6), AW, 70, "Thành viên (người mua, người bán)"),
          (AX, Y(10), AW, 56, "Quản trị nhóm"), (AX, Y(11), AW, 50, "Quản trị viên")]
actors[3] = (AX, Y(11) + 6, AW, 50, "Quản trị viên")
buses, BUS, STUB = [], 320, 385
for (r1, rk, ya) in ((0, 2, Y(1)), (3, 9, Y(6)), (10, 10, Y(10)), (11, 11, Y(11) + 6)):
    if r1 == rk:
        buses.append(([(AX + AW, ya), (STUB, ya)], "arrow", False))
        continue
    buses.append(([(AX + AW, ya), (BUS, ya)], None, False))
    buses.append(([(BUS, Y(r1)), (BUS, Y(rk))], None, False))
    for r in range(r1, rk + 1):
        buses.append(([(BUS, Y(r)), (STUB, Y(r))], "arrow", False))
buses.append(([(155, Y(6) - 35), (155, Y(1) + 28)], "tri", False))
buses.append(([(155, Y(10) - 28), (155, Y(6) + 35)], "tri", False))
extra = [(165, Y(3) - 40, "kế thừa quyền của Khách", 15, "start"), (165, Y(8) + 14, "kế thừa quyền của Thành viên", 15, "start")]
c = use_case("uc_tong_quat", 1200, Y(11) + 80, Y, (345, Y(0) - 70, 825, Y(11) - Y(0) + 140), "TechMarket", items, actors,
             buses, extra)
c.save("uc_tong_quat", HERE / "chuong3")

# ---- trợ lý
Y2 = lambda r: 170 + r * 66  # noqa: E731
mid = [("Xem gợi ý giá khi đăng bài", 0), ("Xem gợi ý trên bảng tin", 1), ("Hỏi trợ lý mua sắm", 3.5),
       ("Xem bằng chứng và cảnh báo thông số", 6), ("Xem, tiếp tục, xóa lịch sử trò chuyện", 7)]
right = [("Hiểu ràng buộc từ câu hỏi", 2), ("Truy hồi theo từ khóa, ngữ nghĩa và hình ảnh", 3),
         ("Kiểm ràng buộc ba trạng thái", 4), ("Sinh câu trả lời kèm bằng chứng", 5)]
items = [(320, 330, r, s) for s, r in mid] + [(760, 320, r, s) for s, r in right]
actors = [(30, Y2(3.5), 190, 56, "Thành viên"), (1215, Y2(2), 200, 56, "Dịch vụ AI"),
          (1215, Y2(5), 200, 66, "Mô hình ngôn ngữ (tùy chọn)")]
buses = []
# thành viên -> 5 chức năng ở cột giữa
buses += [([(220, Y2(3.5)), (250, Y2(3.5))], None, False), ([(250, Y2(0)), (250, Y2(7))], None, False)]
buses += [([(250, Y2(r)), (320, Y2(r))], "arrow", False) for r in (0, 1, 3.5, 6, 7)]
# «include»: Hỏi trợ lý -> 4 bước
buses += [([(650, Y2(3.5)), (720, Y2(3.5))], None, True), ([(720, Y2(2)), (720, Y2(5))], None, True)]
buses += [([(720, Y2(r)), (760, Y2(r))], "arrow", True) for r in (2, 3, 4, 5)]
# dịch vụ AI -> 2 gợi ý (cột giữa) + truy hồi, kiểm ràng buộc (cột phải)
buses += [([(1215, Y2(2)), (1165, Y2(2))], None, False), ([(1165, Y2(0)), (1165, Y2(4))], None, False)]
buses += [([(1165, Y2(0)), (650, Y2(0))], "arrow", False), ([(1165, Y2(1)), (650, Y2(1))], "arrow", False),
          ([(1165, Y2(3)), (1080, Y2(3))], "arrow", False), ([(1165, Y2(4)), (1080, Y2(4))], "arrow", False)]
# mô hình ngôn ngữ -> sinh câu trả lời
buses += [([(1215, Y2(5)), (1080, Y2(5))], "arrow", False)]
extra = [(685, Y2(3.5) - 10, "«include»", 14, "middle")]
c = use_case("uc_tro_ly", 1440, Y2(7) + 90, Y2, (285, Y2(0) - 70, 830, Y2(7) - Y2(0) + 140), "Tư vấn và gợi ý", items,
             actors, buses, extra)
c.save("uc_tro_ly", HERE / "chuong3")

# ===================================================================== cơ sở dữ liệu
TABLES = {  # tên: (x, y, w, các dòng; dòng đầu là khóa chính)
    "brands": (400, 40, 200, ["* id", "name"]),
    "product_models": (725, 40, 200, ["* id", "brand_id, category_id,", "name"]),
    "categories": (1050, 40, 200, ["* id", "name, slug, is_active"]),
    "posts": (400, 240, 851, ["* id", "author_id, group_id", "category_id, brand_id, model_id",
                              "title, description, price", "condition, specs (jsonb)",
                              "visibility, status, deleted_at"]),
    "groups": (40, 250, 300, ["* id", "name, privacy, owner_id"]),
    "users": (1330, 250, 330, ["* id", "email, password_hash", "full_name, role, status"]),
    "post_images": (400, 520, 200, ["* id", "post_id, url, sort_order"]),
    "saved_posts": (617, 520, 200, ["* user_id, post_id"]),
    "comments": (834, 520, 200, ["* id", "post_id, user_id,", "parent_id"]),
    "post_sales": (1051, 520, 200, ["* post_id", "buyer_id, created_at"]),
    "group_members": (40, 520, 300, ["* group_id, user_id", "role"]),
    "ai_conversations": (1400, 520, 260, ["* owner_id, session_id", "title, updated_at"]),
    "ai_turns": (1400, 700, 260, ["* id", "owner_id, session_id", "message, constraints (jsonb)",
                                  "results (jsonb), evidence (jsonb)", "answer, mode, warnings (jsonb)"]),
}
c = Canvas(1700, 900)
geo = {}
for name, (x, y, w, rows) in TABLES.items():
    h = 52 + len(rows) * 26
    geo[name] = (x, y, w, h)
    c.rect(x, y, w, h, fill="#fff", rx=4)
    c.rect(x, y, w, 36, fill="#e2e8f0", rx=4)
    c.text(x + w / 2, y + 25, name, 19, True, "middle")
    for i, row in enumerate(rows):
        c.text(x + 12, y + 62 + i * 26, row, 17, row.startswith("*"))


def cx(n):
    x, y, w, h = geo[n]
    return x + w / 2


def bot(n):
    x, y, w, h = geo[n]
    return y + h


def top(n):
    return geo[n][1]


def right_x(n):
    x, y, w, h = geo[n]
    return x + w


def mark(x, y, s, anchor="middle"):
    c.text(x, y, s, 16, True, anchor, GRAY)


# danh mục: brands, categories -> product_models (ngang); cả ba -> posts (dọc)
c.line([(right_x("brands"), 90), (geo["product_models"][0], 90)])
mark(right_x("brands") + 12, 82, "1"); mark(geo["product_models"][0] - 12, 82, "n")
c.line([(geo["categories"][0], 90), (right_x("product_models"), 90)])
mark(geo["categories"][0] - 12, 82, "1"); mark(right_x("product_models") + 12, 82, "n")
for n in ("brands", "product_models", "categories"):
    c.line([(cx(n), bot(n)), (cx(n), top("posts"))])
    mark(cx(n) + 14, bot(n) + 22, "1", "start"); mark(cx(n) + 14, top("posts") - 8, "n", "start")
# nhóm, người dùng -> bài đăng (ngang)
c.line([(right_x("groups"), 300), (geo["posts"][0], 300)])
mark(right_x("groups") + 14, 292, "1"); mark(geo["posts"][0] - 14, 292, "n")
c.line([(geo["users"][0], 300), (right_x("posts"), 300)])
mark(geo["users"][0] - 14, 292, "1"); mark(right_x("posts") + 14, 292, "n")
# bài đăng -> bốn bảng con (dọc)
for n in ("post_images", "saved_posts", "comments", "post_sales"):
    c.line([(cx(n), bot("posts")), (cx(n), top(n))])
    mark(cx(n) + 14, bot("posts") + 22, "1", "start"); mark(cx(n) + 14, top(n) - 8, "n", "start")
# nhóm -> thành viên nhóm
c.line([(cx("groups"), bot("groups")), (cx("groups"), top("group_members"))])
mark(cx("groups") + 14, bot("groups") + 22, "1", "start"); mark(cx("groups") + 14, top("group_members") - 8, "n", "start")
# người dùng -> hội thoại AI -> lượt hỏi
c.line([(1530, bot("users")), (1530, top("ai_conversations"))])
mark(1544, bot("users") + 22, "1", "start"); mark(1544, top("ai_conversations") - 8, "n", "start")
c.line([(cx("ai_conversations"), bot("ai_conversations")), (cx("ai_conversations"), top("ai_turns"))])
mark(cx("ai_conversations") + 14, bot("ai_conversations") + 22, "1", "start"); mark(cx("ai_conversations") + 14, top("ai_turns") - 8, "n", "start")
# người dùng -> thành viên nhóm, bài lưu, bình luận, đã bán: một đường chung chạy dưới các bảng
BUS_Y = 700
c.line([(1360, bot("users")), (1360, BUS_Y), (cx("group_members"), BUS_Y)], head=None)
mark(1374, bot("users") + 22, "1", "start")
for n in ("group_members", "saved_posts", "comments", "post_sales"):
    c.line([(cx(n), BUS_Y), (cx(n), bot(n))])
    mark(cx(n) + 14, bot(n) + 24, "n", "start")
c.text(40, 860, "Một đường nối: bên “1” có thể có nhiều bản ghi bên “n”. Dòng có dấu * là khóa chính. "
       "Các đường từ users đi chung một đường dưới các bảng rồi rẽ lên từng bảng.", 16, False, "start", GRAY, True)
c.save("csdl", HERE / "chuong3")

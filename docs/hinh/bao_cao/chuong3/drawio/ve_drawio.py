"""Draw the Chapter 3 UML diagrams as draw.io files in the notation Visual Paradigm uses, then export them to PNG.

Every shape is placed by hand (coordinates below) and every line is horizontal, vertical or bent at right angles:
boxes are lined up so that most lines are one straight segment, and the others run in their own lanes, ordered so that
no two lines cross. The .drawio files can still be opened and moved in draw.io.

Run:  python docs/hinh/bao_cao/chuong3/drawio/ve_drawio.py [diagram ...]     (needs draw.io desktop for the PNG export)
"""
import html
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
DRAWIO = Path(r"C:\Program Files\draw.io\draw.io.exe")

FONT = "fontFamily=Arial;fontSize=12;"
LINE = "#333333"
FILL = "#DAE8FC"
EDGE_FILL = "#6C8EBF"
NOTE = "shape=note;size=12;whiteSpace=wrap;html=1;fillColor=#FFF2CC;strokeColor=#D6B656;" + FONT
LINE_H = 15  # height of one line of 12 px Arial in an html label
ROW_H = 13   # height of one table row of 11 px Arial

ACTOR = ("shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;"
         f"fillColor=#FFFFFF;strokeColor={LINE};fontFamily=Arial;fontSize=13;")
USE_CASE = f"ellipse;whiteSpace=wrap;html=1;fillColor={FILL};strokeColor={EDGE_FILL};fontFamily=Arial;fontSize=13;"
SYSTEM = (f"rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor={LINE};verticalAlign=top;fontStyle=1;"
          "fontSize=15;fontFamily=Arial;spacingTop=6;")
PLAIN = f"html=1;rounded=0;strokeColor={LINE};labelBackgroundColor=#FFFFFF;{FONT}"
ASSOC = "endArrow=none;" + PLAIN
INCLUDE = "endArrow=open;endSize=10;dashed=1;" + PLAIN
GENERAL = "endArrow=block;endFill=0;endSize=14;" + PLAIN
COMPOSE = "startArrow=diamondThin;startFill=1;startSize=16;endArrow=none;" + PLAIN
DEPEND = "endArrow=open;endSize=10;" + PLAIN

BOX = {}  # cell id -> (x, y, w, h)


def esc(text):
    return escape(text, {'"': "&quot;"})


def text_width(text, size=12):
    return int(len(text) * size * 0.5) + 6


class Diagram:
    def __init__(self, name):
        self.name = name
        self.cells = []
        self.n = 0

    def _id(self, prefix):
        self.n += 1
        return f"{self.name}-{prefix}{self.n}"

    def vertex(self, value, x, y, w, h, style):
        cid = self._id("v")
        BOX[cid] = (x, y, w, h)
        self.cells.append(
            f'<mxCell id="{cid}" value="{esc(value)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return cid

    def text(self, value, x, y, style="", w=None, h=20):
        return self.vertex(value, x, y, w or text_width(value) + 6, h,
                           f"text;html=1;align=left;verticalAlign=middle;{FONT}{style}")

    def edge(self, src, tgt, style, value="", points=(), labels=(), src_pt=None, tgt_pt=None, label_pos=None):
        cid = self._id("e")
        ends = (f' source="{src}"' if src else "") + (f' target="{tgt}"' if tgt else "")
        geo = ""
        if src_pt:
            geo += f'<mxPoint x="{src_pt[0]}" y="{src_pt[1]}" as="sourcePoint"/>'
        if tgt_pt:
            geo += f'<mxPoint x="{tgt_pt[0]}" y="{tgt_pt[1]}" as="targetPoint"/>'
        if points:
            geo += '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
        pos = f' x="{label_pos}"' if label_pos is not None else ""
        self.cells.append(
            f'<mxCell id="{cid}" value="{esc(value)}" style="{style}" edge="1" parent="1"{ends}>'
            f'<mxGeometry{pos} relative="1" as="geometry">{geo}</mxGeometry></mxCell>')
        for text, end, dx, dy in labels:
            lid = self._id("l")
            self.cells.append(
                f'<mxCell id="{lid}" value="{esc(text)}" style="edgeLabel;html=1;resizable=0;labelBackgroundColor=none;'
                f'align=center;verticalAlign=middle;{FONT}" vertex="1" connectable="0" parent="{cid}">'
                f'<mxGeometry x="{end}" relative="1" as="geometry"><mxPoint x="{dx}" y="{dy}" as="offset"/></mxGeometry>'
                '</mxCell>')
        return cid

    def save(self):
        body = "\n".join(self.cells)
        xml = (f'<mxfile host="drawio"><diagram id="{self.name}" name="{self.name}">'
               '<mxGraphModel grid="1" gridSize="5" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" '
               'pageScale="1" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>\n'
               f"{body}\n</root></mxGraphModel></diagram></mxfile>\n")
        path = HERE / f"{self.name}.drawio"
        path.write_text(xml, encoding="utf-8")
        return path


# ---------------------------------------------------------------- right-angle lines between boxes

def anchor(cid, side, coord):
    """Constraint (fx, fy) of the point on side L/R/T/B of a box at absolute coordinate coord along that side."""
    x, y, w, h = BOX[cid]
    if side in "LR":
        return (0 if side == "L" else 1), round((coord - y) / h, 4)
    return round((coord - x) / w, 4), (0 if side == "T" else 1)


def point(cid, side, coord):
    x, y, w, h = BOX[cid]
    return {"L": (x, coord), "R": (x + w, coord), "T": (coord, y), "B": (coord, y + h)}[side]


def mult_offset(side):
    return {"T": (14, -11), "B": (14, 11), "L": (-18, -12), "R": (18, -12)}[side]


def link(d, a, sa, ca, b, sb, cb, style=ASSOC, name="", mults=None, lanes=(), label_pos=None):
    """A line from side sa of box a (at coordinate ca) to side sb of box b (at cb).
    lanes: bends between the two ends; each is ('x', value) for a vertical run or ('y', value) for a horizontal run."""
    ex, ey = anchor(a, sa, ca)
    nx, ny = anchor(b, sb, cb)
    start = point(a, sa, ca)
    points, (px, py) = [], start
    for axis, value in lanes:
        px, py = (value, py) if axis == "x" else (px, value)
        points.append((px, py))
    end = point(b, sb, cb)
    if points:  # the last bend lines up with the end point
        lx, ly = points[-1]
        points.append((lx, end[1]) if sb in "LR" else (end[0], ly))
    cleaned = []
    for p in points:
        if p != start and p != end and (not cleaned or cleaned[-1] != p):
            cleaned.append(p)
    points = cleaned
    labels = []
    if mults:
        labels = [(mults[0], -1, *mult_offset(sa)), (mults[1], 1, *mult_offset(sb))]
    style += f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;entryX={nx};entryY={ny};entryDx=0;entryDy=0;"
    return d.edge(a, b, style, name, points, labels, label_pos=label_pos)


def overlap(lo1, hi1, lo2, hi2):
    lo, hi = max(lo1, lo2), min(hi1, hi2)
    assert lo < hi, "boxes do not face each other"
    return round((lo + hi) / 2, 1)


def across(d, a, b, style=ASSOC, name="", mults=None, at=None):
    """One horizontal segment between the facing sides of two boxes side by side."""
    ax, ay, aw, ah = BOX[a]
    bx, by, bw, bh = BOX[b]
    y = at if at is not None else overlap(ay, ay + ah, by, by + bh)
    sa, sb = ("R", "L") if ax < bx else ("L", "R")
    return link(d, a, sa, y, b, sb, y, style, name, mults)


def down(d, a, b, style=ASSOC, name="", mults=None, at=None):
    """One vertical segment between the facing sides of two boxes one above the other."""
    ax, ay, aw, ah = BOX[a]
    bx, by, bw, bh = BOX[b]
    x = at if at is not None else overlap(ax, ax + aw, bx, bx + bw)
    sa, sb = ("B", "T") if ay < by else ("T", "B")
    return link(d, a, sa, x, b, sb, x, style, name, mults)


def uml_class(d, name, attrs, x, y, stereotype=None, width=170):
    """A class box with a name compartment and an attribute compartment, as Visual Paradigm draws it."""
    head = (f"«{html.escape(stereotype)}»<br>" if stereotype else "") + f"<b>{html.escape(name)}</b>"
    rows = "<br>".join(html.escape(a) for a in attrs)
    label = (f'<p style="margin:0px;margin-top:5px;text-align:center;">{head}</p>'
             f'<hr size="1" style="border-style:solid;">'
             f'<p style="margin:0px;margin-left:7px;margin-right:7px;">{rows}</p>')
    h = 10 + LINE_H * (2 if stereotype else 1) + 9 + LINE_H * len(attrs) + 8
    style = (f"verticalAlign=top;align=left;overflow=fill;html=1;whiteSpace=wrap;rounded=0;fillColor={FILL};"
             f"strokeColor={EDGE_FILL};{FONT}")
    return d.vertex(label, x, y, width, h, style)


def center_y(cid):
    x, y, w, h = BOX[cid]
    return y + h / 2


def center_x(cid):
    x, y, w, h = BOX[cid]
    return x + w / 2


# ---------------------------------------------------------------- 3.1 use case: tổng quát

def uc_tong_quat():
    d = Diagram("uc_tong_quat")
    d.vertex("TechMarket", 260, 20, 480, 1000, SYSTEM)
    guest = d.vertex("Khách", 125, 128, 30, 60, ACTOR)
    member = d.vertex("Thành viên<br>(người mua,<br>người bán)", 125, 498, 30, 60, ACTOR)
    group_admin = d.vertex("Quản trị nhóm", 125, 793, 30, 60, ACTOR)
    admin = d.vertex("Quản trị viên", 125, 905, 30, 60, ACTOR)
    uc = {}
    rows = [("U1", "Xem bảng tin, bài đăng", 60), ("U2", "Tìm và lọc bài đăng", 130), ("U3", "Đăng ký, đăng nhập", 200),
            ("U4", "Đăng và quản lý bài bán", 290), ("U5", "Tương tác xã hội (theo dõi, thả tim,<br>bình luận, lưu, chia sẻ)", 360),
            ("U6", "Nhắn tin, nhận thông báo", 430), ("U7", "Đánh giá, báo cáo vi phạm", 500),
            ("U8", "Hỏi trợ lý mua sắm", 570), ("U9", "Xem gợi ý sản phẩm", 640),
            ("U12", "Xem gợi ý giá khi đăng bài", 710), ("U10", "Quản lý nhóm", 795)]
    for key, text, y in rows:
        uc[key] = d.vertex(text, 350, y, 300, 56, USE_CASE)
    uc["U11"] = d.vertex("Quản trị hệ thống<br>(người dùng, báo cáo, danh mục,<br>lập lại chỉ mục AI)", 340, 897, 320,
                         76, USE_CASE)
    for actor, keys in ((guest, ["U1", "U2", "U3"]),
                        (member, ["U4", "U5", "U6", "U7", "U8", "U9", "U12"]),
                        (group_admin, ["U10"]), (admin, ["U11"])):
        ay = center_y(actor)
        for key in keys:
            cy = center_y(uc[key])
            link(d, actor, "R", ay, uc[key], "L", cy, lanes=[] if cy == ay else [("x", 300)])
    link(d, member, "L", 513, guest, "L", 158, GENERAL, lanes=[("x", 20)])
    link(d, group_admin, "L", 823, member, "L", 543, GENERAL, lanes=[("x", 20)])
    return d.save()


# ---------------------------------------------------------------- 3.2 use case: tư vấn và gợi ý

def uc_tro_ly():
    d = Diagram("uc_tro_ly")
    d.vertex("Tư vấn và gợi ý", 200, 10, 700, 680, SYSTEM)
    member = d.vertex("Thành viên", 85, 330, 30, 60, ACTOR)
    llm = d.vertex("Mô hình ngôn ngữ<br>(tùy chọn)", 985, 150, 30, 60, ACTOR)
    service = d.vertex("Dịch vụ AI", 985, 410, 30, 60, ACTOR)
    uc = {}
    for key, text, x, y in [
        ("A", "Hỏi trợ lý mua sắm", 255, 190), ("F", "Xem bằng chứng và<br>cảnh báo thông số", 255, 330),
        ("H", "Xem, tiếp tục, xóa<br>lịch sử trò chuyện", 255, 410), ("I", "Xem gợi ý trên bảng tin", 255, 510),
        ("P", "Xem gợi ý giá<br>khi đăng bài", 255, 590),
        ("B", "Hiểu ràng buộc<br>từ câu hỏi", 645, 70), ("E", "Sinh câu trả lời<br>kèm bằng chứng", 645, 150),
        ("C", "Truy hồi theo từ khóa,<br>ngữ nghĩa và hình ảnh", 645, 230),
        ("D", "Kiểm ràng buộc<br>ba trạng thái", 645, 310),
        ("K", "Trả lời từ tài liệu<br>hướng dẫn", 645, 420),
    ]:
        uc[key] = d.vertex(text, x, y, 235, 60, USE_CASE)
    my = center_y(member)
    for key in "AFHIP":
        cy = center_y(uc[key])
        link(d, member, "R", my, uc[key], "L", cy, lanes=[] if cy == my else [("x", 225)])
    ay = center_y(uc["A"])
    for key in "BECD":
        cy = center_y(uc[key])
        link(d, uc["A"], "R", ay, uc[key], "L", cy, INCLUDE, lanes=[("x", 545)])
        d.text("«include»", 560, cy - 21, "fontSize=11;")
    sy = center_y(service)
    # A how-to question is answered from the guides instead of a search.
    ky = center_y(uc["K"])
    link(d, uc["K"], "L", ky, uc["A"], "R", ay + 18, INCLUDE.replace("«include»", "«extend»"), lanes=[("x", 520)])
    d.text("«extend»", 535, ky - 21, "fontSize=11;")
    for key in "CDKIP":
        link(d, service, "L", sy, uc[key], "R", center_y(uc[key]), lanes=[("x", 935)])
    link(d, llm, "L", center_y(uc["E"]), uc["E"], "R", center_y(uc["E"]))
    link(d, llm, "L", center_y(uc["E"]) - 12, uc["B"], "R", center_y(uc["B"]), lanes=[("x", 955)])
    return d.save()


# ---------------------------------------------------------------- 3.3 analysis classes

def lop_phan_tich():
    d = Diagram("lop_phan_tich")
    user = uml_class(d, "Người dùng", ["họ tên", "email", "vai trò", "trạng thái"], 340, 20)
    group = uml_class(d, "Nhóm", ["tên", "quyền riêng tư"], 40, 30, width=150)
    inter = uml_class(d, "Tương tác", ["loại: xem, thả tim, lưu,", "bỏ lưu, bình luận"], 30, 190)
    post = uml_class(d, "Bài đăng", ["tiêu đề", "mô tả", "giá", "tình trạng", "thông số", "trạng thái", "quyền xem"],
                     340, 300)
    image = uml_class(d, "Ảnh", ["đường dẫn", "thứ tự"], 20, 600, width=130)
    cat = uml_class(d, "Danh mục", ["điện thoại", "laptop", "tai nghe"], 190, 600, width=130)
    brand = uml_class(d, "Thương hiệu", ["tên"], 360, 600, width=130)
    model = uml_class(d, "Mẫu máy", ["tên", "năm"], 530, 600, width=130)
    conv = uml_class(d, "Cuộc trò chuyện với trợ lý", ["tiêu đề"], 700, 30, width=210)
    turn = uml_class(d, "Lượt hỏi đáp", ["câu hỏi", "câu trả lời", "chế độ sinh"], 715, 170, width=180)
    evid = uml_class(d, "Bằng chứng", ["trường dữ liệu", "giá trị", "ảnh được trích"], 715, 320, width=180)
    check = uml_class(d, "Kết quả đối chiếu", ["trạng thái: thỏa,", "chưa xác định, vi phạm"], 705, 470, width=200)
    cons = uml_class(d, "Ràng buộc", ["tên", "phép so sánh", "giá trị"], 730, 610, width=150)

    across(d, user, group, name="tham gia", mults=("0..*", "0..*"))
    down(d, user, post, name="đăng", mults=("1", "0..*"))
    link(d, user, "L", 105, inter, "T", 115, mults=("1", "0..*"), lanes=[("x", 115)])
    link(d, inter, "B", 115, post, "L", 330, mults=("0..*", "1"), lanes=[("y", 330)])
    link(d, group, "L", 66, post, "L", 425, mults=("0..1", "0..*"), lanes=[("x", 15)])
    link(d, post, "B", 357, image, "T", 85, COMPOSE, mults=("1", "1..10"), lanes=[("y", 515)])
    link(d, post, "B", 391, cat, "T", 255, mults=("0..*", "1"), lanes=[("y", 555)])
    down(d, post, brand, mults=("0..*", "1"), at=425)
    link(d, post, "B", 459, model, "T", 595, mults=("0..*", "0..1"), lanes=[("y", 535)])
    across(d, user, conv, mults=("1", "0..*"))
    down(d, conv, turn, COMPOSE, mults=("1", "1..50"))
    down(d, turn, evid, mults=("1", "0..*"))
    across(d, evid, post, mults=("0..*", "1"))
    link(d, turn, "R", 240, check, "R", 490, mults=("1", "0..*"), lanes=[("x", 945)])
    link(d, check, "L", 506, post, "R", 430, mults=("0..*", "1"), lanes=[("x", 620)])
    link(d, turn, "R", 195, cons, "R", 655, COMPOSE, mults=("1", "0..*"), lanes=[("x", 975)])
    down(d, check, cons, mults=("0..*", "1"))
    return d.save()


# ---------------------------------------------------------------- sequence diagrams

class Sequence:
    """Lifelines, activation bars and messages. Rows are placed as messages are added; lifelines are spread apart at
    save time so that every message label fits between the two lifelines it joins."""

    def __init__(self, name, participants, top=20, step=38, head=None):
        self.d = Diagram(name)
        self.top = top
        self.step = step
        self.order = [p[0] for p in participants]
        self.label = {p[0]: p[1] for p in participants}
        self.kind = {p[0]: p[2] for p in participants}
        self.minw = {p[0]: p[3] for p in participants}
        self.head = head or (95 if any(p[2] != "box" for p in participants) else 50)
        self.y = top + self.head + 25
        self.events = []
        self.touch = {k: [] for k in self.order}
        self.senders = set()

    def msg(self, a, b, text, kind="sync"):
        lines = text.count("<br>") + 1
        self.y += 15 * (lines - 1)
        y = self.y
        if a == b:
            self.events.append(("self", a, text, y))
            self.touch[a] += [y, y + 22]
            self.senders.add(a)
            self.y += self.step + 10
            return
        self.events.append(("msg", a, b, text, kind, y))
        self.touch[a].append(y)
        self.touch[b].append(y)
        if kind != "return":
            self.senders.add(a)
        self.y += self.step

    def gap(self, h):
        self.y += h

    def note(self, key, text, width=190, height=30, side="center"):
        self.events.append(("note", key, text, self.y - 8, width, height, side))
        self.y += height + 8

    def frame(self, kind, top, bottom, left_key, right_key, guards, splits, pad=(75, 95)):
        self.events.append(("frame", kind, top, bottom, left_key, right_key, guards, splits, pad))

    def _centers(self):
        x, centers = 20, {}
        for key in self.order:
            centers[key] = x + self.minw[key] / 2
            x += self.minw[key] + 24
        index = {k: i for i, k in enumerate(self.order)}
        needs = []
        for ev in self.events:
            if ev[0] == "msg":
                _, a, b, text, _, _ = ev
                i, j = sorted((index[a], index[b]))
                needs.append((j - i, i, j, max(text_width(t) for t in text.split("<br>")) + 30))
            elif ev[0] == "self":
                _, a, text, _ = ev
                i = index[a]
                if i + 1 < len(self.order):
                    needs.append((1, i, i + 1, max(text_width(t) for t in text.split("<br>")) + 56))
        for _, i, j, need in sorted(needs):
            have = centers[self.order[j]] - centers[self.order[i]]
            if have < need:
                for key in self.order[j:]:
                    centers[key] += need - have
        return centers

    def _bars(self, key):
        ys = sorted(self.touch[key])
        if not ys or self.kind[key] == "actor":
            return []
        if key in self.senders:
            return [(ys[0] - 6, ys[-1] + 6)]
        # A callee that never calls anyone: one bar from each call to its answer.
        bars, start, last = [], ys[0], ys[0]
        for y in ys[1:]:
            if y - last > self.step * 1.5:
                bars.append((start - 6, last + 18 if last == start else last + 6))
                start = y
            last = y
        bars.append((start - 6, last + 18 if last == start else last + 6))
        return bars

    def save(self):
        d = self.d
        x = self._centers()
        bottom = self.y + 10
        for key in self.order:
            label, kind, cx, width = self.label[key], self.kind[key], x[key], self.minw[key]
            if kind == "box":
                d.vertex(label, cx - width / 2, self.top, width, 40,
                         f"rounded=0;whiteSpace=wrap;html=1;fillColor={FILL};strokeColor={EDGE_FILL};{FONT}")
                line_top = self.top + 40
            else:
                shape = {"actor": "umlActor", "boundary": "umlBoundary", "control": "umlControl",
                         "entity": "umlEntity"}[kind]
                w = 30 if kind == "actor" else (46 if kind == "boundary" else 40)
                h = 50 if kind == "actor" else 40
                d.vertex(label, cx - w / 2, self.top, w, h,
                         f"shape={shape};verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;"
                         f"fillColor={FILL if kind != 'actor' else '#FFFFFF'};strokeColor={LINE};{FONT}")
                line_top = self.top + self.head - 5
            d.edge(None, None, f"endArrow=none;dashed=1;html=1;strokeColor={LINE};",
                   src_pt=(cx, line_top), tgt_pt=(cx, bottom))
        for key in self.order:
            for lo, hi in self._bars(key):
                d.vertex("", x[key] - 6, lo, 12, hi - lo,
                         f"rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor={LINE};")
        label_style = f"html=1;rounded=0;strokeColor={LINE};verticalAlign=bottom;labelBackgroundColor=#FFFFFF;{FONT}"
        heads = {"sync": "endArrow=block;endFill=1;endSize=8;", "return": "endArrow=open;endSize=8;dashed=1;",
                 "async": "endArrow=open;endSize=10;"}
        for ev in self.events:
            if ev[0] == "msg":
                _, a, b, text, kind, y = ev
                sign = 1 if x[b] > x[a] else -1
                start = x[a] + sign * (6 if self.kind[a] != "actor" else 0)
                end = x[b] - sign * (6 if self.kind[b] != "actor" else 0)
                d.edge(None, None, heads[kind] + label_style, text, src_pt=(start, y), tgt_pt=(end, y))
            elif ev[0] == "self":
                _, a, text, y = ev
                sx = x[a] + 6
                d.edge(None, None, heads["sync"] + label_style, "", [(sx + 30, y), (sx + 30, y + 22)],
                       src_pt=(sx, y), tgt_pt=(sx, y + 22))
                lines = text.count("<br>") + 1
                d.vertex(text, sx + 36, y + 11 - 8 * lines, max(text_width(t) for t in text.split("<br>")) + 10,
                         16 * lines, f"text;html=1;align=left;verticalAlign=middle;labelBackgroundColor=#FFFFFF;{FONT}")
            elif ev[0] == "note":
                _, key, text, y, w, h, side = ev
                nx = x[key] - w / 2 if side == "center" else (x[key] - w - 14 if side == "left" else x[key] + 14)
                d.vertex(text, nx, y, w, h, NOTE)
            elif ev[0] == "frame":
                _, kind, top, bot, lk, rk, guards, splits, pad = ev
                fx0, fx1 = x[lk] - pad[0], x[rk] + pad[1]
                d.vertex(kind, fx0, top, fx1 - fx0, bot - top,
                         "shape=umlFrame;whiteSpace=wrap;html=1;pointerEvents=0;width=44;height=22;"
                         f"fillColor=none;strokeColor={LINE};fontStyle=1;{FONT}")
                for split in splits:
                    d.edge(None, None, f"endArrow=none;dashed=1;html=1;strokeColor={LINE};",
                           src_pt=(fx0, split), tgt_pt=(fx1, split))
                for gy, text in guards:
                    d.text(text, fx0 + 50, gy, "fontStyle=2;")
        return d.save()


def tt_hoi_tro_ly_phan_tich():
    s = Sequence("tt_hoi_tro_ly_phan_tich", [
        ("M", "Thành viên", "actor", 70),
        ("UI", "Màn hình trợ lý", "boundary", 100),
        ("C", "Điều phối tư vấn", "control", 110),
        ("P", "Hiểu câu hỏi", "control", 90),
        ("R", "Truy hồi và<br>kiểm ràng buộc", "control", 100),
        ("B", "Bài đăng", "entity", 70),
        ("G", "Sinh câu trả lời", "control", 100),
    ], head=100)
    s.msg("M", "UI", "nhập câu hỏi,<br>có thể kèm ảnh")
    s.msg("UI", "C", "câu hỏi, mã phiên")
    s.msg("C", "P", "phân tích")
    s.msg("P", "C", "ràng buộc<br>(cộng dồn theo phiên)", "return")
    s.msg("C", "R", "câu hỏi, ràng buộc")
    s.msg("R", "B", "đọc bài được<br>phép hiển thị")
    s.msg("B", "R", "văn bản, thông số, ảnh", "return")
    s.msg("R", "C", "danh sách xếp hạng,<br>trạng thái ràng buộc", "return")
    s.msg("C", "UI", "ràng buộc đã hiểu,<br>kết quả", "return")
    s.msg("C", "G", "câu hỏi, bằng chứng")
    s.msg("G", "C", "câu trả lời", "return")
    s.msg("C", "UI", "câu trả lời,<br>bằng chứng", "return")
    s.msg("UI", "M", "thẻ sản phẩm,<br>huy hiệu, cảnh báo", "return")
    return s.save()


def tt_chat_thiet_ke():
    s = Sequence("tt_chat_thiet_ke", [
        ("UI", "React<br>AiAssistant", "box", 100),
        ("C", "AiController", "box", 100),
        ("S", "AiChatService", "box", 110),
        ("CL", "AiClient", "box", 90),
        ("AI", "ai-service", "box", 100),
        ("F", "AiPostFilter", "box", 100),
        ("H", "AiConversation<br>Service", "box", 110),
    ], step=36)
    s.msg("UI", "C", "POST /api/v1/ai/chat<br>{sessionId, message, image?}")
    s.msg("C", "S", "chat(user, request)")
    s.msg("S", "S", "giới hạn<br>10 lượt/phút")
    s.msg("S", "CL", "chat(userId, request)")
    s.msg("CL", "AI", "POST /v1/chat<br>(X-AI-Token)")
    s.msg("AI", "AI", "phân luồng, hiểu câu hỏi,<br>cộng dồn ràng buộc theo phiên")
    s.msg("AI", "AI", "rank_posts: bốn kênh,<br>RRF, điểm ràng buộc (C1)")
    s.msg("AI", "S", "SSE constraints", "return")
    s.msg("S", "UI", "constraints", "return")
    s.msg("AI", "S", "SSE results", "return")
    s.msg("S", "F", "lọc theo quyền xem")
    s.msg("S", "UI", "results (kèm tóm tắt bài)", "return")
    s.msg("AI", "S", "SSE token*, evidence", "return")
    s.msg("S", "F", "kiểm lại bằng chứng")
    top = s.y - 16
    s.gap(30)
    s.msg("S", "UI", "token*", "return")
    split = s.y - 18
    s.gap(22)
    s.note("S", "giữ lại câu trả lời", width=150, height=26, side="left")
    bottom = s.y - 4
    s.frame("alt", top, bottom, "UI", "S", [(top + 1, "[mọi bài đều được phép xem]"), (split + 2, "[có bài bị ẩn]")],
            [split])
    s.gap(22)
    s.msg("S", "UI", "evidence", "return")
    s.msg("AI", "S", "SSE done {mode, warnings}", "return")
    s.msg("S", "UI", "done", "return")
    s.msg("S", "H", "save(lượt đã hoàn tất)", "async")
    s.gap(6)
    s.note("H", "chạy nền, không làm<br>chậm luồng trả lời", width=150, height=40, side="left")
    return s.save()


# ---------------------------------------------------------------- 3.5 deployment

def kien_truc():
    d = Diagram("kien_truc")
    node = ("shape=cube;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;darkOpacity=0.05;darkOpacity2=0.1;"
            f"size=14;direction=south;verticalAlign=top;align=left;spacingLeft=8;spacingTop=4;fontStyle=1;"
            f"fillColor=#F5F5F5;strokeColor={LINE};{FONT}")
    inner = node.replace("#F5F5F5", "#FFFFFF")
    comp = (f"rounded=0;whiteSpace=wrap;html=1;fillColor={FILL};strokeColor={EDGE_FILL};{FONT}"
            "verticalAlign=middle;spacingRight=18;")
    icon = f"shape=component;jettyWidth=8;jettyHeight=4;html=1;fillColor=#FFFFFF;strokeColor={LINE};"
    db = (f"shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=10;fillColor={FILL};"
          f"strokeColor={EDGE_FILL};{FONT}")

    def component(text, x, y, w, h):
        first, *rest = text.split("<br>")
        cid = d.vertex("«component»<br><b>" + first + "</b>" + "".join("<br>" + r for r in rest), x, y, w, h, comp)
        d.vertex("", x + w - 24, y + 6, 16, 18, icon)
        return cid

    d.vertex("«device»<br>Máy người dùng", 20, 20, 320, 185, node)
    d.vertex("«execution environment»<br>Trình duyệt", 40, 75, 270, 115, inner)
    fe = component("Giao diện web<br>React 18 + Vite", 55, 128, 230, 50)
    cloud = d.vertex("«external»<br><b>API mô hình ngôn ngữ</b><br>(tùy chọn)", 620, 45, 240, 120,
                     f"ellipse;shape=cloud;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor={LINE};{FONT}")

    d.vertex("«device»<br>Máy chủ (Docker Compose)", 20, 260, 870, 520, node)
    d.vertex("«container»<br>backend", 40, 315, 300, 165, inner)
    api = component("Spring Boot 3.5 (Java 21)<br>xác thực, nghiệp vụ, quyền xem,<br>giới hạn tần suất", 55, 375,
                    270, 90)
    d.vertex("«container»<br>postgres", 40, 505, 300, 125, inner)
    pg = d.vertex("<b>PostgreSQL 16</b><br>(Flyway)", 190, 555, 120, 62, db)
    d.vertex("«container»<br>mailpit", 40, 650, 300, 115, inner)
    mail = component("Mailpit<br>(thư OTP)", 120, 700, 200, 50)
    d.vertex("«volume»", 380, 625, 170, 140, inner)
    files = d.vertex("Kho ảnh<br>(ổ đĩa, qua /files)", 400, 685, 130, 55,
                     f"shape=folder;tabWidth=40;tabHeight=12;tabPosition=left;whiteSpace=wrap;html=1;"
                     f"fillColor={FILL};strokeColor={EDGE_FILL};{FONT}")
    d.vertex("«container»<br>ai-service", 580, 315, 290, 450, inner)
    ai = component("ai-service (FastAPI)<br>truy hồi, ràng buộc, cảnh báo, gợi ý bài,<br>gợi ý giá, sinh câu trả lời", 595, 375,
                   260, 90)
    idx = d.vertex("<b>SQLite</b><br>chỉ mục, vector, phiên", 600, 520, 150, 72, db)
    enc = component("Mã hóa chạy trên CPU<br>MiniLM đa ngữ, CLIP", 600, 640, 250, 60)

    link(d, fe, "B", 250, api, "T", 250, DEPEND, "HTTPS: REST, SSE, WebSocket", label_pos=-0.4)
    link(d, api, "B", 250, pg, "T", 250, DEPEND, "JDBC / JPA", label_pos=-0.55)
    link(d, api, "L", 451, mail, "L", 725, DEPEND, "SMTP", lanes=[("x", 30)])
    link(d, api, "R", 455, files, "T", 439, DEPEND, lanes=[("x", 439)])
    across(d, api, ai, DEPEND, "HTTP nội bộ (X-AI-Token)", at=395)
    across(d, ai, api, DEPEND, "tải ảnh qua /files", at=428)
    link(d, ai, "B", 675, idx, "T", 675, DEPEND)
    link(d, ai, "B", 832, enc, "T", 832, DEPEND)
    link(d, ai, "T", 740, cloud, "B", 740, DEPEND + "dashed=1;", "HTTPS khi có khóa", label_pos=0.5)
    return d.save()


# ---------------------------------------------------------------- 3.10 database tables (crow's foot)

def table(d, name, rows, x, y, width=245):
    """rows: (key, column, type); key is 'PK', 'FK', 'PK,FK' or ''."""
    body = "".join(
        f'<tr><td style="width:40px;padding:0px 4px;color:#555555;">{k}</td>'
        f'<td style="padding:0px 4px;{"text-decoration:underline;" if "PK" in k else ""}">{col}</td>'
        f'<td style="padding:0px 6px 0px 4px;color:#555555;text-align:right;">{typ}</td></tr>' for k, col, typ in rows)
    label = (f'<div style="text-align:center;padding:4px 0px;"><b>{name}</b></div>'
             f'<hr size="1" style="border-style:solid;margin:0px;">'
             f'<table style="width:100%;font-size:11px;border-collapse:collapse;">{body}</table>')
    return d.vertex(label, x, y, width, 28 + ROW_H * len(rows) + 10,
                    f"verticalAlign=top;align=left;overflow=fill;html=1;whiteSpace=wrap;rounded=0;fillColor={FILL};"
                    f"strokeColor={EDGE_FILL};{FONT}")


def crow(parent_end="ERmandOne", child_end="ERzeroToMany"):
    return f"html=1;rounded=0;strokeColor={LINE};endSize=12;startSize=12;startArrow={parent_end};endArrow={child_end};"


def csdl():
    d = Diagram("csdl")
    T = {}
    T["gm"] = table(d, "group_members", [("PK,FK", "group_id", "bigint"), ("PK,FK", "user_id", "bigint"),
                                         ("", "role", "varchar(20)")], 20, 20)
    T["groups"] = table(d, "groups", [("PK", "id", "bigserial"), ("", "name", "varchar(100)"),
                                      ("", "privacy", "varchar(20)"), ("FK", "owner_id", "bigint")], 680, 20)
    T["users"] = table(d, "users", [("PK", "id", "bigserial"), ("", "email", "varchar(255)"),
                                    ("", "password_hash", "varchar(255)"), ("", "full_name", "varchar(100)"),
                                    ("", "role", "varchar(20)"), ("", "status", "varchar(20)")], 20, 170)
    T["saved"] = table(d, "saved_posts", [("PK,FK", "user_id", "bigint"), ("PK,FK", "post_id", "bigint"),
                                          ("", "created_at", "timestamptz")], 370, 215)
    T["react"] = table(d, "post_reactions", [("PK,FK", "post_id", "bigint"), ("PK,FK", "user_id", "bigint"),
                                             ("", "type", "varchar(20)"), ("", "created_at", "timestamptz")], 370, 320)
    T["comments"] = table(d, "comments", [("PK", "id", "bigserial"), ("FK", "post_id", "bigint"),
                                          ("FK", "user_id", "bigint"), ("FK", "parent_id", "bigint"),
                                          ("", "content", "varchar(1000)")], 370, 425)
    T["sales"] = table(d, "post_sales", [("PK,FK", "post_id", "bigint"), ("FK", "buyer_id", "bigint"),
                                         ("", "created_at", "timestamptz")], 370, 560)
    T["posts"] = table(d, "posts", [("PK", "id", "bigserial"), ("FK", "author_id", "bigint"),
                                    ("FK", "group_id", "bigint"), ("FK", "category_id", "bigint"),
                                    ("FK", "brand_id", "bigint"), ("FK", "model_id", "bigint"),
                                    ("", "title", "varchar(200)"), ("", "description", "text"),
                                    ("", "price", "bigint"), ("", "condition", "varchar(20)"),
                                    ("", "specs", "jsonb"), ("", "visibility", "varchar(20)"),
                                    ("", "status", "varchar(20)"), ("", "reaction_count", "int"),
                                    ("", "deleted_at", "timestamptz")], 680, 170)
    T["cat"] = table(d, "categories", [("PK", "id", "bigserial"), ("", "name", "varchar(100)"),
                                       ("", "slug", "varchar(100)"), ("", "is_active", "boolean")], 985, 110)
    T["model"] = table(d, "product_models", [("PK", "id", "bigserial"), ("FK", "brand_id", "bigint"),
                                             ("FK", "category_id", "bigint"), ("", "name", "varchar(150)")], 985, 240)
    T["brand"] = table(d, "brands", [("PK", "id", "bigserial"), ("", "name", "varchar(100)")], 985, 365)
    T["img"] = table(d, "post_images", [("PK", "id", "bigserial"), ("FK", "post_id", "bigint"),
                                        ("", "url", "varchar(500)"), ("", "sort_order", "smallint")], 985, 470)
    T["aconv"] = table(d, "ai_conversations", [("PK,FK", "owner_id", "bigint"), ("PK", "session_id", "varchar(128)"),
                                               ("", "title", "varchar(120)"), ("", "updated_at", "timestamptz")],
                       20, 330)
    T["turns"] = table(d, "ai_turns", [("PK", "id", "bigserial"), ("FK", "owner_id", "bigint"),
                                       ("FK", "session_id", "varchar(128)"), ("", "message", "varchar(4000)"),
                                       ("", "constraints", "jsonb"), ("", "results", "jsonb"),
                                       ("", "evidence", "jsonb"), ("", "answer", "text"), ("", "mode", "varchar(32)"),
                                       ("", "warnings", "jsonb")], 20, 460)
    T["kd"] = table(d, "knowledge_documents", [("PK", "id", "bigserial"), ("", "title", "varchar(200)"),
                                               ("", "content", "text"), ("FK", "created_by", "bigint"),
                                               ("", "indexed_at", "timestamptz")], 370, 680)

    down(d, T["users"], T["gm"], crow())
    across(d, T["groups"], T["gm"], crow(), at=60)
    down(d, T["groups"], T["posts"], crow("ERzeroToOne"))
    across(d, T["users"], T["posts"], crow(), at=182)
    # users -> join tables: rows that face each other are joined straight; the others run in lanes whose order keeps
    # the lines from crossing (the highest table gets the lane nearest to it).
    for key, exit_y, lane in (("saved", 205, 342), ("react", 225, 327), ("comments", 245, 312), ("sales", 265, 297)):
        link(d, T["users"], "R", exit_y, T[key], "L", center_y(T[key]), crow(), lanes=[("x", lane)])
    across(d, T["posts"], T["saved"], crow(), at=center_y(T["saved"]))
    across(d, T["posts"], T["react"], crow(), at=center_y(T["react"]))
    for key, exit_y, lane, end in (("comments", 372, 640, "ERzeroToMany"), ("sales", 392, 656, "ERzeroToOne")):
        link(d, T["posts"], "L", exit_y, T[key], "R", center_y(T[key]), crow(child_end=end), lanes=[("x", lane)])
    across(d, T["cat"], T["posts"], crow(), at=190)
    across(d, T["model"], T["posts"], crow("ERzeroToOne"), at=300)
    across(d, T["brand"], T["posts"], crow(), at=392)
    down(d, T["cat"], T["model"], crow())
    down(d, T["brand"], T["model"], crow())
    link(d, T["posts"], "B", 880, T["img"], "L", center_y(T["img"]), crow(), lanes=[("x", 880)])
    down(d, T["users"], T["aconv"], crow())
    down(d, T["aconv"], T["turns"], crow())
    link(d, T["users"], "L", 268, T["kd"], "L", 730, crow("ERzeroToOne"), lanes=[("x", 8)])
    return d.save()


# ---------------------------------------------------------------- 3.13 / 3.14 design classes

def thuc_the_thiet_ke_ban_hang():
    d = Diagram("thuc_the_thiet_ke_ban_hang")
    user = uml_class(d, "User", ["-id : Long", "-email : String", "-passwordHash : String", "-fullName : String",
                                 "-role : UserRole", "-status : UserStatus", "-ratingAvg : BigDecimal",
                                 "-createdAt : Instant"], 20, 230, width=200)
    saved = uml_class(d, "SavedPost", ["-userId : Long", "-postId : Long", "-createdAt : Instant"], 320, 60,
                      stereotype="bảng saved_posts", width=190)
    react = uml_class(d, "PostReaction", ["-postId : Long", "-userId : Long", "-type : String", "-createdAt : Instant"],
                      320, 200, stereotype="bảng post_reactions", width=190)
    comment = uml_class(d, "Comment", ["-id : Long", "-postId : Long", "-userId : Long", "-parentId : Long",
                                       "-content : String", "-deletedAt : Instant"], 320, 360, width=190)
    sale = uml_class(d, "PostSale", ["-postId : Long", "-buyerId : Long", "-createdAt : Instant"], 320, 540,
                     stereotype="bảng post_sales", width=190)
    post = uml_class(d, "Post", ["-id : Long", "-authorId : Long", "-groupId : Long", "-categoryId : Long",
                                 "-brandId : Long", "-modelId : Long", "-title : String", "-description : String",
                                 "-price : long", "-condition : PostCondition", "-specs : Map<String, Object>",
                                 "-visibility : PostVisibility", "-status : PostStatus", "-viewCount : int",
                                 "-saveCount : int", "-reactionCount : int", "-deletedAt : Instant"], 580, 130,
                     width=230)
    image = uml_class(d, "PostImage", ["-id : Long", "-postId : Long", "-url : String", "-thumbnailUrl : String",
                                       "-sortOrder : short"], 620, 560, width=200)
    cat = uml_class(d, "Category", ["-id : Long", "-name : String", "-slug : String", "-parentId : Long",
                                    "-active : boolean"], 890, 130, width=180)
    model = uml_class(d, "ProductModel", ["-id : Long", "-brandId : Long", "-categoryId : Long", "-name : String",
                                          "-releaseYear : Short"], 890, 280, width=180)
    brand = uml_class(d, "Brand", ["-id : Long", "-name : String", "-logoUrl : String", "-active : boolean"], 890, 440,
                      width=180)

    link(d, user, "T", 120, post, "T", 695, name="author", mults=("1", "0..*"), lanes=[("y", 25)])
    link(d, user, "R", 240, saved, "L", center_y(saved), mults=("1", "0..*"), lanes=[("x", 270)])
    across(d, user, react, mults=("1", "0..*"), at=center_y(react))
    link(d, user, "R", 370, comment, "L", 426, mults=("1", "0..*"), lanes=[("x", 270)])
    link(d, user, "R", 382, sale, "L", center_y(sale), name="buyer", mults=("1", "0..*"), lanes=[("x", 250)])
    link(d, post, "L", 145, saved, "R", center_y(saved), mults=("1", "0..*"), lanes=[("x", 545)])
    across(d, post, react, mults=("1", "0..*"), at=center_y(react))
    across(d, post, comment, mults=("1", "0..*"))
    link(d, post, "B", 592, sale, "R", center_y(sale), mults=("1", "0..1"), lanes=[("x", 592)])
    down(d, post, image, COMPOSE, mults=("1", "1..10"))
    across(d, cat, post, mults=("1", "0..*"))
    across(d, model, post, mults=("0..1", "0..*"))
    link(d, brand, "L", 490, post, "R", 415, mults=("1", "0..*"), lanes=[("x", 850)])
    down(d, cat, model, mults=("1", "0..*"))
    down(d, brand, model, mults=("1", "0..*"))
    return d.save()


def thuc_the_thiet_ke_xa_hoi_tu_van():
    d = Diagram("thuc_the_thiet_ke_xa_hoi_tu_van")
    group = uml_class(d, "Group", ["-id : Long", "-name : String", "-privacy : String", "-autoApprove : boolean",
                                   "-ownerId : Long", "-status : String"], 20, 20, stereotype="bảng groups",
                      width=190)
    gm = uml_class(d, "GroupMember", ["-groupId : Long", "-userId : Long", "-role : GroupRole", "-joinedAt : Instant"],
                   300, 40, stereotype="bảng group_members", width=200)
    follow = uml_class(d, "Follow", ["-followerId : Long", "-followingId : Long"], 590, 40, stereotype="bảng follows",
                       width=190)
    rating = uml_class(d, "UserRating", ["-id : Long", "-raterId : Long", "-rateeId : Long", "-stars : short",
                                         "-comment : String"], 20, 270, stereotype="bảng user_ratings", width=190)
    user = uml_class(d, "User", ["-id : Long", "-fullName : String"], 320, 300, width=180)
    conv = uml_class(d, "Conversation", ["-id : Long", "-user1Id : Long", "-user2Id : Long",
                                         "-lastMessageAt : Instant"], 610, 270, stereotype="bảng conversations",
                     width=200)
    msg = uml_class(d, "Message", ["-id : Long", "-conversationId : Long", "-senderId : Long", "-type : String",
                                   "-content : String", "-postId : Long", "-readAt : Instant"], 610, 450,
                    stereotype="bảng messages", width=200)
    report = uml_class(d, "Report", ["-id : Long", "-reporterId : Long", "-targetType : String", "-targetId : Long",
                                     "-reason : String", "-status : String"], 20, 480, stereotype="bảng reports",
                       width=190)
    aconv = uml_class(d, "AiConversation", ["-ownerId : Long", "-sessionId : String", "-title : String",
                                            "-updatedAt : Instant"], 310, 500, stereotype="bảng ai_conversations",
                      width=200)
    turn = uml_class(d, "AiTurn", ["-id : Long", "-ownerId : Long", "-sessionId : String", "-message : String",
                                   "-constraints : JSON", "-results : JSON", "-evidence : JSON", "-answer : String",
                                   "-mode : String", "-warnings : JSON"], 310, 700, stereotype="bảng ai_turns",
                     width=200)
    kd = uml_class(d, "KnowledgeDocument", ["-id : Long", "-title : String", "-content : String", "-createdBy : Long",
                                            "-indexedAt : Instant"], 610, 700, stereotype="bảng knowledge_documents",
                   width=200)

    across(d, group, gm, COMPOSE, mults=("1", "1..*"))
    down(d, user, gm, mults=("1", "0..*"))
    link(d, user, "T", 473, follow, "B", center_x(follow), name="follower, following", mults=("1", "0..*"),
         lanes=[("y", 200)])
    across(d, user, rating, name="rater, ratee", mults=("1", "0..*"))
    across(d, user, conv, mults=("2", "0..*"))
    down(d, conv, msg, COMPOSE, mults=("1", "0..*"))
    link(d, user, "L", 362, report, "R", 553, name="reporter", mults=("1", "0..*"), lanes=[("x", 265)])
    down(d, user, aconv, mults=("1", "0..*"))
    down(d, aconv, turn, COMPOSE, mults=("1", "0..*"))
    link(d, user, "B", 482, kd, "L", 765, name="createdBy", mults=("0..1", "0..*"),
         lanes=[("y", 470), ("x", 560)])
    return d.save()


DIAGRAMS = [uc_tong_quat, uc_tro_ly, lop_phan_tich, tt_hoi_tro_ly_phan_tich, kien_truc, csdl,
            thuc_the_thiet_ke_ban_hang, thuc_the_thiet_ke_xa_hoi_tu_van, tt_chat_thiet_ke]


def export(path):
    png = path.with_suffix(".png")
    subprocess.run([str(DRAWIO), "--export", "--format", "png", "--scale", "2", "--border", "20",
                    "--output", str(png), str(path)], check=True, capture_output=True)
    return png


def main(names=None):
    for fn in DIAGRAMS:
        if not names or fn.__name__ in names:
            print("exported", export(fn()).name)


if __name__ == "__main__":
    main(sys.argv[1:])

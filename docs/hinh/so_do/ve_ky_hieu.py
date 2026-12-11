# -*- coding: utf-8 -*-
"""Bộ vẽ sơ đồ luồng đơn giản: một màu chính (đen xám), một màu nhấn cho kho dữ liệu, mỗi loại thành phần một hình riêng.

Ký hiệu:
  actor    thao tác của người dùng (hình viên thuốc, có biểu tượng người)
  proc     bước xử lý (hình chữ nhật)
  model    mô hình AI (hình lục giác)
  decision rẽ nhánh (hình thoi)
  data     dữ liệu trả về (hình bình hành)
  ui       màn hình giao diện (khung cửa sổ)
  cylinder kho dữ liệu (hình trụ)
Nét đứt = dự phòng hoặc chỉ khi có ảnh. Dòng có biểu tượng trụ nhỏ = bảng trong kho Store mà bước đó đọc hoặc ghi.
"""
from ve_engine import OUT, FONT, esc, wrap, to_png

INK, GREY, LIGHT, ACC = "#1f2937", "#6b7280", "#f3f4f6", "#1d4ed8"
T, BD, ST = 22, 18, 17
LT, LB, LS = 28, 24, 23

parts, pos, kind = [], {}, {}


def reset():
    parts.clear()
    pos.clear()
    kind.clear()


def _w(kind_, w):
    """Bề rộng chữ dùng được trong từng hình."""
    return {"proc": w - 36, "model": w - 90, "data": w - 80, "ui": w - 36, "actor": w - 104,
            "decision": w * 0.52}[kind_]


def _need(k, w, title, body, store):
    tw = _w(k, w)
    tl = wrap(title, tw, T)
    bl = [x for b in body for x in wrap(b, tw, BD)]
    sl = [x for x in wrap(store, tw - 22, ST)] if store else []
    extra = 36 if k == "ui" else 0
    return tl, bl, sl, len(tl) * LT + len(bl) * LB + len(sl) * LS + 30 + extra


def mini_db(x, y):
    parts.append(f'<path d="M{x},{y + 4} a7,3 0 0 1 14,0 v10 a7,3 0 0 1 -14,0 z" fill="#fff" stroke="{ACC}" stroke-width="1.6"/>'
                 f'<path d="M{x},{y + 4} a7,3 0 0 0 14,0" fill="none" stroke="{ACC}" stroke-width="1.6"/>')


def person(cx, cy, r=1.0):
    parts.append(f'<circle cx="{cx}" cy="{cy - 11 * r}" r="{7 * r}" fill="none" stroke="{INK}" stroke-width="2"/>'
                 f'<path d="M{cx - 14 * r},{cy + 16 * r} Q{cx - 14 * r},{cy + 1 * r} {cx},{cy + 1 * r} '
                 f'Q{cx + 14 * r},{cy + 1 * r} {cx + 14 * r},{cy + 16 * r}" fill="none" stroke="{INK}" stroke-width="2"/>')


def shape(k, x, y, w, h, dashed):
    dash = ' stroke-dasharray="8 6"' if dashed else ""
    st = f'fill="#fff" stroke="{INK}" stroke-width="2"{dash}'
    if k in ("proc",):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" {st}/>')
    elif k == "actor":
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(h / 2, 34)}" {st}/>')
        person(x + 38, y + h / 2)
    elif k == "model":
        a = 26
        pts = f"{x + a},{y} {x + w - a},{y} {x + w},{y + h / 2} {x + w - a},{y + h} {x + a},{y + h} {x},{y + h / 2}"
        parts.append(f'<polygon points="{pts}" {st}/>')
    elif k == "decision":
        pts = f"{x + w / 2},{y} {x + w},{y + h / 2} {x + w / 2},{y + h} {x},{y + h / 2}"
        parts.append(f'<polygon points="{pts}" {st}/>')
    elif k == "data":
        s = 24
        pts = f"{x + s},{y} {x + w},{y} {x + w - s},{y + h} {x},{y + h}"
        parts.append(f'<polygon points="{pts}" {st}/>')
    elif k == "ui":
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" {st}/>')
        parts.append(f'<line x1="{x}" y1="{y + 30}" x2="{x + w}" y2="{y + 30}" stroke="{INK}" stroke-width="1.6"/>')
        for i in range(3):
            parts.append(f'<circle cx="{x + 18 + i * 16}" cy="{y + 15}" r="4.5" fill="none" stroke="{INK}" stroke-width="1.5"/>')


def row(y, specs, min_h=0):
    """specs: (id, loại, x, w, tiêu đề, [mô tả], nét đứt?, dòng Store, cao tối thiểu). Các hình cùng hàng canh giữa theo chiều dọc."""
    laid = []
    for s in specs:
        cid, k, x, w, title, body, dashed, store = s[:8]
        mh = s[8] if len(s) > 8 else 0
        tl, bl, sl, need = _need(k, w, title, body, store)
        laid.append((s, tl, bl, sl, max(need, mh, 90 if k == "decision" else 0)))
    rh = max([min_h] + [n[4] for n in laid])
    for (s, tl, bl, sl, h) in laid:
        cid, k, x, w, title, body, dashed, store = s[:8]
        top = y + (rh - h) / 2
        pos[cid], kind[cid] = (x, top, w, h), k
        shape(k, x, top, w, h, dashed)
        if k == "actor":
            tx, anchor, cx0 = x + 74, "start", x + 74
        elif k == "decision":
            tx, anchor, cx0 = x + w / 2, "middle", x + w / 2
        elif k in ("model", "data"):
            tx, anchor, cx0 = x + w / 2, "middle", x + w / 2
        else:
            tx, anchor, cx0 = x + w / 2, "middle", x + w / 2
        total = len(tl) * LT + len(bl) * LB + len(sl) * LS
        body_top = top + (30 if k == "ui" else 0)
        avail = h - (30 if k == "ui" else 0)
        ty = body_top + (avail - total) / 2 + 21
        for line in tl:
            parts.append(f'<text x="{tx}" y="{ty}" font-size="{T}" font-weight="bold" fill="#111827" text-anchor="{anchor}">{esc(line)}</text>')
            ty += LT
        for line in bl:
            parts.append(f'<text x="{tx}" y="{ty - 1}" font-size="{BD}" fill="{GREY}" text-anchor="{anchor}">{esc(line)}</text>')
            ty += LB
        for i, line in enumerate(sl):
            if anchor == "middle":
                tw = len(line) * ST * 0.5
                lx = tx - tw / 2 + (11 if i == 0 else 0)
                dbx = lx - 20
            else:
                lx, dbx = tx + (22 if i == 0 else 0), tx
            if i == 0:
                mini_db(dbx, ty - 17)
            parts.append(f'<text x="{lx}" y="{ty - 1}" font-size="{ST}" fill="{ACC}" font-style="italic" text-anchor="start">{esc(line)}</text>')
            ty += LS
    return rh


def edge(cid, side, f=0.5):
    x, y, w, h = pos[cid]
    k = kind[cid]
    if k == "data" and side in ("l", "r"):
        return (x + 24 * (1 - f), y + h * f) if side == "l" else (x + w - 24 * f, y + h * f)
    if k == "decision":
        return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y), "b": (x + w / 2, y + h)}[side]
    return {"l": (x, y + h * f), "r": (x + w, y + h * f), "t": (x + w * f, y), "b": (x + w * f, y + h)}[side]


def arrow(points, color=INK, dashed=False, head=True, width=2.2):
    path = "M" + " L".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="8 6"' if dashed else ""
    mk = f' marker-end="url(#h{color[1:]})"' if head else ""
    parts.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}"{dash}{mk}/>')


def label(x, y, text, color=INK, anchor="middle", size=17):
    w = len(text) * size * 0.5 + 10
    x0 = x - w / 2 if anchor == "middle" else (x - 3 if anchor == "start" else x - w)
    parts.append(f'<rect x="{x0}" y="{y - size}" width="{w}" height="{size + 6}" fill="#ffffffe6"/>')
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{esc(text)}</text>')


def cylinder(x, y, w, h, title, lines, color=ACC):
    ry = 20
    c = color
    parts.append(f'<ellipse cx="{x + w / 2}" cy="{y + h - ry}" rx="{w / 2}" ry="{ry}" fill="#fff" stroke="{c}" stroke-width="2.4"/>')
    parts.append(f'<rect x="{x}" y="{y + ry}" width="{w}" height="{h - 2 * ry}" fill="#fff"/>')
    parts.append(f'<line x1="{x}" y1="{y + ry}" x2="{x}" y2="{y + h - ry}" stroke="{c}" stroke-width="2.4"/>')
    parts.append(f'<line x1="{x + w}" y1="{y + ry}" x2="{x + w}" y2="{y + h - ry}" stroke="{c}" stroke-width="2.4"/>')
    parts.append(f'<ellipse cx="{x + w / 2}" cy="{y + ry}" rx="{w / 2}" ry="{ry}" fill="#fff" stroke="{c}" stroke-width="2.4"/>')
    ty = y + 2 * ry + 26
    parts.append(f'<text x="{x + w / 2}" y="{ty}" font-size="26" font-weight="bold" fill="{c}" text-anchor="middle">{esc(title)}</text>')
    for line in lines:
        ty += 28
        parts.append(f'<text x="{x + w / 2}" y="{ty}" font-size="{BD}" fill="{GREY}" text-anchor="middle">{esc(line)}</text>')


def band(W, y, h, title):
    parts.insert(0, f'<rect x="24" y="{y}" width="{W - 48}" height="{h}" rx="14" fill="{LIGHT}"/>')
    parts.append(f'<text x="48" y="{y + 36}" font-size="22" font-weight="bold" fill="{INK}">{esc(title)}</text>')


def legend(W, y=24):
    """Chú thích ký hiệu, hai hàng ở góc phải trên."""
    items = [("actor", "Thao tác người dùng"), ("proc", "Bước xử lý"), ("model", "Mô hình AI"), ("decision", "Rẽ nhánh"),
             ("data", "Dữ liệu trả về"), ("ui", "Màn hình"), ("db", "Kho dữ liệu"), ("dash", "Dự phòng / chỉ khi có ảnh")]
    x0, colw, rowh = W - 1010, 250, 42
    for i, (k, text) in enumerate(items):
        x, yy = x0 + (i % 4) * colw, y + (i // 4) * rowh
        if k == "db":
            parts.append(f'<path d="M{x},{yy + 6} a13,5 0 0 1 26,0 v14 a13,5 0 0 1 -26,0 z" fill="#fff" stroke="{ACC}" stroke-width="2"/>'
                         f'<path d="M{x},{yy + 6} a13,5 0 0 0 26,0" fill="none" stroke="{ACC}" stroke-width="2"/>')
        elif k == "dash":
            parts.append(f'<rect x="{x}" y="{yy + 3}" width="28" height="20" rx="3" fill="#fff" stroke="{INK}" stroke-width="2" stroke-dasharray="5 3"/>')
        elif k == "actor":
            parts.append(f'<rect x="{x - 2}" y="{yy + 1}" width="34" height="24" rx="12" fill="#fff" stroke="{INK}" stroke-width="2"/>')
            person(x + 9, yy + 13, 0.5)
        elif k == "ui":
            parts.append(f'<rect x="{x}" y="{yy + 3}" width="28" height="20" rx="3" fill="#fff" stroke="{INK}" stroke-width="2"/>'
                         f'<line x1="{x}" y1="{yy + 9}" x2="{x + 28}" y2="{yy + 9}" stroke="{INK}" stroke-width="1.6"/>')
        else:
            shape_k = {"proc": f'<rect x="{x}" y="{yy + 3}" width="28" height="20" rx="3"',
                       "model": f'<polygon points="{x + 6},{yy + 3} {x + 22},{yy + 3} {x + 28},{yy + 13} {x + 22},{yy + 23} {x + 6},{yy + 23} {x},{yy + 13}"',
                       "decision": f'<polygon points="{x + 14},{yy + 1} {x + 28},{yy + 13} {x + 14},{yy + 25} {x},{yy + 13}"',
                       "data": f'<polygon points="{x + 7},{yy + 3} {x + 30},{yy + 3} {x + 23},{yy + 23} {x},{yy + 23}"'}[k]
            parts.append(f'{shape_k} fill="#fff" stroke="{INK}" stroke-width="2"/>')
        parts.append(f'<text x="{x + 40}" y="{yy + 20}" font-size="16" fill="#111827">{esc(text)}</text>')


def finish(name, W, H):
    cols = {INK, ACC}
    markers = "".join(f'<marker id="h{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" '
                      f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in cols)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">'
           f'<defs>{markers}</defs><rect width="{W}" height="{H}" fill="#fff"/>' + "".join(parts) + "</svg>")
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
    to_png(name, W, H)
    print("xong", name, W, H)

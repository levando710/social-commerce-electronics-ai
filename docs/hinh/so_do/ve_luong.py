# -*- coding: utf-8 -*-
"""Hàm vẽ dùng chung cho sơ đồ theo luồng (băng, thẻ, mũi tên, hình trụ Store). Bản sao của phần đầu
ve_chatbox_theo_luong.py để sơ đồ gợi ý dùng lại; mỗi sơ đồ chạy một lần trong một tiến trình."""
from ve_engine import *

W = 2100
T, BD, ST = 24, 19, 18          # cỡ chữ: tiêu đề, mô tả, dòng Store
LT, LB, LS = 30, 25, 24         # cao dòng
CYAN, CYAN_BG = "#0e7490", "#e6f6fa"
INK = "#334155"
parts, pos = [], {}
colors_used = {INK, CYAN, BLUE, TEAL, BROWN, PURPLE, DARK, PINK, SLATE}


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




def finish(name, bands_end):
    H = int(bands_end + 24)
    markers = "".join(f'<marker id="h{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" '
                      f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in colors_used)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">'
           f'<defs>{markers}</defs><rect width="{W}" height="{H}" fill="#fff"/>' + "".join(parts) + "</svg>")
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
    to_png(name, W, H)
    print("xong", name, W, H)

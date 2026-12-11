# -*- coding: utf-8 -*-
"""Bộ vẽ sơ đồ làn ngang dùng chung (SVG rồi chụp PNG bằng Chrome/Edge). Dùng bởi ve_pipeline_chi_tiet.py và
docs/hinh/bao_cao/ve_so_do_bao_cao.py.

Vẽ lại 5 sơ đồ pipeline chi tiết theo mẫu "Pipeline tổng thể" (làn ngang, thẻ có vạch màu, mũi tên khuỷu).

Chạy:  python -X utf8 docs/hinh/so_do/ve_pipeline_chi_tiet.py
Ra: 1_lap_chi_muc, 2_tro_ly, 3_canh_bao, 4_goi_y_bai, 5_goi_y_gia (.svg và .png), đè lên bản cũ.
Nội dung khớp mã ai-service; công thức được nói bằng lời, số cụ thể xem ở slide và báo cáo.
"""
import shutil
import subprocess
import tempfile
import textwrap
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent
FONT = "Segoe UI, Arial, sans-serif"
BLUE, TEAL, BROWN, PURPLE, PINK, DARK, SLATE = ("#1d4ed8", "#0f766e", "#b45309", "#6d28d9", "#be185d", "#111827",
                                                "#334155")
BG = {BLUE: "#e8eefc", TEAL: "#e4f5f1", BROWN: "#fff6e5", PURPLE: "#efeafd", PINK: "#fdeaf2", DARK: "#eef0f4",
      SLATE: "#eef1f5"}
TITLE_PX, BODY_PX = 21, 17
LABEL_W, LEFT, GAP_X, GAP_Y, PAD = 100, 24, 40, 46, 24
STORE_GUTTER, STORE_W = 250, 96


def to_png(name, width, height, out=OUT):
    exe = next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if Path(p).exists()),
               shutil.which("chrome") or shutil.which("msedge"))
    if not exe:
        print("Không thấy Chrome/Edge, chỉ có file SVG.")
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--user-data-dir={profile}", f"--window-size={width},{height}",
                        f"--screenshot={out / (name + '.png')}", (out / f"{name}.svg").as_uri()],
                       check=True, capture_output=True, timeout=90)


def esc(s):
    return escape(s, quote=False)


def wrap(text, width_px, size):
    chars = max(8, int(width_px / (size * 0.52)))
    lines = []
    for piece in text.split("\n"):
        lines += textwrap.wrap(piece, chars, break_long_words=False) or [""]
    return lines


class Diagram:
    def __init__(self, name, width, title, subtitle, legend=None, out_dir=OUT, plain=False, store=None):
        self.name, self.W, self.title, self.subtitle, self.legend = name, width, title, subtitle, legend or []
        self.out_dir, self.plain = Path(out_dir), plain
        self.lanes, self.links, self.pos = [], [], {}
        self.store, self.db_links = store, []

    def lane(self, label, color, rows):
        """rows: danh sách hàng; mỗi hàng là danh sách thẻ (id, tiêu đề, mô tả, nét đứt?)."""
        self.lanes.append((label, SLATE if self.plain else color, rows))

    def link(self, a, b, color=None, dashed=False, label=None):
        self.links.append((a, b, color, dashed, label))

    def db(self, anchor, label, mode="read", dy=0):
        """Mũi tên ngang từ làn chứa thẻ `anchor` sang khung kho dữ liệu bên phải.
        mode: read (kho → làn), write (làn → kho), both. dy: lệch dọc so với tâm thẻ."""
        self.db_links.append((anchor, label, mode, dy))

    # ------------------------------------------------------------------ vẽ
    def render(self):
        W, parts = self.W, []
        side = (STORE_GUTTER + STORE_W) if self.store else 0
        inner_x, inner_w = LEFT + LABEL_W + 16, W - (LEFT + LABEL_W + 16) - LEFT - side
        y = 138
        lane_boxes = []
        for label, color, rows in self.lanes:
            row_layout, top = [], y + PAD
            for row in rows:
                n = len(row)
                w = (inner_w - 2 * PAD - (n - 1) * GAP_X) / n
                need = 0
                for card in row:
                    t = wrap(card[1], w - 50, TITLE_PX)
                    b = wrap(card[2], w - 50, BODY_PX) if card[2] else []
                    need = max(need, len(t) * 27 + len(b) * 22 + 34)
                row_layout.append((top, max(need, 84), w, row))
                top += max(need, 84) + GAP_Y
            lane_h = max(top - GAP_Y + PAD - y, len(label) * 12.5 + 36)
            lane_boxes.append((y, lane_h, label, color, row_layout))
            y += lane_h + 24
        H = y + 10
        # tiêu đề
        parts.append(f'<text x="{LEFT}" y="60" font-size="42" font-weight="bold" fill="#0f172a">{esc(self.title)}</text>')
        parts.append(f'<text x="{LEFT}" y="100" font-size="22" fill="#475569">{esc(self.subtitle)}</text>')
        lx = W - LEFT
        for label, color, dashed in reversed(self.legend):
            lx -= 34 + len(label) * 10.5
            dash_attr = ' stroke-dasharray="5 3"' if dashed else ""
            fill_attr = "#fff" if dashed else color
            parts.append(f'<rect x="{lx}" y="34" width="20" height="20" fill="{fill_attr}" '
                         f'stroke="{color}" stroke-width="2"{dash_attr}/>')
            parts.append(f'<text x="{lx + 28}" y="51" font-size="18" fill="#111827">{esc(label)}</text>')
            lx -= 22
        # làn và thẻ
        for ly, lh, label, color, row_layout in lane_boxes:
            parts.append(f'<rect x="{LEFT}" y="{ly}" width="{LABEL_W}" height="{lh}" rx="14" fill="{color}"/>')
            cx, cy = LEFT + LABEL_W / 2, ly + lh / 2
            parts.append(f'<text x="{cx}" y="{cy}" font-size="21" font-weight="bold" fill="#fff" text-anchor="middle" '
                         f'dominant-baseline="middle" transform="rotate(-90 {cx} {cy})" letter-spacing="1">{esc(label)}</text>')
            parts.append(f'<rect x="{inner_x}" y="{ly}" width="{inner_w}" height="{lh}" rx="14" fill="{BG[color]}"/>')
            for top, rh, w, row in row_layout:
                for i, (cid, title, body, *rest) in enumerate(row):
                    dashed = bool(rest and rest[0])
                    x = inner_x + PAD + i * (w + GAP_X)
                    self.pos[cid] = (x, top, w, rh, color)
                    parts += self._card(x, top, w, rh, color, title, body, dashed)
        # kho dữ liệu bên phải: khung dọc và các mũi tên ngang từ làn
        if self.store and self.db_links:
            sx0, sx1 = inner_x + inner_w, W - LEFT - STORE_W
            ys = []
            for anchor, label, mode, dy in self.db_links:
                _, ty, _, th, _ = self.pos[anchor]
                ys.append(ty + th / 2 + dy)
            lanes_hit = [(ly, lh) for ly, lh, *_ in lane_boxes if any(ly <= y <= ly + lh for y in ys)]
            top, bottom = min(l[0] for l in lanes_hit), max(l[0] + l[1] for l in lanes_hit)
            px, pw = W - LEFT - STORE_W, STORE_W
            parts.append(f'<rect x="{px}" y="{top}" width="{pw}" height="{bottom - top}" rx="14" fill="#e6f6fa" '
                         f'stroke="#0e7490" stroke-width="2.2"/>')
            cx, cy = px + pw / 2, (top + bottom) / 2
            parts.append(f'<text x="{cx}" y="{cy}" font-size="24" font-weight="bold" fill="#0e7490" text-anchor="middle" '
                         f'dominant-baseline="middle" transform="rotate(-90 {cx} {cy})" letter-spacing="1">'
                         f'{esc(self.store)}</text>')
            for (anchor, label, mode, dy), y in zip(self.db_links, ys):
                start = ' marker-start="url(#h0e7490)"' if mode in ("read", "both") else ""
                end = ' marker-end="url(#h0e7490)"' if mode in ("write", "both") else ""
                parts.append(f'<path d="M{sx0},{y} L{sx1},{y}" fill="none" stroke="#0e7490" stroke-width="2.6" '
                             f'stroke-dasharray="9 7"{start}{end}/>')
                parts.append(f'<text x="{(sx0 + sx1) / 2}" y="{y - 8}" font-size="16" font-style="italic" fill="#0e7490" '
                             f'text-anchor="middle">{esc(label)}</text>')
        # mũi tên
        used = set()
        for a, b, color, dashed, label in self.links:
            parts += self._link(a, b, color, dashed, label)
            used.add(color or "#334155")
        colors = {c for _, _, c, _, _ in self.links if c} | {"#334155", "#0e7490", BLUE, TEAL, BROWN, PURPLE, PINK, DARK, SLATE}
        markers = "".join(f'<marker id="h{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" '
                          f'markerHeight="6.5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
                          for c in colors)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
               f'font-family="{FONT}"><defs>{markers}</defs><rect width="{W}" height="{H}" fill="#fff"/>'
               + "".join(parts) + "</svg>")
        (self.out_dir / f"{self.name}.svg").write_text(svg, encoding="utf-8")
        to_png(self.name, W, int(H), self.out_dir)
        print("xong", self.name, W, int(H))

    def _card(self, x, y, w, h, color, title, body, dashed):
        dash = ' stroke-dasharray="9 6"' if dashed else ""
        out = [f'<rect x="{x + 3}" y="{y + 4}" width="{w}" height="{h}" rx="9" fill="#00000014"/>',
               f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#fff" '
               f'stroke="{color if dashed else "#dbe1ea"}" stroke-width="{2 if dashed else 1.4}"{dash}/>',
               f'<rect x="{x}" y="{y + 10}" width="9" height="{h - 20}" rx="3" fill="{color}"/>']
        tl, bl = wrap(title, w - 50, TITLE_PX), (wrap(body, w - 50, BODY_PX) if body else [])
        total = len(tl) * 27 + len(bl) * 22
        top = y + (h - total) / 2 + 20
        for line in tl:
            out.append(f'<text x="{x + 28}" y="{top}" font-size="{TITLE_PX}" font-weight="bold" fill="#111827">{esc(line)}</text>')
            top += 27
        for line in bl:
            out.append(f'<text x="{x + 28}" y="{top - 1}" font-size="{BODY_PX}" fill="#475569">{esc(line)}</text>')
            top += 22
        return out

    def _link(self, a, b, color, dashed, label):
        ax, ay, aw, ah, acolor = self.pos[a]
        bx, by, bw, bh, _ = self.pos[b]
        color = SLATE if self.plain else (color or SLATE)
        if abs(ay - by) < 1:  # cùng hàng
            if ax < bx:
                pts = [(ax + aw, ay + ah / 2), (bx, by + bh / 2)]
            else:
                pts = [(ax, ay + ah / 2), (bx + bw, by + bh / 2)]
            mid = ((pts[0][0] + pts[1][0]) / 2, pts[0][1])
        else:
            sx, sy, tx, ty = ax + aw / 2, ay + ah, bx + bw / 2, by
            if abs(sx - tx) < 2:
                pts = [(sx, sy), (tx, ty)]
            else:
                m = sy + (ty - sy) / 2
                pts = [(sx, sy), (sx, m), (tx, m), (tx, ty)]
            mid = (pts[len(pts) // 2 - 1][0] / 2 + pts[len(pts) // 2][0] / 2, pts[len(pts) // 2][1])
        path = "M" + " L".join(f"{x},{y}" for x, y in pts)
        dash = ' stroke-dasharray="9 7"' if dashed else ""
        out = [f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.6"{dash} marker-end="url(#h{color[1:]})"/>']
        if label:
            wpx = len(label) * 9 + 14
            out.append(f'<rect x="{mid[0] - wpx / 2}" y="{mid[1] - 17}" width="{wpx}" height="24" fill="#ffffffe6"/>')
            out.append(f'<text x="{mid[0]}" y="{mid[1]}" font-size="16" font-style="italic" fill="{color}" '
                       f'text-anchor="middle">{esc(label)}</text>')
        return out



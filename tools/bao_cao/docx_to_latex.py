"""One-time conversion of the built report (baocao_hoan_chinh.docx) into LaTeX chapter files.

From now on the LaTeX sources in docs/reports/latex/ are the report; this script only records how they were made.
Usage: python docx_to_latex.py <report.docx> <output dir>
The cover page, preamble and the formulas written as plain italic text in Word are written by hand in main.tex
and in FORMULAS below.
"""
import re
import sys
from pathlib import Path

import docx
from docx.oxml.ns import qn

M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
TEXT_WIDTH_EMU = 16.5 / 2.54 * 914400

# Paragraphs that are short headings typed as normal text.
RUN_IN_HEADINGS = {"Lược đồ cơ sở dữ liệu", "Truy hồi và xếp hạng", "Trả lời câu hỏi cách mua bán",
                   "Gợi ý bài đăng", "Gợi ý giá khi đăng bài"}

# Formulas that Word holds as italic text; matched by the start of the paragraph text.
FORMULAS = {
    "RRF(d) = Σ": r"\mathrm{RRF}(d) = \sum_{m} \frac{w_m}{k_0 + \mathrm{hạng}_m(d)}",
    "s(d) = RRF(d)": r"s(d) = \frac{\mathrm{RRF}(d)}{\mathrm{RRF}_{\max}} + a\,n_{\text{thỏa}}(d) "
                     r"- b\,n_{\text{chưa rõ}}(d) - c\,n_{\text{vi phạm}}(d), \quad 0 \le b < c",
    "điểm(u, i) = h": r"\text{điểm}(u, i) = \mathbf{h}_u \cdot \mathbf{h}_i",
    # Unnumbered: the recommendation score of chapter 3.
    "điểm = cosine(hồ sơ": r"\begin{multline*}\text{điểm} = \cos(\text{hồ sơ}, \text{nội dung bài})"
                           r" + 0{,}3 \times \text{tỷ trọng loại hàng} \\ + 0{,}4 \times \text{độ gần cấu hình và giá}"
                           r" + 0{,}3 \times \text{độ khớp lần tìm}\end{multline*}",
}

SPECIALS = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#",
            "^": r"\textasciicircum{}", "_": r"\_", "%": r"\%", "~": r"\textasciitilde{}"}


def escape(text):
    return "".join(SPECIALS.get(ch, ch) for ch in text)


def text_of(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def style_of(p):
    ppr = p.find(qn("w:pPr"))
    if ppr is None or ppr.find(qn("w:pStyle")) is None:
        return ""
    return ppr.find(qn("w:pStyle")).get(qn("w:val"))


# ---------- math ----------

MATH_SYMBOLS = {"∈": r"\in ", "Φ": r"\Phi ", "θ": r"\theta ", "Σ": r"\sum ", "≤": r"\le ", "≥": r"\ge ",
                "·": r"\cdot ", "−": "-", "{": r"\{", "}": r"\}"}


def omml(el):
    tag = el.tag.replace(M, "")
    if tag == "r":
        return "".join(MATH_SYMBOLS.get(ch, ch) for ch in "".join(t.text or "" for t in el.iter(M + "t")))
    if tag == "sSub":
        return "{%s}_{%s}" % (omml_children(el.find(M + "e")), omml_children(el.find(M + "sub")))
    if tag == "sSup":
        return "{%s}^{%s}" % (omml_children(el.find(M + "e")), omml_children(el.find(M + "sup")))
    if tag == "sSubSup":
        return "{%s}_{%s}^{%s}" % tuple(omml_children(el.find(M + k)) for k in ("e", "sub", "sup"))
    if tag == "f":
        return r"\frac{%s}{%s}" % (omml_children(el.find(M + "num")), omml_children(el.find(M + "den")))
    if tag == "d":
        return r"\left(%s\right)" % ",".join(omml_children(e) for e in el.findall(M + "e"))
    if tag.endswith("Pr"):
        return ""
    return omml_children(el)


def omml_children(el):
    return "" if el is None else "".join(omml(c) for c in el)


# ---------- runs ----------

def run_format(r):
    rpr = r.find(qn("w:rPr"))
    if rpr is None:
        return (False, False, None, False)
    bold = rpr.find(qn("w:b")) is not None and rpr.find(qn("w:b")).get(qn("w:val")) not in ("0", "false")
    italic = rpr.find(qn("w:i")) is not None and rpr.find(qn("w:i")).get(qn("w:val")) not in ("0", "false")
    va = rpr.find(qn("w:vertAlign"))
    fonts = rpr.find(qn("w:rFonts"))
    mono = fonts is not None and "Consolas" in (fonts.get(qn("w:ascii")) or "")
    return (bold, italic, va.get(qn("w:val")) if va is not None else None, mono)


def paragraph_pieces(p):
    """Yield (kind, payload): ('text', (format, text)), ('math', latex), ('image', element)."""
    for child in p:
        tag = child.tag
        if tag == qn("w:r"):
            if child.find(".//" + qn("w:drawing")) is not None:
                yield "image", child
                continue
            text = "".join((t.text or "") if t.tag == qn("w:t") else ("\t" if t.tag == qn("w:tab") else "")
                           for t in child)
            if text:
                yield "text", (run_format(child), text)
        elif tag == qn("w:hyperlink"):
            for r in child.findall(qn("w:r")):
                yield "text", (run_format(r), text_of(r))
        elif tag == M + "oMath":
            yield "math", omml_children(child)
        elif tag == M + "oMathPara":
            for m in child.iter(M + "oMath"):
                yield "math", omml_children(m)


def format_runs(pieces, *, protect_paths=True):
    out, buffer, current = [], [], None

    def flush():
        if not buffer:
            return
        text = "".join(buffer)
        latex = inline_text(text, protect_paths)
        bold, italic, va, mono = current
        if va == "subscript":
            latex = r"\textsubscript{%s}" % latex
        elif va == "superscript":
            latex = r"\textsuperscript{%s}" % latex
        if italic:
            latex = r"\textit{%s}" % latex
        if bold and latex.strip():
            stripped = latex.rstrip()
            latex = r"\textbf{%s}" % stripped + latex[len(stripped):]
        out.append(latex)
        buffer.clear()

    for kind, payload in pieces:
        if kind == "text":
            fmt, text = payload
            if fmt != current:
                flush()
                current = fmt
            buffer.append(text)
        elif kind == "math":
            flush()
            current = None
            out.append("$%s$" % payload)
    flush()
    return "".join(out)


PATH = re.compile(r"(https?://[^\s,;)]+)|((?<![\w@])(?:[\w.\-]+/)+[\w.\-{}]*|\b[\w\-]+\.(?:py|json|md|yml|vbs|java|js)\b"
                  r"|\b[A-Za-z]+_[\w]+\b)")


CODE_PREFIX = re.compile(r"(webapp|config|ai|v1|api|admin|posts|uploads|code|datasets|tools|rag|docs|pricing)/")


def is_code(token):
    """File paths, API paths and identifiers are set in the monospace font; words like 'bật/tắt' are not."""
    if not token.isascii() or not re.search(r"[A-Za-z]", token):
        return False
    return ("_" in token or bool(re.search(r"\.(py|json|md|yml|vbs|java|js)$", token))
            or token.count("/") >= 2 or bool(CODE_PREFIX.match(token)))


def inline_text(text, protect_paths=True):
    if not protect_paths:
        return escape(text)
    out, pos = [], 0
    for m in PATH.finditer(text):
        out.append(escape(text[pos:m.start()]))
        token = m.group(0)
        trail = ""
        while token and token[-1] in ".:":
            trail = token[-1] + trail
            token = token[:-1]
        if m.group(1):
            out.append(r"\url{%s}" % token.replace("%", r"\%").replace("#", r"\#"))
        elif is_code(token):
            out.append(r"\path{%s}" % token)
        else:
            out.append(escape(token))
        out.append(escape(trail))
        pos = m.end()
    out.append(escape(text[pos:]))
    return "".join(out)


# ---------- references ----------

def add_references(latex, labels):
    def ref(kind, prefix):
        def repl(m):
            key = f"{prefix}:{m.group(2)}"
            return f"{m.group(1)}~\\ref{{{key}}}" if key in labels else m.group(0)
        return repl
    latex = re.sub(r"(Bảng)\s+([0-9AB]+\.[0-9]+)(?!\.?\d)", ref("tab", "tab"), latex)
    latex = re.sub(r"(Hình)\s+([0-9]+\.[0-9]+)(?!\.?\d)", ref("fig", "fig"), latex)
    latex = re.sub(r"([Cc]ông thức|theo|trong|Theo|Trong)\s+\(([0-9]\.[0-9])\)",
                   lambda m: f"{m.group(1)} (\\ref{{eq:{m.group(2)}}})" if f"eq:{m.group(2)}" in labels else m.group(0),
                   latex)
    latex = re.sub(r"([Mm]ục)\s+([0-9AB](?:\.[0-9]+)+)(?!\.?\d)", ref("sec", "sec"), latex)
    latex = re.sub(r"\[(\d{1,2})\]", lambda m: f"\\cite{{r{m.group(1)}}}", latex)
    return latex


# ---------- converter ----------

class Converter:
    def __init__(self, path, out):
        self.doc = docx.Document(path)
        self.out = Path(out)
        (self.out / "hinh").mkdir(parents=True, exist_ok=True)
        self.body = list(self.doc.element.body)
        self.files = {}          # name -> list of lines
        self.current = None
        self.labels = set()
        self.pending_images = []
        self.pending_table_caption = None
        self.list_open = False
        self.code = []
        self.algorithm_title = None
        self.appendix = False
        self.bibliography = []

    # output helpers
    def start_file(self, name):
        self.close_blocks()
        self.current = self.files.setdefault(name, [])

    def emit(self, line=""):
        self.current.append(line)

    def close_list(self):
        if self.list_open:
            self.emit(r"\end{itemize}")
            self.emit()
            self.list_open = False

    def close_code(self):
        if self.code:
            title = self.algorithm_title
            if title:
                self.emit(r"\begin{thuattoan}{%s}" % title)
            else:
                self.emit(r"\begin{malenh}")
            self.emit(r"\begin{Verbatim}")
            self.current.extend(self.code)
            self.emit(r"\end{Verbatim}")
            self.emit(r"\end{thuattoan}" if title else r"\end{malenh}")
            self.emit()
            self.code = []
            self.algorithm_title = None

    def close_blocks(self):
        if self.current is not None:
            self.close_list()
            self.close_code()

    # images
    def save_image(self, run, name):
        blip = run.find(".//" + A + "blip")
        rid = blip.get(R + "embed")
        part = self.doc.part.related_parts[rid]
        ext = Path(part.partname).suffix.lower()
        target = self.out / "hinh" / f"{name}{ext}"
        target.write_bytes(part.blob)
        extent = run.find(".//" + WP + "extent")
        width = min(1.0, int(extent.get("cx")) / TEXT_WIDTH_EMU) if extent is not None else 1.0
        return f"hinh/{name}{ext}", width

    def figure(self, caption_pieces, number):
        label = f"fig:{number}"
        self.labels.add(label)
        self.emit(r"\begin{figure}[!htbp]")
        self.emit(r"\centering")
        for index, run in enumerate(self.pending_images):
            path, width = self.save_image(run, f"hinh_{number.replace('.', '_')}" + (f"_{index}" if index else ""))
            self.emit(r"\includegraphics[width=%.2f\textwidth,height=0.82\textheight,keepaspectratio]{%s}"
                      % (round(width, 2), path))
        self.emit(r"\caption{%s}\label{%s}" % (caption_pieces, label))
        self.emit(r"\end{figure}")
        self.emit()
        self.pending_images = []

    # tables
    def table(self, tbl):
        rows = tbl.findall(qn("w:tr"))
        n = len(tbl.find(qn("w:tblGrid")))
        # Column widths follow the content: the longest cell of a column, damped so that short codes stay narrow
        # and long sentences do not take the whole table.
        longest = [6] * n
        word = [4] * n
        for tr in rows:
            for index, tc in enumerate(tr.findall(qn("w:tc"))[:n]):
                cell = text_of(tc)
                longest[index] = max(longest[index], min(len(cell), 90))
                word[index] = max([word[index]] + [len(w) for w in cell.split()])
        weights = [length ** 0.75 for length in longest]
        total = sum(weights)
        shares = [w / total for w in weights]
        # A column must hold its longest word (about 0.0145 of the text width per bold character, plus cell padding).
        # Tables with six or more columns use a smaller font, so a character takes less width.
        wide = n >= 6
        per_char = 0.0155 if wide else 0.0175
        floors = [min(0.45, per_char * w + 0.02) for w in word]
        # Keep at least 20% of the width for the columns that hold sentences.
        if sum(floors) > 0.8:
            floors = [f * 0.8 / sum(floors) for f in floors]
        fixed = set()
        for _ in range(n):
            short = {i for i in range(n) if i not in fixed and shares[i] < floors[i]}
            if not short:
                break
            fixed |= short
            room = 1 - sum(floors[i] for i in fixed)
            free = sum(shares[i] for i in range(n) if i not in fixed)
            shares = [floors[i] if i in fixed else shares[i] / free * room for i in range(n)]
        columns = [r">{\hsize=%.3f\hsize\raggedright\arraybackslash}X" % (s * n) for s in shares]
        caption = self.pending_table_caption
        self.pending_table_caption = None
        self.emit(r"{\footnotesize" if wide else r"{\small")
        self.emit(r"\begin{xltabular}{\textwidth}{|%s|}" % "|".join(columns))
        if caption:
            text, number = caption
            label = f"tab:{number}"
            self.labels.add(label)
            self.emit(r"\caption{%s}\label{%s}\\" % (text, label))
        self.emit(r"\hline")
        header = self.row(rows[0])
        self.emit(header + r" \\ \hline")
        self.emit(r"\endfirsthead")
        if caption:
            self.emit(r"\caption[]{%s (tiếp)}\\" % caption[0])
        self.emit(r"\hline")
        self.emit(header + r" \\ \hline")
        self.emit(r"\endhead")
        for row in rows[1:]:
            self.emit(self.row(row) + r" \\ \hline")
        self.emit(r"\end{xltabular}")
        self.emit(r"}")
        self.emit()

    def row(self, tr):
        cells = []
        for tc in tr.findall(qn("w:tc")):
            parts = [format_runs(list(paragraph_pieces(p))).strip() for p in tc.findall(qn("w:p"))]
            cells.append(r" \newline ".join(part for part in parts if part))
        return " & ".join(cells)

    # paragraphs
    def heading(self, level, text):
        self.close_blocks()
        number_match = re.match(r"^((?:[0-9]+|[AB])(?:\.[0-9]+)*)\.\s+(.*)$", text)
        if level == 1:
            if text.startswith("CHƯƠNG"):
                m = re.match(r"CHƯƠNG (\d+)\.\s*(.*)", text)
                self.start_file(f"chuong{m.group(1)}")
                self.emit(r"\chapter{%s}\label{chap:%s}" % (escape(m.group(2)), m.group(1)))
            elif text.startswith("PHỤ LỤC"):
                m = re.match(r"PHỤ LỤC ([AB])\.\s*(.*)", text)
                self.start_file(f"phuluc_{m.group(1).lower()}")
                self.emit(r"\chapter{%s}\label{chap:%s}" % (escape(m.group(2)), m.group(1)))
            elif text == "KẾT LUẬN":
                self.start_file("ketluan")
                self.emit(r"\addchap{KẾT LUẬN}")
            elif text == "TÀI LIỆU THAM KHẢO":
                self.start_file("tailieu")
                self.in_bibliography = True
            self.emit()
            return
        command = {2: "section", 3: "subsection", 4: "subsubsection"}[level]
        if number_match:
            number, title = number_match.groups()
            depth = number.count(".") + 1
            command = {2: "section", 3: "subsection", 4: "subsubsection"}[depth]
            self.labels.add(f"sec:{number}")
            self.emit(r"\%s{%s}\label{sec:%s}" % (command, escape(title), number))
        elif text in ("Tóm tắt", "Danh mục chữ viết tắt"):
            self.start_file("tomtat" if text == "Tóm tắt" else "viettat")
            self.emit(r"\addchap{%s}" % text.upper())
        elif text.startswith("Tiểu kết") or text.startswith("Kết luận chương"):
            self.emit(r"\addsec{%s}" % escape(text))
        else:
            self.emit(r"\%s*{%s}" % (command, escape(text)))
        self.emit()

    def paragraph(self, p):
        style = style_of(p)
        text = text_of(p)
        pieces = list(paragraph_pieces(p))
        images = [payload for kind, payload in pieces if kind == "image"]
        mono = any(kind == "text" and payload[0][3] for kind, payload in pieces)

        if style.startswith("Heading"):
            self.heading(int(style[-1]), text.strip())
            return
        if getattr(self, "in_bibliography", False):
            m = re.match(r"\[(\d+)\]\s*(.*)", text)
            if m:
                self.bibliography.append((m.group(1), inline_text(m.group(2))))
            return
        if images:
            self.close_blocks()
            self.pending_images.extend(images)
            return
        if style == "Caption":
            self.close_blocks()
            m = re.match(r"(Hình|Bảng)\s+([0-9AB]+\.[0-9]+)\s*(.*)", text.strip())
            kind, number, rest = m.groups()
            caption = inline_text(rest.strip(), protect_paths=False)
            if kind == "Hình":
                self.figure(caption, number)
            else:
                self.pending_table_caption = (caption, number)
            return
        if mono:
            self.close_list()
            self.code.append(text.rstrip())
            return
        self.close_code()
        if not text.strip() and not any(kind == "math" for kind, _ in pieces):
            return
        if text.startswith("Thuật toán "):
            self.close_list()
            self.algorithm_title = escape(text.strip())
            return
        if style == "ListBullet":
            if not self.list_open:
                self.emit(r"\begin{itemize}")
                self.list_open = True
            self.emit(r"\item " + format_runs(pieces).strip())
            return
        self.close_list()
        stripped = text.strip()
        if stripped in RUN_IN_HEADINGS:
            self.emit(r"\tieumuc{%s}" % escape(stripped))
            self.emit()
            return
        for start, formula in FORMULAS.items():
            if stripped.startswith(start) and formula.startswith(r"\begin{multline*}"):
                self.emit(formula)
                self.emit()
                return
            if stripped.startswith(start) and formula:
                number = re.search(r"\((\d\.\d)\)\s*$", stripped).group(1)
                self.labels.add(f"eq:{number}")
                self.emit(r"\begin{equation}")
                self.emit(formula)
                self.emit(r"\label{eq:%s}" % number)
                self.emit(r"\end{equation}")
                self.emit()
                return
        maths = [payload for kind, payload in pieces if kind == "math"]
        number = re.fullmatch(r"\s*\((\d\.\d)\)\s*", "".join(payload[1] for kind, payload in pieces if kind == "text"))
        if maths and number:
            self.labels.add(f"eq:{number.group(1)}")
            self.emit(r"\begin{equation}")
            self.emit(" ".join(maths))
            self.emit(r"\label{eq:%s}" % number.group(1))
            self.emit(r"\end{equation}")
            self.emit()
            return
        self.emit(format_runs(pieces).strip())
        self.emit()

    def run(self):
        start = next(i for i, el in enumerate(self.body) if el.tag == qn("w:p") and text_of(el).strip() == "Tóm tắt")
        for el in self.body[start:]:
            if el.tag == qn("w:p"):
                self.paragraph(el)
            elif el.tag == qn("w:tbl"):
                self.close_blocks()
                self.table(el)
        self.close_blocks()
        self.files["tailieu"] = [r"\begin{thebibliography}{99}\sloppy"] + [
            # Long commit hashes cannot be hyphenated; \path lets them break anywhere.
            r"\bibitem{r%s} %s" % (number, re.sub(r"\b([0-9a-f]{20,})\b", r"\\path{\1}", text))
            for number, text in self.bibliography] + [r"\end{thebibliography}"]
        for name, lines in self.files.items():
            latex = "\n".join(lines).rstrip() + "\n"
            if name != "tailieu":
                # Verbatim blocks are printed as typed, so references are only added outside them.
                parts = re.split(r"(\\begin\{Verbatim\}.*?\\end\{Verbatim\})", latex, flags=re.S)
                latex = "".join(part if part.startswith(r"\begin{Verbatim}") else add_references(part, self.labels)
                                for part in parts)
            if name == "phuluc_a":
                latex = "\\batdauphuluc\n" + latex
            latex = re.sub(r"\n{3,}", "\n\n", latex)
            (self.out / f"{name}.tex").write_text(latex, encoding="utf-8")
            print(name, len(lines), "lines")


if __name__ == "__main__":
    Converter(sys.argv[1], sys.argv[2]).run()

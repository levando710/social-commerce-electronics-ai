"""Replace Chapter 2 of the submitted report with the condensed text in docs/reports/chuong2/CHUONG2_rut_gon.md.

Figures and tables that are kept are deep-copied from the old chapter, so their formatting and image relations stay.
The source report is never written; build_report.py passes a temporary target.
"""
import copy
import re
import sys
from pathlib import Path

import docx
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs/reports/ban_nop/baocao_ban_nop.docx"
TEXT = ROOT / "docs/reports/chuong2/CHUONG2_rut_gon.md"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

# Old section numbers mentioned inside kept tables, and in other chapters.
TABLE_FIXES = [(r"mục 2\.7\.3", "mục 2.7.4"), (r"mục 2\.7\.2", "mục 2.7.3"), (r"mục 2\.7\.6", "mục 2.7.7"),
               (r"ở mục 2\.7(?![.\d])", "ở phần đề xuất"), (r"ở mục 2\.6(?![.\d])", "ở phần khảo sát"),
               (r"\(mục 2\.6\)", "(khảo sát)"), (r"\(mục 2\.7\)", "(đề xuất)"), (r"Mục 2\.6(?![.\d])", "Phần khảo sát"),
               (r"\(2\.6\)", "(khảo sát)"), (r"\(2\.7\)", "(đề xuất)")]
OUTSIDE_FIXES = [("(mục 2.8.2)", "(mục 2.3.4)"), ("lấy từ mục 2.6.", "lấy từ mục 2.7.2."),
                 ("học kết hợp ở mục 2.6", "học kết hợp ở mục 2.7.2")]


def text_of(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def is_h1(el):
    style = el.find(f"{W}pPr/{W}pStyle")
    return el.tag == W + "p" and style is not None and style.get(W + "val") in ("Heading1", "Heading 1")


def set_paragraph_text(p, text):
    runs = p.findall(W + "r")
    if not runs:
        r = p.makeelement(W + "r", {})
        p.append(r)
        runs = [r]
    for r in runs[1:]:
        p.remove(r)
    for t in runs[0].findall(W + "t"):
        runs[0].remove(t)
    t = runs[0].makeelement(W + "t", {})
    t.text = text
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    runs[0].append(t)


def fresh(template):
    p = copy.deepcopy(template)
    for child in list(p):
        if child.tag != W + "pPr":
            p.remove(child)
    return p


def run_props(template):
    r = template.find(f".//{W}r")
    rpr = r.find(W + "rPr") if r is not None else None
    return copy.deepcopy(rpr) if rpr is not None else None


TOKEN = re.compile(r"\*\*(.+?)\*\*|_\{([^}]*)\}|_([0-9A-Za-zÀ-ỹ]+)")


def add_runs(p, text, rpr, subscripts=True):
    text = text.replace("\\_", "\ue000")
    pos = 0
    pieces = []
    for m in TOKEN.finditer(text):
        if m.group(2) is None and m.group(3) is None and m.group(1) is None:
            continue
        if not subscripts and m.group(1) is None:
            continue
        pieces.append((text[pos:m.start()], None))
        if m.group(1) is not None:
            pieces.append((m.group(1), "b"))
        else:
            pieces.append((m.group(2) if m.group(2) is not None else m.group(3), "sub"))
        pos = m.end()
    pieces.append((text[pos:], None))
    for chunk, kind in pieces:
        if not chunk:
            continue
        r = p.makeelement(W + "r", {})
        props = copy.deepcopy(rpr) if rpr is not None else r.makeelement(W + "rPr", {})
        if kind == "b":
            props.append(props.makeelement(W + "b", {}))
        if kind == "sub":
            props.append(props.makeelement(W + "vertAlign", {W + "val": "subscript"}))
        if len(props):
            r.append(props)
        t = r.makeelement(W + "t", {})
        t.text = chunk.replace("\ue000", "_")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        r.append(t)
        p.append(r)


def caption(template, kind, text, restart):
    p = copy.deepcopy(template)
    for b in list(p.iter(W + "bookmarkStart")) + list(p.iter(W + "bookmarkEnd")):
        b.getparent().remove(b)
    field = p.find(W + "fldSimple")
    restart_switch = "\\r 1 " if restart else ""
    field.set(W + "instr", f" SEQ {kind} \\* ARABIC {restart_switch}")
    runs = [r for r in p.findall(W + "r")]
    # runs: "Hình 2." | " " | caption text (maybe more runs)
    for r in runs[2:]:
        p.remove(r)
    last = copy.deepcopy(runs[1])
    for t in last.findall(W + "t"):
        last.remove(t)
    t = last.makeelement(W + "t", {})
    t.text = text
    last.append(t)
    p.append(last)
    return p


def fix_table_text(tbl, fixes):
    for p in tbl.iter(W + "p"):
        old = text_of(p)
        new = old
        for a, b in fixes:
            new = re.sub(a, b, new)
        if new != old:
            set_paragraph_text(p, new)


def new_table(template, rows):
    tbl = copy.deepcopy(template)
    trs = tbl.findall(W + "tr")
    head, body = trs[0], trs[1]
    for tr in trs:
        tbl.remove(tr)
    for n, cells in enumerate(rows):
        tr = copy.deepcopy(head if n == 0 else body)
        tcs = tr.findall(W + "tc")
        if len(tcs) != len(cells):
            sys.exit(f"table row has {len(cells)} cells, template has {len(tcs)}: {cells}")
        for tc, value in zip(tcs, cells):
            ps = tc.findall(W + "p")
            for extra in ps[1:]:
                tc.remove(extra)
            set_paragraph_text(ps[0], value)
        tbl.append(tr)
    return tbl


def main(target):
    d = docx.Document(SOURCE)
    body = d.element.body
    children = list(body)
    start = next(i for i, el in enumerate(children) if is_h1(el) and "CHƯƠNG 2" in text_of(el).upper())
    end = next(i for i, el in enumerate(children) if i > start and is_h1(el))
    old = children[start:end]
    figures = [el for el in old if el.tag == W + "p" and el.find(f".//{W}drawing") is not None]
    tables = [el for el in old if el.tag == W + "tbl"]
    paragraphs = [el for el in old if el.tag == W + "p"]

    def find(pred):
        return next(el for el in paragraphs if pred(el))

    def style(el):
        s = el.find(f"{W}pPr/{W}pStyle")
        return s.get(W + "val") if s is not None else ""

    tpl = {
        "body": find(lambda e: style(e) == "" and len(text_of(e)) > 200),
        "h2": find(lambda e: style(e) in ("Heading2", "Heading 2")),
        "h3": find(lambda e: style(e) in ("Heading3", "Heading 3")),
        "capF": find(lambda e: text_of(e).startswith("Hình 2.") and e.find(W + "fldSimple") is not None),
        "capT": find(lambda e: text_of(e).startswith("Bảng 2.") and e.find(W + "fldSimple") is not None),
        "formula": find(lambda e: text_of(e).startswith("s(d) =")),
        "alg": find(lambda e: text_of(e).startswith("Thuật toán 1")),
        "code": find(lambda e: text_of(e).startswith("1  C_t") or text_of(e).startswith("1 C_t")),
    }
    rpr = {k: run_props(v) for k, v in tpl.items()}
    out = []
    counts = {"Hình": 0, "Bảng": 0, "formula": 0}
    lines = TEXT.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line == "H1KEEP":
            continue
        if line.startswith("## ") or line.startswith("### "):
            key = "h2" if line.startswith("## ") else "h3"
            p = fresh(tpl[key])
            add_runs(p, line.split(" ", 1)[1], rpr[key], subscripts=False)
            out.append(p)
        elif line.startswith("P: "):
            p = fresh(tpl["body"])
            add_runs(p, line[3:], rpr["body"])
            out.append(p)
        elif line.startswith("F: "):
            counts["formula"] += 1
            p = fresh(tpl["formula"])
            add_runs(p, line[3:] + f"  (2.{counts['formula']})", rpr["formula"])
            out.append(p)
        elif line.startswith("ALG: "):
            p = fresh(tpl["alg"])
            add_runs(p, line[5:], rpr["alg"], subscripts=False)
            out.append(p)
        elif line.startswith("CODE: "):
            p = fresh(tpl["code"])
            ppr = p.find(W + "pPr")
            for old_spacing in ppr.findall(W + "spacing"):
                ppr.remove(old_spacing)
            ppr.append(ppr.makeelement(W + "spacing", {W + "before": "0", W + "after": "0", W + "line": "240", W + "lineRule": "auto"}))
            add_runs(p, line[6:], rpr["code"], subscripts=False)
            out.append(p)
        elif line.startswith("FIG: "):
            index, text = [s.strip() for s in line[5:].split("|", 1)]
            out.append(copy.deepcopy(figures[int(index)]))
            out.append(caption(tpl["capF"], "Hình", text, counts["Hình"] == 0))
            counts["Hình"] += 1
        elif line.startswith("TBL: "):
            parts = [s.strip() for s in line[5:].split("|")]
            tbl = copy.deepcopy(tables[int(parts[0])])
            if len(parts) > 2:
                keep = {int(x) for x in parts[2].split(",")}
                for n, tr in enumerate(tbl.findall(W + "tr")):
                    if n not in keep:
                        tbl.remove(tr)
            fix_table_text(tbl, TABLE_FIXES)
            out.append(caption(tpl["capT"], "Bảng", parts[1], counts["Bảng"] == 0))
            out.append(tbl)
            counts["Bảng"] += 1
        elif line.startswith("NEWTBL: "):
            index, text = [s.strip() for s in line[8:].split("|", 1)]
            rows = []
            while lines[i] != "END":
                rows.append([c.strip() for c in lines[i][5:].split("|")])
                i += 1
            i += 1
            out.append(caption(tpl["capT"], "Bảng", text, counts["Bảng"] == 0))
            out.append(new_table(tables[int(index)], rows))
            counts["Bảng"] += 1
        else:
            sys.exit(f"unknown line: {line}")

    anchor = old[0]
    for el in old[1:]:
        body.remove(el)
    for el in reversed(out):
        anchor.addnext(el)

    changed = 0
    for p in body.iter(W + "p"):
        t = text_of(p)
        new = t
        for a, b in OUTSIDE_FIXES:
            new = new.replace(a, b)
        if new != t:
            # Replace inside the single run that holds the phrase when possible.
            for r in p.findall(W + "r"):
                for tt in r.findall(W + "t"):
                    for a, b in OUTSIDE_FIXES:
                        if tt.text and a in tt.text:
                            tt.text = tt.text.replace(a, b)
                            changed += 1
    d.save(target)
    print(f"saved {target}: {counts['Hình']} figures, {counts['Bảng']} tables, {counts['formula']} formulas,"
          f" {len(out)} elements; outside fixes {changed}/{len(OUTSIDE_FIXES)}")


if __name__ == "__main__":
    sys.exit("Run tools/bao_cao/build_report.py; this module is one step of it.")

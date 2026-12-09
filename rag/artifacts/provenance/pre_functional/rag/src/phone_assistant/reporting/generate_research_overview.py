"""Original editable overview separating frozen encoders, trainable graph and inference feedback."""
from html import escape
import xml.etree.ElementTree as ET

from phone_assistant.recommendation.recsys_data import ROOT


def main():
    output = ROOT / "docs/research_figures"
    output.mkdir(parents=True, exist_ok=True)
    boxes = {
        "catalog": (40, 120, 300, 140, ["PUBLIC RESEARCH DATA", "Metadata + real catalog images", "Train interactions; goals kept separate"], "#edf2f7"),
        "knowledge": (410, 120, 360, 140, ["1. KNOWLEDGE REPRESENTATION", "Frozen MiniLM + CLIP", "Explicit group / attribute / value hierarchy"], "#dceefc"),
        "rag": (850, 120, 370, 140, ["2. QUERY UNDERSTANDING + RAG", "BM25 / text / image rank fusion", "Fact guard: satisfied / unknown / violated"], "#e0f2e8"),
        "query": (850, 360, 370, 110, ["OBSERVED USER INPUT", "Current query + valid dialogue context"], "#f1eafb"),
        "graph": (410, 570, 360, 140, ["3. GRAPH RECOMMENDER", "User / item / text / image / spec nodes", "Trainable graph + projections; GCL"], "#dceefc"),
        "coupling": (850, 570, 370, 140, ["4. TWO-WAY CO-GUIDING", "Preferences guide evidence", "Query / facts rerank the product feed"], "#fff0d7"),
        "answer": (1300, 120, 350, 140, ["ANSWER WITH EVIDENCE", "LLM + cited text / catalog images", "Offline template is a separate mode"], "#f1eafb"),
        "feed": (1300, 570, 350, 140, ["PERSONALIZED FEED", "Eligible unseen items", "Observable query-conditioned ranking"], "#fff0d7"),
        "loss": (40, 570, 300, 140, ["OFFLINE TRAINING", "BPR + GCL; optional query CE / JS", "Validation selection; frozen test goals"], "#edf2f7"),
    }
    # Explicit routes avoid crossing through query or output boxes.
    edges = [
        ("catalog", "knowledge", "allowlisted content", [(340, 190), (410, 190)]),
        ("knowledge", "rag", "indexed vectors / specs", [(770, 190), (850, 190)]),
        ("query", "rag", "parse / rewrite", [(1035, 360), (1035, 260)]),
        ("knowledge", "graph", "content nodes", [(590, 260), (590, 570)]),
        ("catalog", "loss", "train edges only", [(190, 260), (190, 570)]),
        ("loss", "graph", "optimize", [(340, 640), (410, 640)]),
        ("graph", "coupling", "user preference ranking", [(770, 640), (850, 640)]),
        ("rag", "answer", "eligible evidence", [(1220, 190), (1300, 190)]),
        ("rag", "coupling", "RAG to Rec", [(1180, 260), (1250, 300), (1250, 530), (1180, 570)]),
        ("coupling", "rag", "Rec to RAG", [(890, 570), (810, 530), (810, 300), (890, 260)]),
        ("coupling", "feed", "fact-filtered feed", [(1220, 640), (1300, 640)]),
    ]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1700" height="850" viewBox="0 0 1700 850">',
        '<rect width="1700" height="850" fill="white"/>',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#516078"/></marker></defs>',
        '<text x="40" y="50" font-family="Arial" font-size="27" font-weight="bold">Hybrid multimodal graph / GCL / RAG: research architecture</text>']
    for _, _, label, points in edges:
        points_text = " ".join(f"{x},{y}" for x, y in points)
        x1, y1 = points[0]; x2, y2 = points[-1]
        label_x, label_y = (x1 + x2) / 2, (y1 + y2) / 2 - 12
        if y1 == y2:
            label_y = 105 if y1 == 190 else 555
        if label == "RAG to Rec": label_x, label_y = 1270, 430
        if label == "Rec to RAG": label_x, label_y = 810, 430
        svg.append(f'<polyline points="{points_text}" fill="none" stroke="#516078" stroke-width="2" marker-end="url(#arrow)"/>')
        svg.append(f'<text x="{label_x}" y="{label_y}" text-anchor="middle" font-family="Arial" font-size="14">{escape(label)}</text>')
    for x, y, width, height, lines, color in boxes.values():
        svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="10" fill="{color}" stroke="#718096"/>')
        for offset, line in enumerate(lines):
            svg.append(f'<text x="{x + width/2}" y="{y+40+offset*28}" text-anchor="middle" font-family="Arial" font-size="17">{escape(line)}</text>')
    svg += ['<text x="40" y="790" font-family="Arial" font-size="18">Evaluation keeps retrieval, recommendation and generated-answer quality separate. Missing evidence is not verified truth.</text>', '</svg>']
    (output / "research_overview.svg").write_text("\n".join(svg), encoding="utf-8")
    mxfile = ET.Element("mxfile", host="app.diagrams.net")
    diagram = ET.SubElement(mxfile, "diagram", name="Research architecture")
    model = ET.SubElement(diagram, "mxGraphModel", pageWidth="1700", pageHeight="850")
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0"); ET.SubElement(root, "mxCell", id="1", parent="0")
    for name, (x, y, width, height, lines, color) in boxes.items():
        cell = ET.SubElement(root, "mxCell", id=name, value="\n".join(lines), style=f"rounded=1;whiteSpace=wrap;html=0;fillColor={color};fontSize=17;", vertex="1", parent="1")
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(width), height=str(height), attrib={"as": "geometry"})
    for index, (source, target, label, _) in enumerate(edges):
        cell = ET.SubElement(root, "mxCell", id=f"edge{index}", value=label, source=source, target=target,
            style="edgeStyle=orthogonalEdgeStyle;endArrow=block;html=0;", edge="1", parent="1")
        ET.SubElement(cell, "mxGeometry", relative="1", attrib={"as": "geometry"})
    ET.ElementTree(mxfile).write(output / "research_overview.drawio", encoding="utf-8", xml_declaration=True)
    print(output)


if __name__ == "__main__":
    main()

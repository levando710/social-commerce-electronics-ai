"""Own editable vector figure generated from the measured hierarchical graph schema."""
from phone_assistant.common.project_layout import MODULE_ROOT
import argparse
from html import escape
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = MODULE_ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=ROOT / 'artifacts/evaluation/results_connected_multimodal_v2/experiment.json')
    parser.add_argument("--output", type=Path, default=ROOT / "docs/connected_recsys_figures")
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8"))
    run = next(r for r in experiment["runs"] if r["method"] == "graph_multimodal_gcl")
    counts = run["graph_schema"]["nodes"]
    edges = run["graph_schema"]["undirected_edges"]
    boxes = {
        "user": (40, 150, 220, 90, [f"Users: {counts['user']:,}", "Past train interactions"], "#e8f1ff"),
        "item": (340, 150, 220, 90, [f"Items: {counts['item']:,}", "Frozen catalog"], "#e8f1ff"),
        "text": (650, 60, 250, 90, [f"Metadata: {counts['text']:,}", "SBERT projection"], "#e5f6ef"),
        "image": (650, 215, 250, 90, [f"Images: {counts['image']:,}", "Real-pixel CLIP projection"], "#fff0dc"),
        "spec": (650, 390, 250, 90, [f"Spec values: {counts['spec']:,}", "Explicit catalog fields"], "#f0eafe"),
        "attribute": (340, 390, 220, 90, [f"Attributes: {counts['spec_attribute']:,}", "RAM, storage, color, ..."], "#f0eafe"),
        "group": (40, 390, 220, 90, [f"Groups: {counts['spec_group']:,}", "Compute, storage, ..."], "#f0eafe"),
        "propagation": (1030, 150, 260, 110, ["Normalized graph propagation", f"{experiment['config']['layers']} layers; typed initial vectors"], "#e8f1ff"),
        "views": (1030, 390, 260, 90, ["Two symmetric edge-dropout views", "User/item InfoNCE alignment"], "#fff0dc"),
        "loss": (1030, 600, 260, 90, ["BPR + regularization + GCL", "Select checkpoint by validation"], "#f0eafe"),
        "rank": (1390, 150, 320, 110, ["Export user/item vectors", "Full-catalog ranking", "Warm/cold + user-role metrics"], "#e5f6ef"),
        "guard": (40, 600, 860, 90, ["Training graph excludes held-out user-item pairs", "No review/rating targets in text features; no inferred missing specs"], "#f5f6f8"),
    }
    links = [("user", "item", f"{edges['user_item']:,} train edges"),
        ("item", "text", "item-text"), ("item", "image", "item-image"),
        ("item", "spec", "item-value"), ("item", "attribute", "attribute presence"),
        ("group", "attribute", "groups"), ("attribute", "spec", "values"),
        ("text", "propagation", "text vectors"), ("image", "propagation", "visual vectors"),
        ("spec", "propagation", "hierarchical graph"), ("propagation", "rank", "scores"),
        ("propagation", "views", "augmentation"), ("views", "loss", "contrastive objective")]
    args.output.mkdir(parents=True, exist_ok=True)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1780" height="790" viewBox="0 0 1780 790">',
        '<rect width="1780" height="790" fill="white"/>',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L9,3 L0,6" fill="#516078"/></marker></defs>',
        '<text x="40" y="32" font-family="Arial" font-size="24">Multimodal graph with explicit specs hierarchy and GCL</text>']
    for source, target, label in links:
        x, y, w, h, _, _ = boxes[source]
        tx, ty, tw, th, _, _ = boxes[target]
        if tx == x and ty > y:
            x1, y1, x2, y2 = x + w / 2, y + h, tx + tw / 2, ty
        else:
            x1, y1, x2, y2 = x + w, y + h / 2, tx, ty + th / 2
        label_y = y - 12 if source == "user" else (y1 + y2) / 2 - 8
        svg += [f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#516078" stroke-width="2" marker-end="url(#arrow)"/>',
            f'<text x="{(x1+x2)/2}" y="{label_y}" text-anchor="middle" font-family="Arial" font-size="12">{escape(label)}</text>']
    for x, y, w, h, rows, color in boxes.values():
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{color}" stroke="#7e90aa"/>')
        for index, text in enumerate(rows):
            svg.append(f'<text x="{x+w/2}" y="{y+h/2-(len(rows)-1)*11+index*22+5}" text-anchor="middle" font-family="Arial" font-size="16">{escape(text)}</text>')
    svg += ['<text x="40" y="750" font-family="Arial" font-size="15">Graph relations are undirected during propagation. Catalog photos do not establish used-device condition. Co-Guiding is evaluated separately.</text>', '</svg>']
    (args.output / "hierarchical_multimodal_graph.svg").write_text("\n".join(svg), encoding="utf-8")
    document = ET.Element("mxfile", host="app.diagrams.net")
    diagram = ET.SubElement(document, "diagram", name="Connected hierarchical graph")
    model = ET.SubElement(diagram, "mxGraphModel", grid="1", pageWidth="1780", pageHeight="790")
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    for name, (x, y, w, h, rows, color) in boxes.items():
        cell = ET.SubElement(root, "mxCell", id=name, value="\n".join(rows),
            style=f"rounded=1;whiteSpace=wrap;html=0;fillColor={color};fontSize=16;", vertex="1", parent="1")
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), attrib={"as": "geometry"})
    for index, (source, target, label) in enumerate(links):
        cell = ET.SubElement(root, "mxCell", id=f"e{index}", value=label, source=source, target=target,
            style="edgeStyle=orthogonalEdgeStyle;endArrow=block;html=0;", edge="1", parent="1")
        ET.SubElement(cell, "mxGeometry", relative="1", attrib={"as": "geometry"})
    ET.ElementTree(document).write(args.output / "hierarchical_multimodal_graph.drawio", encoding="utf-8", xml_declaration=True)
    print(str(args.output))


if __name__ == "__main__":
    main()

"""Standalone publication figures from saved results; unavailable experiments are not fabricated."""
import json
from pathlib import Path
import sys

from phone_assistant.recommendation.recsys_data import ROOT, sha256

sys.path.insert(0, str(ROOT / 'artifacts/cache/report_tools'))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUTPUT = ROOT / "docs/research_figures/extensions"
FIGURE_DPI = 180
FIGURE_WIDTH_INCHES = 10
FIGURE_HEIGHT_INCHES = 4.2
FONT_POINTS = 10
METHODS = ("graph_multimodal", "graph_multimodal_gcl")
COLORS = ("#3266a8", "#c75b25")


def save(figure, name, sources, manifest):
    figure.tight_layout()
    for extension in ("png", "svg", "pdf"):
        figure.savefig(OUTPUT / f"{name}.{extension}", dpi=FIGURE_DPI, bbox_inches="tight")
    manifest[name] = {"inputs_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in sources},
        "outputs_sha256": {extension: sha256(OUTPUT / f"{name}.{extension}") for extension in ("png", "svg", "pdf")}}
    plt.close(figure)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": FONT_POINTS, "svg.fonttype": "none", "axes.spines.top": False, "axes.spines.right": False})
    manifest = {"source_sha256": sha256(Path(__file__)), "matplotlib": matplotlib.__version__, "figures": {}}
    sparse = ROOT / 'artifacts/evaluation/results_electronics_robustness_analysis_v1/analysis.json'
    full = ROOT / 'artifacts/evaluation/results_electronics_multimodal_v1/experiment.json'
    if sparse.exists():
        data, baseline = json.loads(sparse.read_text()), json.loads(full.read_text())
        figure, axes = plt.subplots(1, 2, figsize=(FIGURE_WIDTH_INCHES, FIGURE_HEIGHT_INCHES))
        for ax, metric in zip(axes, ("hr@10", "ndcg@10")):
            for method, color, label in zip(METHODS, COLORS, ("Multimodal graph", "Multimodal graph + GCL")):
                points = []
                for fraction, row in sorted(data["aggregated"].items(), key=lambda pair: float(pair[0])):
                    cells = [c for c in data["cells"] if str(c["fraction"]) == fraction]
                    x = float(np.mean([c["actual_retain_fraction"] for c in cells]))
                    points.append((x, row["methods"][method][metric]))
                    ax.scatter([x] * len(cells), [c["methods"][method][metric] for c in cells], color=color, alpha=.35, s=20)
                points.append((1.0, baseline["summary"][method]["test"]["all"][metric]["mean"]))
                ax.plot([p[0] for p in points], [p[1] for p in points], "o-", color=color, label=label)
            ax.set_xlabel("Actual fraction of retained training edges")
            ax.set_ylabel(metric.upper()); ax.grid(alpha=.2); ax.legend(fontsize=8)
        figure.suptitle("Electronics: feedback thinning (3 model seeds, 2 fixed masks)")
        save(figure, "feedback_robustness", [sparse, full], manifest["figures"])
    anchored = ROOT / 'artifacts/evaluation/results_electronics_anchored_analysis_v1/analysis.json'
    if anchored.exists():
        data = json.loads(anchored.read_text())
        figure, axes = plt.subplots(1, 2, figsize=(FIGURE_WIDTH_INCHES, FIGURE_HEIGHT_INCHES))
        methods = list(data["summary"])
        labels = ["Detached", "Joint CE", "Joint CE + JS"]
        for ax, metric in zip(axes, ("hr@10", "ndcg@10")):
            ax.bar(labels, [data["summary"][m]["query_test"][metric]["mean"] for m in methods], color=COLORS[0])
            ax.axhline(data["frozen_text_baseline"][metric], linestyle="--", color=COLORS[1], label="Frozen text baseline")
            ax.set_ylabel("Query " + metric.upper()); ax.legend(fontsize=8)
        figure.suptitle(f"Semantic-anchored query retrieval; validation-selected alpha={data['selected_alpha']}")
        save(figure, "anchored_query_retrieval", [anchored], manifest["figures"])
    generation = ROOT / 'artifacts/evaluation/results_rag_generation_analysis_v1/analysis.json'
    if generation.exists():
        data = json.loads(generation.read_text()); stages = ("planned", "generated", "judged")
        figure, ax = plt.subplots(figsize=(FIGURE_WIDTH_INCHES, FIGURE_HEIGHT_INCHES))
        bar_width = .35; positions = np.arange(len(stages))
        for offset, arm, color, label in zip((-.5, .5), ("text_only", "text_image"), COLORS, ("Text only", "Text + images")):
            bars = ax.bar(positions + offset * bar_width, [data["by_arm"][arm][stage] for stage in stages], width=bar_width, color=color, label=label)
            ax.bar_label(bars, padding=3)
        ax.set_xticks(positions, ["Planned", "Generated", "Valid automatic judgment"])
        ax.set_ylabel("Answers"); ax.set_ylim(0, 7); ax.legend()
        ax.set_title("RAG pilot coverage: API quota failures remain in the denominator")
        save(figure, "generation_coverage", [generation], manifest["figures"])
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"figures": list(manifest["figures"]), "directory": str(OUTPUT)}, indent=2))


if __name__ == "__main__":
    main()

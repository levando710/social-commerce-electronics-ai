"""Build a local code/report review package with an explicit allowlist and secret scan."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from gemini_client import get_secret
from recsys_data import ROOT

DEFAULT_OUTPUT = ROOT / 'artifacts/exports/electronics_research_review_2026_11_08_v2.zip'
COMPRESSION_LEVEL = 6
REQUIRED_ANALYSES = ("results_electronics_robustness_analysis_v1", "results_electronics_anchored_analysis_v1",
    "results_rag_generation_analysis_v1", "results_electronics_history_guidance_v1")
REPORT_FILENAMES = frozenset(("experiment.json", "analysis.json", "report.md", "run_plan.json", "selection.json",
    "training_grid.json", "checkpoint_verification.json", "summary.json", "plan.json", "records.jsonl", "requests.jsonl", "source.py",
    "search.json", "text.json", "clip.json", "anchored.json"))
DOCUMENT_SUFFIXES = frozenset((".md", ".docx", ".bib", ".json", ".svg", ".drawio", ".png", ".pdf"))
SENSITIVE_NAME_PARTS = frozenset((".env", "secrets.toml", "credentials.json"))
API_KEY_PATTERN = re.compile(rb"AIza[0-9A-Za-z_-]{35}")


def digest(content):
    return hashlib.sha256(content).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Keep previous review bundles; use a new filename")
    for folder in REQUIRED_ANALYSES:
        if not (ROOT / 'artifacts/evaluation' / folder / "analysis.json").exists():
            raise ValueError("Wait for both training suites and their verified analyses before bundling")
    candidates = set()
    for pattern in ('src/*.py', 'src/*.ps1', 'src/*.vbs', "tests/*.py", "requirements*.txt"):
        candidates.update(ROOT.glob(pattern))
    candidates.update(p for p in (ROOT / "docs").rglob("*") if p.is_file() and p.suffix in DOCUMENT_SUFFIXES
        and "chapter_preview" not in p.parts)
    candidates.update(p for p in (ROOT / 'data/discovery').glob("*.md") if "ELECTRONICS" in p.name or "EXTENSION" in p.name or "RAG_GENERATION" in p.name or "GUIDANCE" in p.name or "INPUT_LIMITS" in p.name)
    candidates.update(ROOT / name for name in ('docs/guides/RESEARCH_PROGRESS.md', 'docs/guides/RESEARCH_SCOPE.md', 'docs/guides/RECSYS_MODELS.md'))
    for directory in (ROOT / 'artifacts/evaluation').iterdir():
        if directory.is_dir() and (directory.name.startswith("results_electronics_") or directory.name == "results_vogue_ir_v1" or
                (directory.name.startswith("results_rag_generation_") and not directory.name.startswith("results_rag_generation_human"))):
            candidates.update(p for p in directory.rglob("*") if p.is_file() and
                (p.name in REPORT_FILENAMES or ("source" in p.relative_to(directory).parts and p.suffix == ".py") or p.name.endswith("_source.py")))
    for folder in (ROOT / 'data/external/benchmarks/connected_electronics_v2', ROOT / 'artifacts/cache/electronics_features_v1'):
        candidates.add(folder / "manifest.json")
    chapter_sources = json.loads((ROOT / "docs/CHUONG_1_2_RESULT_SOURCES.json").read_text())
    for relative, expected in chapter_sources.items():
        path = ROOT / relative
        if not path.resolve().is_relative_to(ROOT.resolve()) or path.suffix != ".json" or digest(path.read_bytes()) != expected:
            raise ValueError("Chapter input is outside the allowlist or its hash changed")
        candidates.add(path)
    candidates.add(ROOT / 'artifacts/evaluation/gemini_probe_2026_11_08.json')
    for name in ("manifest.json", "download_source.py"):
        candidates.add(ROOT / 'data/external/amazon_5core_electronics' / name)
    candidates.update(p for p in (ROOT / 'data/discovery').glob("ELECTRONICS*VALIDATION*.json"))
    entries = {}
    for path in sorted(candidates):
        if not path.is_file() or any(part.lower() in SENSITIVE_NAME_PARTS for part in path.parts):
            continue
        entries["rag/" + path.relative_to(ROOT).as_posix()] = path.read_bytes()
    # A bounded set of public study photos makes the review HTML portable.
    pilot = ROOT / 'artifacts/evaluation/results_rag_generation_pilot_v1'
    records = [json.loads(line) for line in (pilot / "records.jsonl").read_text(encoding="utf-8").splitlines()]
    review = (pilot / "human_review.html").read_text(encoding="utf-8")
    for row in records:
        for image in row["images"]:
            path = Path(image["path"])
            content = path.read_bytes()
            if digest(content) != image["sha256"]:
                raise ValueError("Study photo changed")
            name = image["sha256"] + ".img"
            entries['rag/artifacts/evaluation/results_rag_generation_pilot_v1/review_images/' + name] = content
            review = review.replace(path.as_uri(), "review_images/" + name)
    entries["rag/evaluation/results_rag_generation_pilot_v1/human_review.html"] = review.encode("utf-8")
    template = io.StringIO(newline="")
    writer = csv.writer(template)
    writer.writerow(["case_id", "question", "answer", "human_faithfulness", "human_relevance_0_1_2", "human_visual_support", "reviewer", "notes"])
    for row in records:
        writer.writerow([row["case_id"], row["question"], row["answer"], "", "", "", "", ""])
    entries["rag/evaluation/results_rag_generation_pilot_v1/manual_answer_labels.csv"] = template.getvalue().encode("utf-8-sig")
    for relative, expected in chapter_sources.items():
        if digest(entries["rag/" + Path(relative).as_posix()]) != expected:
            raise ValueError("A source used in the chapter is missing from the review package")
    # Human edits are kept in the workspace, not copied into an automatically prepared sharing package.
    readme = ("# Local research review package\n\n"
        "Contains code, tests, editable chapters, figure sources, saved experiment reports, input hashes and bounded public RAG evidence. "
        "Bulk datasets, model weights, virtual environments, API keys and actual human label edits are excluded. A fresh blank review template is included.\n\n"
        "Read rag/data_discovery/EXTENSION_PROGRESS_2026_11_08.md and rag/docs/ELECTRONICS_REPRODUCTION.md. "
        "Data/encoders must be prepared separately before training; this is a code/report review package, not a self-contained offline deployment.\n\n"
        "The packaged RAG review page uses relative photo paths. Its source records retain original paths for provenance. "
        "Human label sheets remain in the owner's workspace. No files have been uploaded, published or sent to anyone.\n")
    entries["README_REVIEW_PACKAGE.md"] = readme.encode()
    secret = get_secret("GEMINI_API_KEY", "GOOGLE_API_KEY", "google_api_key", "gemini_api_key")
    for name, content in entries.items():
        if (secret and secret.encode() in content) or API_KEY_PATTERN.search(content):
            raise ValueError(f"Potential credential found in allowed file; bundle not written: {name}")
    manifest = {"source_sha256": digest(Path(__file__).read_bytes()), "files": {
        name: {"sha256": digest(content), "bytes": len(content)} for name, content in sorted(entries.items())},
        "scope": "Prepared locally only; explicit code/report allowlist, no human labels/secrets/bulk data/weights."}
    entries["REVIEW_PACKAGE_MANIFEST.json"] = json.dumps(manifest, indent=2).encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=COMPRESSION_LEVEL) as archive:
        for name, content in sorted(entries.items()):
            archive.writestr(name, content)
    with zipfile.ZipFile(args.output) as archive:
        if archive.testzip() is not None:
            raise ValueError("Review zip failed CRC verification")
        for name, info in manifest["files"].items():
            if digest(archive.read(name)) != info["sha256"]:
                raise ValueError("Review archive hash mismatch")
    print(json.dumps({"output": str(args.output), "files": len(entries), "bytes": args.output.stat().st_size,
        "sha256": digest(args.output.read_bytes()), "uploaded": False}, indent=2))


if __name__ == "__main__":
    main()

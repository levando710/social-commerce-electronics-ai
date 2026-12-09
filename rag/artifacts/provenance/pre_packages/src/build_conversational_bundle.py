"""Explicit portable allowlist for query-supervised CPU training; excludes encoders and secrets."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from recsys_data import ROOT, InteractionData, load_features, sha256

SCRIPTS = ("train_conversational_joint.py", "conversational_joint.py", "train_recsys_portable.py", "train_recsys.py",
    "recsys_models.py", "recsys_data.py", "prepare_corpus.py", "catalog_schema.py", "bm25.py", "dense_search.py",
    "evaluate_connected_retrieval.py", "analyze_connected_results.py", "audit_conversational_results.py", "run_conversational_joint.ps1", "project_layout.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / 'artifacts/cache/transfer/conversational_joint_v1.zip')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Keep existing bundles; use a new output")
    split = ROOT / 'data/external/benchmarks/connected_phones_v1'
    feature_dir = ROOT / 'artifacts/cache/connected_features_v1'
    query_dir = ROOT / 'artifacts/cache/connected_query_vectors_v1'
    result_dir = ROOT / 'artifacts/evaluation/results_conversational_joint_v1'
    audit_dir = ROOT / 'artifacts/evaluation/results_conversational_joint_analysis_v1'
    model_dir = ROOT / 'artifacts/models/joint/conversational_v1'
    data = InteractionData(split)
    _, features = load_features(feature_dir, data)
    experiment = json.loads((result_dir / "experiment.json").read_text(encoding="utf-8"))
    audit = json.loads((audit_dir / "analysis.json").read_text(encoding="utf-8"))
    if audit["experiment_sha256"] != sha256(result_dir / "experiment.json") or len(audit["verified_checkpoints"]) != len(experiment["runs"]):
        raise ValueError("Audit does not verify this complete experiment")
    if audit["source_sha256"] != sha256(ROOT / 'src/audit_conversational_results.py'):
        raise ValueError("Audit source changed")
    if experiment["split_manifest_sha256"] != sha256(split / "manifest.json") or experiment["feature_manifest_sha256"] != sha256(feature_dir / "manifest.json"):
        raise ValueError("Training inputs changed")
    for name, digest in experiment["source_sha256"].items():
        if sha256(ROOT / "src" / name) != digest:
            raise ValueError("Current training source differs from experiment")
    files = [ROOT / 'src' / name for name in SCRIPTS]
    files += [ROOT / 'requirements/requirements-training.txt', ROOT / 'docs/guides/TRAINING_ON_LOW_RAM.md', ROOT / "docs/CONVERSATIONAL_JOINT_METHOD.md", ROOT / "docs/CONNECTED_MULTIMODAL_METHOD.md",
              ROOT / 'data/discovery/CONVERSATIONAL_EXPERIMENT_PLAN_2026_10_29.md']
    files += [split / name for name in (*data.manifest["artifacts_sha256"], "manifest.json")]
    files += [feature_dir / name for name in (*features["artifacts_sha256"], "manifest.json")]
    files += [query_dir / name for name in ("text.npz", "text_manifest.json")]
    if experiment["query_manifest_sha256"] != sha256(query_dir / "text_manifest.json"):
        raise ValueError("Query manifest changed")
    query_manifest = json.loads((query_dir / "text_manifest.json").read_text(encoding="utf-8"))
    if sha256(query_dir / "text.npz") != query_manifest["sha256"]:
        raise ValueError("Query vectors changed")
    for run in experiment["runs"]:
        directory = model_dir / run["method"] / f"seed_{run['seed']}"
        for name, digest in run["artifacts_sha256"].items():
            if sha256(directory / name) != digest:
                raise ValueError("Selected checkpoint/export changed")
        files += [directory / name for name in ("checkpoint.pt", "embeddings.npz", "training.json")]
    for directory in (result_dir, audit_dir):
        files += [path for path in directory.rglob("*") if path.is_file()]
    entries = {f"rag/{path.relative_to(ROOT).as_posix()}": path for path in files}
    entries["config/layout.json"] = ROOT.parent / "config/layout.json"
    manifest = {"files": {name: sha256(path) for name, path in sorted(entries.items())},
        "experiment_sha256": sha256(result_dir / "experiment.json"),
        "scope": "CPU query/graph training with precomputed features and query vectors; no raw images, pretrained encoders, secrets or venv."}
    readme = """# Portable conversational joint training

Extract outside the original project, preserve the rag/ layout, and open PowerShell in the extracted directory.
Install Python 3.10; create a new environment (do not copy a venv between machines):

    py -3.10 -m venv .venvs/rag
    .\\.venvs\\rag\\Scripts\\python.exe -m pip install numpy==2.2.6
    .\\.venvs\\rag\\Scripts\\python.exe -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu

These are the versions used by this experiment. See rag/docs/guides/TRAINING_ON_LOW_RAM.md for scope and limits.
The bundle already contains all nine selected models. Verify/reuse without retraining:

    .\\rag\\src\\run_conversational_joint.ps1 -Resume

No Gemini key, CLIP/MiniLM download or GPU is needed: item/query vectors are included.
For a new experiment, invoke train_conversational_joint.py with new --models and --output directories.
Do not edit a frozen experiment's source/config and expect --resume to accept it.
The included measurements are simulated first-query ranking, not human dialogue/answer quality.
"""
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for name, path in sorted(entries.items()):
            archive.write(path, name)
        archive.writestr("training_bundle_manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("README.md", readme)
    with zipfile.ZipFile(temporary) as archive:
        for name, digest in manifest["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError("Packaged file mismatch")
    temporary.replace(args.output)
    print(json.dumps({"file": str(args.output), "bytes": args.output.stat().st_size, "sha256": sha256(args.output), "files": len(entries)}, indent=2))


if __name__ == "__main__":
    main()

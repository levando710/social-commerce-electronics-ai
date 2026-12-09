"""Package only the explicit training allowlist; never include keys, .env or a venv."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

from recsys_data import InteractionData, ROOT, load_features, sha256

SCRIPTS = ("train_recsys_portable.py", "train_recsys.py", "recsys_models.py", "recsys_data.py",
           "prepare_corpus.py", "run_portable_training.ps1", "run_connected_multimodal.ps1",
           "verify_recsys_checkpoints.py", "run_handset_training.ps1", "project_layout.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=ROOT / 'data/external/benchmarks/connected_phones_v1')
    parser.add_argument("--output", type=Path, default=ROOT / 'artifacts/cache/transfer/connected_training_cpu_v1.zip')
    parser.add_argument("--run", help="Optional completed/interrupted run name to carry checkpoints and the exact experiment plan")
    parser.add_argument("--features", type=Path, help="Include a verified feature store for multimodal training")
    args = parser.parse_args()
    data = InteractionData(args.split)
    try:
        relative_split = args.split.resolve().relative_to(ROOT.resolve())
    except ValueError as exc:
        raise ValueError("Split must be inside rag for portable relative paths") from exc
    files = {f"rag/src/{name}": ROOT / 'src' / name for name in SCRIPTS}
    files["config/layout.json"] = ROOT.parent / "config/layout.json"
    for name in ('requirements/requirements-training.txt', 'docs/guides/TRAINING_ON_LOW_RAM.md', 'docs/guides/HANDSET_TRAINING.md'):
        files[f"rag/{name}"] = ROOT / name
    for name in (*data.manifest["artifacts_sha256"], "manifest.json"):
        files[(Path("rag") / relative_split / name).as_posix()] = args.split / name
    feature_digest = None
    if args.features:
        _, feature_manifest = load_features(args.features, data)
        relative_features = args.features.resolve().relative_to(ROOT.resolve())
        for name in (*feature_manifest["artifacts_sha256"], "manifest.json"):
            files[(Path("rag") / relative_features / name).as_posix()] = args.features / name
        feature_digest = sha256(args.features / "manifest.json")
    if args.run:
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.run):
            raise ValueError("Run must be a single directory name")
        results = ROOT / 'artifacts/evaluation' / f"results_{args.run}"
        models = ROOT / 'artifacts/models/recommendation' / args.run
        plan = json.loads((results / "run_plan.json").read_text(encoding="utf-8"))
        if plan["split_manifest_sha256"] != sha256(args.split / "manifest.json"):
            raise ValueError("Run belongs to another split")
        if plan["feature_manifest_sha256"] != feature_digest:
            raise ValueError("Include exactly the verified --features used by this run")
        if (results / "INVALIDATED.md").exists():
            raise ValueError("Do not package an invalidated experiment")
        if (results / "experiment.json").exists():
            verification = json.loads((results / "checkpoint_verification.json").read_text(encoding="utf-8"))
            if not verification["all_passed"] or verification["experiment_sha256"] != sha256(results / "experiment.json"):
                raise ValueError("Verify all selected checkpoints against this experiment before packaging")
            if verification["source_sha256"] != sha256(ROOT / 'src/verify_recsys_checkpoints.py'):
                raise ValueError("Checkpoint verification source changed")
        for name, digest in plan["source_sha256"].items():
            if sha256(ROOT / "src" / name) != digest:
                raise ValueError("Current source differs from checkpoint contract; restore its source snapshot before packaging")
        for directory in (results, models):
            for path in sorted(directory.rglob("*")):
                if path.is_file() and path.suffix != ".tmp":
                    if path.name == "progress.pt" and (path.parent / "training.json").exists():
                        continue  # Completed runs reuse selected weights; only unfinished runs need optimizer/RNG.
                    files[(Path("rag") / path.relative_to(ROOT)).as_posix()] = path
    for path in files.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    manifest = {"split_manifest_sha256": sha256(args.split / "manifest.json"),
                "files": {name: sha256(path) for name, path in sorted(files.items())},
                "feature_manifest_sha256": feature_digest,
                "scope": "Frozen training data and optional precomputed multimodal features; pretrained encoders, original images and API credentials excluded"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError("Bundle exists; use a new output path")
    temporary = args.output.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, name)
        archive.writestr("training_bundle_manifest.json", json.dumps(manifest, indent=2))
    # Read back every member and verify the actual package before calling it ready.
    with zipfile.ZipFile(temporary) as archive:
        for name, digest in manifest["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError(f"Bundle checksum mismatch: {name}")
    temporary.replace(args.output)
    print(json.dumps({"path": str(args.output), "bytes": args.output.stat().st_size,
                      "sha256": sha256(args.output), "files": len(files)}, indent=2))


if __name__ == "__main__":
    main()

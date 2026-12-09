"""Package the minimal allowlist for a real CUDA optimizer-step diagnostic, without credentials."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from recsys_data import ROOT, InteractionData, load_features, sha256

SCRIPT_ALLOWLIST = ("check_training_device.py", "recsys_models.py", "recsys_data.py", "prepare_corpus.py", "project_layout.py")
DOC_ALLOWLIST = ("GPU_TONIGHT_2026_11_07.md", "RESEARCH_AUDIT_2026_11_07.md")
ZIP_COMPRESSION_LEVEL = 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / 'artifacts/cache/transfer/gpu_device_check_2026_11_07.zip')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Keep prior bundle; choose a new output")
    split = ROOT / 'data/external/benchmarks/handsets_only_v2'
    features = ROOT / 'artifacts/cache/handset_features_v1'
    data = InteractionData(split)
    _, feature_manifest = load_features(features, data)
    files = {f"rag/src/{name}": ROOT / 'src' / name for name in SCRIPT_ALLOWLIST}
    files["config/layout.json"] = ROOT.parent / "config/layout.json"
    files.update({f"rag/docs/{name}": ROOT / "docs" / name for name in DOC_ALLOWLIST})
    for directory, manifest in ((split, data.manifest), (features, feature_manifest)):
        for name in (*manifest["artifacts_sha256"], "manifest.json"):
            path = directory / name
            files[(Path("rag") / path.relative_to(ROOT)).as_posix()] = path
    manifest = {"purpose": "Diagnostic only; not the pending main Electronics experiment or a generation runtime.",
        "source_sha256": sha256(Path(__file__)), "files": {name: sha256(path) for name, path in sorted(files.items())},
        "entrypoint": 'rag/src/check_training_device.py', "api_credentials_included": False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=ZIP_COMPRESSION_LEVEL) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, name)
        archive.writestr("device_check_bundle_manifest.json", json.dumps(manifest, indent=2))
    with zipfile.ZipFile(temporary) as archive:
        for name, digest in manifest["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError(f"Packaged artifact hash mismatch: {name}")
    temporary.replace(args.output)
    print(json.dumps({"output": str(args.output), "bytes": args.output.stat().st_size,
        "files": len(files), "sha256": sha256(args.output)}, indent=2))


if __name__ == "__main__":
    main()

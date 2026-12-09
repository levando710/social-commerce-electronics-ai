"""Read-only evidence inventory for the supervisor's chapter 1/2 review; zero API calls."""
from __future__ import annotations
from project_layout import recorded_source

import argparse
import json
from pathlib import Path

from audit_training_readiness import audit
from offline_doctor import audit as audit_phone_handoff
from recsys_data import ROOT, sha256

AUDIT_DATE = "2026-11-07"
SELECTED_EXPERIMENTS = (
    ("connected_multimodal_v2", 'artifacts/models/recommendation/connected_multimodal_v2'),
    ("conversational_joint_v1", 'artifacts/models/joint/conversational_v1'),
)
DATASET_CONFIGURATIONS = (
    ("handsets_only_v2", "handset_features_v1"),
    ("connected_phones_v1", "connected_features_v1"),
    ("electronics_v1", None),
)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def inventory():
    result = {"audit_date": AUDIT_DATE, "api_calls": 0, "training_runs": 0,
        "scope": "Validate existing evidence; not a new relevance benchmark, acceptance percentage, or proof of CUDA compatibility.",
        "phone_handoff": audit_phone_handoff(), "datasets": {}, "selected_additional_experiments": {}}
    for name, features in DATASET_CONFIGURATIONS:
        result["datasets"][name] = audit(ROOT / 'data/external/benchmarks' / name,
            features=ROOT / 'artifacts/cache' / features if features else None)
    source_manifest = ROOT / 'data/external/download_manifest.json'
    download = read_json(source_manifest)
    result["downloaded_sources"] = {}
    for key in ("ecommerce_user_sim", "vogue"):
        entry = download[key]
        for row in entry["files"]:
            path = ROOT / 'data/external' / key / row["path"]
            if sha256(path) != row["sha256"]:
                raise ValueError(f"Downloaded source changed: {key}/{row['path']}")
        result["downloaded_sources"][key] = {"repo": entry["repo"], "revision": entry["revision"],
            "verified_files": len(entry["files"]), "manifest_sha256": sha256(source_manifest)}
    archive_manifest = ROOT / 'data/external/amazon_5core/manifest.json'
    archive = read_json(archive_manifest)
    path = archive_manifest.parent / "Cell_Phones_and_Accessories.csv.gz"
    if sha256(path) != archive["sha256"]:
        raise ValueError("Amazon rating-only archive changed")
    result["rating_only_archive"] = {k: archive[k] for k in ("url", "sha256", "bytes", "rows", "users", "items")}
    # Presence of a small derivative Electronics corpus is distinct from the original archive.
    result["original_electronics_archive_present"] = (archive_manifest.parent / "Electronics.csv.gz").exists()
    for name, model_root in SELECTED_EXPERIMENTS:
        directory = ROOT / 'artifacts/evaluation' / ("results_" + name)
        if (directory / "INVALIDATED.md").exists():
            raise ValueError(f"Invalidated result selected: {name}")
        experiment = read_json(directory / "experiment.json")
        for filename, digest in experiment["source_sha256"].items():
            if sha256(recorded_source(filename, digest)) != digest:
                raise ValueError(f"Training source changed: {filename}")
        for run in experiment["runs"]:
            path = ROOT / model_root / run["method"] / f"seed_{run['seed']}"
            for filename, digest in run["artifacts_sha256"].items():
                if sha256(path / filename) != digest:
                    raise ValueError(f"Model artifact changed: {path / filename}")
        result["selected_additional_experiments"][name] = {"runs": len(experiment["runs"]),
            "artifact_hashes_match": True, "experiment_sha256": sha256(directory / "experiment.json"),
            "summary": experiment["summary"]}
    candidates = read_json(ROOT / 'data/discovery/candidate_audit.json')
    result["vogue_previous_schema_audit"] = candidates["vogue"]
    answers = read_json(ROOT / 'artifacts/evaluation/results_handset_answers_v1/summary.json')
    result["historical_llm_diagnostic"] = {k: answers[k] for k in
        ("requested_answers", "generated", "judged", "claim_metrics")}
    result["thesis_chapters"] = [line for line in (ROOT / "docs/THESIS_DRAFT.md").read_text(encoding="utf-8").splitlines()
        if line.startswith("## ")]
    result["total_selected_model_runs_hash_checked"] = result["phone_handoff"]["model_runs_hash_checked"] + sum(
        r["runs"] for r in result["selected_additional_experiments"].values())
    result["source_sha256"] = sha256(Path(__file__))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / f"artifacts/evaluation/research_audit_{AUDIT_DATE.replace('-', '_')}/inventory.json")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Keep prior inventory; use a new output")
    result = inventory()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"output": str(args.output), "selected_model_runs_hash_checked": result["total_selected_model_runs_hash_checked"],
        "downloaded_sources": result["downloaded_sources"], "api_calls": 0}, indent=2))


if __name__ == "__main__":
    main()

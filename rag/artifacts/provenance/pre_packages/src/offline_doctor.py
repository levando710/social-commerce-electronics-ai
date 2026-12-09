"""Read-only audit of the phone-only offline handoff; never calls an API or trains."""
from project_layout import recorded_source
import json
from pathlib import Path

from recsys_data import ROOT, InteractionData, load_features, sha256
from handset_serving import HandsetRuntime
from review_app import ReviewStore, SCHEMAS


def audit():
    data = InteractionData(ROOT / 'data/external/benchmarks/handsets_only_v2')
    runtime = HandsetRuntime()
    checks = []
    for name in ("handset_features_v1", "handset_features_ram_quarantine_v2"):
        _, manifest = load_features(ROOT / 'artifacts/cache' / name, data)
        checks.append({"feature_store": name, "manifest_sha256": sha256(ROOT / 'artifacts/cache' / name / "manifest.json")})
    runs = 0
    for result, models in (
        ("results_handsets_lightgcn_v1", 'artifacts/models/recommendation/handsets_lightgcn_v1'),
        ("results_handsets_multimodal_v1", 'artifacts/models/recommendation/handsets_multimodal_v1'),
        ("results_handsets_ram_quarantine_v1", 'artifacts/models/recommendation/handsets_ram_quarantine_v1'),
        ("results_rule_joint_v1", 'artifacts/models/joint/rule_phone_v1'),
    ):
        directory = ROOT / 'artifacts/evaluation' / result
        if (directory / "INVALIDATED.md").exists():
            raise ValueError(f"Invalidated experiment: {result}")
        report = json.loads((directory / "experiment.json").read_text(encoding="utf-8"))
        if report["split_manifest_sha256"] != sha256(data.directory / "manifest.json"):
            raise ValueError(f"Split mismatch: {result}")
        for name, digest in report["source_sha256"].items():
            if sha256(recorded_source(name, digest)) != digest:
                raise ValueError(f"Training source changed: {result}/{name}")
        for run in report["runs"]:
            path = ROOT / models / run["method"] / f"seed_{run['seed']}"
            for name, digest in run["artifacts_sha256"].items():
                if sha256(path / name) != digest:
                    raise ValueError(f"Model artifact changed: {path / name}")
            runs += 1
        checks.append({"experiment": result, "runs": len(report["runs"]), "artifact_hashes_match": True})
    source = ROOT / 'artifacts/evaluation/rule_phone_conversations_v1'
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    for name, digest in manifest["artifacts_sha256"].items():
        if sha256(source / name) != digest:
            raise ValueError(f"Rule fixtures changed: {name}")
    store = ReviewStore()
    from handset_reviews import ReviewEvidence
    opinions = ReviewEvidence()
    checks.append({"train_only_review_opinions": len(opinions.documents)})
    progress = {kind: store.task(kind, 0)["progress"] for kind in SCHEMAS}
    return {"all_passed": True, "api_calls": 0, "training_runs": 0, "device": "cpu",
        "catalog_items": data.n_items, "users": data.n_users, "model_runs_hash_checked": runs,
        "checks": checks, "human_review": progress,
        "scope": "Artifact hashes and data invariants; recorded source is verified against exact preserved snapshots after layout migration. Numerical checkpoint reconstruction is not rerun.",
        "remaining_evidence": ["Human labels", "Observed conversations/user study", "LLM generation/faithfulness evaluation", "Advisor confirmation of phone-only scope"],
        "runtime_manifest_sha256": sha256(runtime.path / "manifest.json")}


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))

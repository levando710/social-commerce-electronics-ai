"""Proposal C3: give items without training interactions a graph embedding predicted from their content.

A ridge regression maps content (text vector, image vector, image mask) to the trained item vector and bias.  It is
fitted only on items that have a training interaction and applied only to those that have none, so nothing held out
is used.  The two settings (ridge strength, scale of the predicted vectors) are chosen on validation across all
seeds of one base model; test is computed once for the chosen setting of each ablation.
"""
from __future__ import annotations
from phone_assistant.common.project_layout import PROJECT_ROOT, source_path

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from phone_assistant.recommendation.group_ranking import rank_targets, ranking_metrics, target_labels
from phone_assistant.recommendation.recsys_data import InteractionData, ROOT, load_features, sha256

PROTOCOL = PROJECT_ROOT / "config/experiments/group_study_v1.json"
VARIANTS = {"text and image": (True, True), "text only": (True, False), "image only": (False, True)}


def content_matrix(features, use_text, use_image, device):
    normalize = torch.nn.functional.normalize
    parts = []
    if use_text:
        parts.append(normalize(torch.as_tensor(features["text"], dtype=torch.float32, device=device)))
    if use_image:
        parts.append(normalize(torch.as_tensor(features["image"], dtype=torch.float32, device=device)))
        parts.append(torch.as_tensor(features["image_mask"], dtype=torch.float32, device=device)[:, None])
    parts.append(torch.ones((len(features["image_mask"]), 1), device=device))  # intercept
    return torch.cat(parts, dim=1)


def ridge(inputs, targets, strength):
    """Closed-form ridge regression; the intercept (last column) is not penalised."""
    inputs, targets = inputs.double(), targets.double()
    penalty = torch.eye(inputs.shape[1], dtype=torch.float64, device=inputs.device) * strength
    penalty[-1, -1] = 0
    return torch.linalg.solve(inputs.T @ inputs + penalty, inputs.T @ targets).float()


def predict_cold(items, bias, content, warm, strength):
    """(vectors rescaled to the mean warm norm, bias) predicted for the rows without training interactions."""
    weights = ridge(content[warm], torch.cat((items[warm], bias[warm, None]), dim=1), strength)
    predicted = content[~warm] @ weights
    vectors = predicted[:, :-1]
    ratio = items[warm].norm(dim=1).mean() / vectors.norm(dim=1).mean().clamp(min=1e-12)
    return vectors * ratio, predicted[:, -1]


def replace_cold(items, bias, warm, prediction, scale):
    new_items, new_bias = items.clone(), bias.clone()
    new_items[~warm] = prediction[0] * scale
    new_bias[~warm] = prediction[1]
    return new_items, new_bias


def mapped_items(items, bias, content, warm, strength, scale):
    """Copies of (items, bias) in which only the rows without training interactions are replaced."""
    return replace_cold(items, bias, warm, predict_cold(items, bias, content, warm, strength), scale)


def base_runs(protocol, evaluation):
    """(method, vector files, contract): highest mean validation NDCG@10 over the final seeds, then HR@10.

    Uses validation only and requires every final seed of every method, so the base cannot be picked by hand.
    """
    selection = json.loads((evaluation / "selection.json").read_text(encoding="utf-8"))
    scores, contracts = {}, []
    for method in protocol["learned_methods"]:
        runs = [json.loads((evaluation / "final" / method / f"{selection[method]['setting_id']}_seed{seed}.json")
                           .read_text(encoding="utf-8")) for seed in protocol["final_seeds"]]
        contracts += [run["contract"] for run in runs]
        scores[method] = (float(np.mean([run["validation"]["ndcg@10"] for run in runs])),
                          float(np.mean([run["validation"]["hr@10"] for run in runs])))
    if any(contract != contracts[0] for contract in contracts):
        raise ValueError("Final runs come from different setups")
    method = max(protocol["learned_methods"], key=lambda name: scores[name])  # first listed wins an exact tie
    vectors = [evaluation / "final" / method / f"{selection[method]['setting_id']}_seed{seed}.vectors.npz"
               for seed in protocol["final_seeds"]]
    return method, vectors, contracts[0]


def sliced_metrics(ranks, data, split):
    _, cold = target_labels(data, split, {})
    return {name: ranking_metrics(ranks[mask]) for name, mask in
            (("all", np.ones(len(ranks), dtype=bool)), ("cold", cold), ("warm", ~cold))}


def choose(settings, base_warm, tolerance=0.05):
    """Highest cold HR@10 among settings whose warm NDCG@10 stays within the tolerance of the base model."""
    allowed = [row for row in settings if row["warm_ndcg@10"] >= (1 - tolerance) * base_warm]
    if not allowed:
        return None
    return max(allowed, key=lambda row: (row["cold_hr@10"], row["warm_ndcg@10"]))


def run(data, features, vector_files, protocol, output, device):
    config = protocol["primary_comparisons"]["C3_cold_start"]
    warm = torch.as_tensor(data.item_degree > 0, device=device)
    seeds = {}
    for path in vector_files:
        with np.load(path, allow_pickle=False) as stored:
            seeds[path.name.split(".")[0]] = [torch.as_tensor(stored[key], device=device)
                                              for key in ("users", "items", "bias")]
    base = {name: sliced_metrics(rank_targets(*vectors, data, "validation"), data, "validation")
            for name, vectors in seeds.items()}
    base_warm = float(np.mean([metrics["warm"]["ndcg@10"] for metrics in base.values()]))
    result = {"base_validation": base, "variants": {}}
    arrays = {}
    for variant, (use_text, use_image) in VARIANTS.items():
        content = content_matrix(features, use_text, use_image, device)
        settings = []
        for strength in config["ridge_lambdas"]:
            predictions = {name: predict_cold(items, bias, content, warm, strength)
                           for name, (_, items, bias) in seeds.items()}
            for scale in config["scales"]:
                metrics = []
                for name, (users, items, bias) in seeds.items():
                    new_items, new_bias = replace_cold(items, bias, warm, predictions[name], scale)
                    ranks = rank_targets(users, new_items, new_bias, data, "validation")
                    metrics.append(sliced_metrics(ranks, data, "validation"))
                settings.append({"lambda": strength, "scale": scale,
                                 "cold_hr@10": float(np.mean([m["cold"]["hr@10"] for m in metrics])),
                                 "warm_ndcg@10": float(np.mean([m["warm"]["ndcg@10"] for m in metrics]))})
        chosen = choose(settings, base_warm)
        entry = {"validation_settings": settings, "chosen": chosen, "test": {}}
        if chosen is not None:  # otherwise no setting met the non-inferiority rule and there is nothing to test
            for name, (users, items, bias) in seeds.items():
                new_items, new_bias = mapped_items(items, bias, content, warm, chosen["lambda"], chosen["scale"])
                ranks = rank_targets(users, new_items, new_bias, data, "test")
                entry["test"][name] = sliced_metrics(ranks, data, "test")
                arrays[f"{variant.replace(' ', '_')}__{name}"] = ranks
        result["variants"][variant] = entry
        print(f"{variant}: chosen {chosen}", flush=True)
    output.mkdir(parents=True)
    np.savez_compressed(output / "ranks.npz", **arrays)
    (output / "experiment.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation", type=Path, default=ROOT / "artifacts/evaluation/group_study_v1")
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--split", type=Path, default=ROOT / "data/external/benchmarks/product_groups_v1")
    parser.add_argument("--features", type=Path, default=ROOT / "artifacts/cache/group_features_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/evaluation/group_study_cold_mapping_v1")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Test was already computed here; keep it and use a new output for a changed method")
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    method, files, base_contract = base_runs(protocol, args.evaluation)
    if base_contract["split_manifest_sha256"] != sha256(args.split / "manifest.json"):
        parser.error("The final runs were trained on another split")
    print(f"base model: {method}", flush=True)
    data = InteractionData(args.split)
    features, _ = load_features(args.features, data)
    result = run(data, features, files, protocol, args.output, args.device)
    record = {"protocol_sha256": sha256(args.protocol), "split_manifest_sha256": sha256(args.split / "manifest.json"),
              "source_sha256": sha256(source_path("fit_cold_mapping.py")),
              "base_method": method, "base_contract": base_contract,
              "vector_sha256": {path.name: sha256(path) for path in files}}
    (args.output / "contract.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps({name: entry["chosen"] for name, entry in result["variants"].items()}, indent=2), flush=True)


if __name__ == "__main__":
    main()

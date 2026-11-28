"""Tables and paired tests of the product-group study, computed from saved ranks only.

Per-user values are first averaged over seeds, so the bootstrap resamples users (the unit that was sampled), not runs.
The primary comparisons are the ones named in the protocol; Holm's correction is applied across them.
"""
from __future__ import annotations
from phone_assistant.common.project_layout import PROJECT_ROOT

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from phone_assistant.recommendation.group_ranking import target_labels
from phone_assistant.recommendation.recsys_data import InteractionData, ROOT

PROTOCOL = PROJECT_ROOT / "config/experiments/group_study_v1.json"


def per_user(ranks, metric):
    """ranks: (seeds, users) -> one value per user, averaged over seeds."""
    name, k = metric.split("@")
    ranks = np.atleast_2d(ranks)
    hit = ranks <= int(k)
    values = hit.astype(float) if name == "hr" else np.where(hit, 1 / np.log2(ranks + 1), 0.0)
    return values.mean(axis=0)


def bootstrap_mean(values, resamples=10000, seed=2026, block=200):
    """Bootstrap distribution of the mean over users."""
    rng = np.random.default_rng(seed)
    means = np.empty(resamples)
    for start in range(0, resamples, block):
        size = min(block, resamples - start)
        means[start:start + size] = values[rng.integers(len(values), size=(size, len(values)))].mean(axis=1)
    return means


def sign_flip_p(difference, resamples=100000, seed=2026, block=2000):
    """Two-sided paired permutation test: under the null the sign of each user's difference is exchangeable.

    Users without a difference carry no information, so only the others are flipped.
    """
    values = difference[difference != 0]
    if not len(values):
        return 1.0
    rng = np.random.default_rng(seed)
    observed = abs(values.sum())
    reached = 0
    for start in range(0, resamples, block):
        size = min(block, resamples - start)
        signs = rng.integers(0, 2, size=(size, len(values))) * 2.0 - 1.0
        reached += int((np.abs(signs @ values) >= observed - 1e-12).sum())
    return (reached + 1) / (resamples + 1)


def paired_comparison(first, second, resamples=10000):
    """first - second over the same users: 95% bootstrap interval, permutation p-value and paired effect size."""
    difference = first - second
    means = bootstrap_mean(difference, resamples)
    spread = difference.std(ddof=1) if len(difference) > 1 else 0.0
    mean = float(difference.mean())
    return {"users": int(len(difference)), "users_differing": int((difference != 0).sum()),
            "mean_first": float(first.mean()), "mean_second": float(second.mean()), "difference": mean,
            "ci95": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
            "p_permutation": float(sign_flip_p(difference)),
            "effect_size_dz": float(mean / spread) if spread else (0.0 if mean == 0 else None)}


def non_inferiority(mapped, base, tolerance=0.05, resamples=10000):
    """Is ``mapped`` at least (1 - tolerance) of ``base``? Shown if the 2.5% bootstrap bound of the gap exceeds 0."""
    gap = mapped - (1 - tolerance) * base
    lower = float(np.percentile(bootstrap_mean(gap, resamples), 2.5))
    return {"users": int(len(gap)), "mean_mapped": float(mapped.mean()), "mean_base": float(base.mean()),
            "tolerance": tolerance, "lower_bound_of_gap": lower, "non_inferior": lower > 0}


def holm(p_values):
    """Holm step-down adjusted p-values, in the input order."""
    order = np.argsort(p_values)
    adjusted, running = np.empty(len(p_values)), 0.0
    for position, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - position) * p_values[index]))
        adjusted[index] = running
    return adjusted.tolist()


def slice_masks(data, item_groups, protocol):
    groups, cold = target_labels(data, "test", item_groups)
    masks = {"all": np.ones(len(groups), dtype=bool)}
    masks.update({name: groups == name for name in protocol["groups"]})
    masks["three_groups"] = np.isin(groups, protocol["groups"])
    masks.update(warm=~cold, cold=cold)
    return masks


def load_ranks(evaluation, cold_mapping, protocol):
    """(method -> (seeds, users) test ranks, base method of the mapping), after checking all come from one setup."""
    reference = json.loads((evaluation / "reference/reference.json").read_text(encoding="utf-8"))
    contract = reference["contract"]
    ranks = {}
    with np.load(evaluation / "reference/ranks.npz") as stored:
        for name in reference["metrics"]:
            ranks[name] = np.atleast_2d(stored[f"{name}_test"])
    selection = json.loads((evaluation / "selection.json").read_text(encoding="utf-8"))
    ablations = protocol.get("ablation_methods", {})
    for method in [*protocol["learned_methods"], *ablations]:
        setting = selection[ablations.get(method, method)]["setting_id"]
        rows = []
        for seed in protocol["final_seeds"]:
            stem = evaluation / "final" / method / f"{setting}_seed{seed}"
            if json.loads(Path(f"{stem}.json").read_text(encoding="utf-8"))["contract"] != contract:
                raise ValueError(f"Run from another setup: {method} seed {seed}")
            with np.load(f"{stem}.ranks.npz") as stored:
                rows.append(stored["test"])
        ranks[method] = np.stack(rows)
    record = json.loads((cold_mapping / "contract.json").read_text(encoding="utf-8"))
    if record["base_contract"] != contract:
        raise ValueError("The cold-start mapping was fitted on another setup")
    mapped = json.loads((cold_mapping / "experiment.json").read_text(encoding="utf-8"))
    with np.load(cold_mapping / "ranks.npz") as stored:
        for variant, entry in mapped["variants"].items():
            if entry["chosen"] is None:  # a real outcome: no setting kept warm items within the tolerance
                continue
            name = variant.replace(" ", "_")
            rows = [stored[key] for key in sorted(stored.files) if key.split("__")[0] == name]
            if len(rows) != len(protocol["final_seeds"]):
                raise ValueError(f"Missing seeds in the mapping results of {variant}")
            ranks[f"cold_mapping_{name}"] = np.stack(rows)
    return ranks, record["base_method"]


def primary_comparisons(ranks, masks, protocol):
    """Every registered comparison appears, so the Holm family has a fixed size."""
    rows = []
    c3 = protocol["primary_comparisons"]["C3_cold_start"]
    for baseline in c3["baselines"]:
        rows.append(("C3_cold_start", "cold_mapping_text_and_image", baseline, c3["slice"], c3["metric"]))
    c5 = protocol["primary_comparisons"]["C5_group_modality_gate"]
    for group in c5["slice"]:
        for baseline in c5["baselines"]:
            rows.append(("C5_group_modality_gate", "graph_gated", baseline, group, c5["metric"]))
    result = []
    for proposal, method, baseline, part, metric in rows:
        row = {"proposal": proposal, "method": method, "baseline": baseline, "slice": part, "metric": metric}
        if method not in ranks:  # no eligible mapping setting: counted as not significant, never dropped
            row.update(difference=None, ci95=None, p_permutation=1.0, note="no setting met the warm-item limit")
        else:
            row.update(paired_comparison(per_user(ranks[method], metric)[masks[part]],
                                         per_user(ranks[baseline], metric)[masks[part]]))
        result.append(row)
    for row, adjusted in zip(result, holm([row["p_permutation"] for row in result])):
        row["p_holm"] = adjusted
    return result


def supplementary_comparisons(ranks, masks, base, protocol):
    """Outside the Holm family: what the mapping adds to its base, its warm-item limit, and the gate control."""
    result = {"base_method": base}
    mapped = "cold_mapping_text_and_image"
    if mapped in ranks and masks["warm"].any():
        result["warm_non_inferiority"] = non_inferiority(per_user(ranks[mapped], "ndcg@10")[masks["warm"]],
                                                         per_user(ranks[base], "ndcg@10")[masks["warm"]])
        for name, part, metric in (("cold_mapping_vs_base", "cold", "hr@10"), ("all_targets_vs_base", "all", "ndcg@10")):
            result[name] = paired_comparison(per_user(ranks[mapped], metric)[masks[part]],
                                             per_user(ranks[base], metric)[masks[part]])
    if "graph_shared_gate" in ranks:
        result["group_gates_vs_shared_gate"] = {
            group: paired_comparison(per_user(ranks["graph_gated"], "ndcg@10")[masks[group]],
                                     per_user(ranks["graph_shared_gate"], "ndcg@10")[masks[group]])
            for group in protocol["groups"] if masks[group].any()}
    return result


def analyze(data, item_groups, protocol, evaluation, cold_mapping, output):
    masks = slice_masks(data, item_groups, protocol)
    ranks, base = load_ranks(evaluation, cold_mapping, protocol)
    if any(values.shape[1] != len(masks["all"]) for values in ranks.values()):
        raise ValueError("A rank file does not cover the test targets of this split")
    table = []
    for method, values in ranks.items():
        for metric in protocol["report"]["metrics"]:
            users = per_user(values, metric)
            seed_values = [per_user(row, metric) for row in values]
            for name, mask in masks.items():
                if not mask.any():
                    continue
                means = bootstrap_mean(users[mask])
                by_seed = [row[mask].mean() for row in seed_values]
                table.append({"method": method, "slice": name, "metric": metric, "users": int(mask.sum()),
                              "seeds": len(values), "mean": float(users[mask].mean()),
                              "sd_over_seeds": float(np.std(by_seed, ddof=1)) if len(by_seed) > 1 else 0.0,
                              "ci95_low": float(np.percentile(means, 2.5)),
                              "ci95_high": float(np.percentile(means, 97.5))})
    primary = primary_comparisons(ranks, masks, protocol)
    output.mkdir(parents=True)
    with (output / "metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    (output / "primary_comparisons.json").write_text(json.dumps(primary, indent=2), encoding="utf-8")
    (output / "supplementary.json").write_text(
        json.dumps(supplementary_comparisons(ranks, masks, base, protocol), indent=2), encoding="utf-8")
    return table, primary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--split", type=Path, default=ROOT / "data/external/benchmarks/product_groups_v1")
    parser.add_argument("--evaluation", type=Path, default=ROOT / "artifacts/evaluation/group_study_v1")
    parser.add_argument("--cold-mapping", type=Path, default=ROOT / "artifacts/evaluation/group_study_cold_mapping_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/evaluation/group_study_analysis_v1")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new output directory")
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    item_groups = json.loads((args.split / "item_groups.json").read_text(encoding="utf-8"))["groups"]
    _, primary = analyze(InteractionData(args.split), item_groups, protocol, args.evaluation, args.cold_mapping, args.output)
    print(json.dumps(primary, indent=2), flush=True)


if __name__ == "__main__":
    main()

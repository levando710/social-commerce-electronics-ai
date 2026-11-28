"""GPU experiments of the product-group study, driven by a protocol file written beforehand.

Phases: ``smoke`` times the heaviest settings (no accuracy is reported), ``tune`` scores every grid setting on
validation only, ``final`` repeats the selected setting of each method over several seeds and computes test once.
Every run is one JSON file, so an interrupted session is continued by repeating the command.
"""
from __future__ import annotations
from phone_assistant.common.project_layout import PROJECT_ROOT, source_path

import argparse
from collections import Counter
import importlib.metadata
import json
import os
from pathlib import Path
import random
import time

import numpy as np
import torch

from phone_assistant.recommendation.group_ranking import (NegativeSampler, content_vectors, popularity_vectors,
                                                          rank_targets, ranking_metrics, target_labels)
from phone_assistant.recommendation.modality_gate import make_group_model
from phone_assistant.recommendation.recsys_data import InteractionData, ROOT, load_features, sha256

PROTOCOL = PROJECT_ROOT / "config/experiments/group_study_v1.json"
SOURCES = ("train_group_recsys.py", "group_ranking.py", "modality_gate.py", "recsys_models.py", "recsys_data.py")


def grid_for(protocol, method):
    """[(setting id, full setting)] for one method; every method gets the same number of settings."""
    settings = list(protocol["grid"])
    layerless = protocol.get("grid_without_layers", {})
    if method in layerless.get("methods", []):
        for old, new in zip(layerless["replace"], layerless["with"]):
            settings[settings.index(old)] = new
    result = [(f"g{number:02d}", {**protocol["base"], **setting}) for number, setting in enumerate(settings)]
    if len({json.dumps(setting, sort_keys=True) for _, setting in result}) != len(result):
        raise ValueError(f"Duplicate grid settings for {method}")
    return result


def shared_specs(features, minimum):
    """Drop specification values carried by fewer than ``minimum`` items: such a node connects nothing."""
    count = Counter(token for tokens in features["specs"].values() for token in set(tokens))
    keep = {token for token, items in count.items() if items >= minimum}
    result = {**features, "specs": {item: [token for token in tokens if token in keep]
                                    for item, tokens in features["specs"].items()}}
    if "spec_hierarchy" in features:
        hierarchy = features["spec_hierarchy"]
        values = {token: name for token, name in hierarchy["value_to_attribute"].items() if token in keep}
        attributes = set(values.values())
        result["spec_hierarchy"] = {**hierarchy, "value_to_attribute": values, "attribute_to_group": {
            name: group for name, group in hierarchy["attribute_to_group"].items() if name in attributes}}
    return result


def write_json(path, value):
    temporary = path.with_suffix(f".{os.getpid()}.tmp")  # two shards may write side by side
    temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
    temporary.replace(path)


def run_path(output, phase, method, setting_id, seed):
    return output / phase / method / f"{setting_id}_seed{seed}.json"


def train(method, setting, seed, data, features, training, device, item_groups=None):
    """Train with early stopping on validation. Returns the record and the vectors of the best epoch."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    building = time.perf_counter()
    model = make_group_model(method, data, features, item_groups or {}, dim=setting["dim"], layers=setting["layers"],
                             reg=setting["reg"], ssl_weight=setting["ssl_weight"]).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=setting["learning_rate"])
    sampler = None if method == "bm3" else NegativeSampler(data)
    pairs = data.pairs["train"]
    history, best, stale = [], None, 0
    started = time.perf_counter()
    build_seconds = started - building
    for epoch in range(1, training["max_epochs"] + 1):
        model.train()
        order = rng.permutation(len(pairs))
        total = 0.0
        for begin in range(0, len(pairs), setting["batch_size"]):
            batch = pairs[order[begin:begin + setting["batch_size"]]]
            users = torch.as_tensor(batch[:, 0].copy(), device=device)
            positives = torch.as_tensor(batch[:, 1].copy(), device=device)
            negatives = None if sampler is None else torch.as_tensor(sampler(batch[:, 0], rng), device=device)
            optimizer.zero_grad(set_to_none=True)
            loss = model.loss(users, positives, negatives)["total"]
            if not torch.isfinite(loss):
                raise ValueError(f"Nonfinite {method} loss at epoch {epoch}")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optimizer.step()
            total += float(loss.detach()) * len(batch) / len(pairs)
        record = {"epoch": epoch, "loss": total}
        if epoch % training["eval_every"] == 0 or epoch == training["max_epochs"]:
            model.eval()
            with torch.no_grad():
                vectors = [value.detach() for value in model.export_vectors()]
            record["validation"] = ranking_metrics(rank_targets(*vectors, data, "validation"))
            key = (record["validation"]["ndcg@10"], record["validation"]["hr@10"])
            if best is None or key > best["key"]:
                best = {"key": key, "epoch": epoch, "vectors": [value.clone().cpu() for value in vectors],
                        "gates": model.gates().detach().cpu().tolist() if hasattr(model, "gates") else None}
                stale = 0
            else:
                stale += 1
        history.append(record)
        if stale >= training["patience"]:
            break
    seconds = time.perf_counter() - started
    result = {"method": method, "setting": setting, "seed": seed, "best_epoch": best["epoch"],
              "epochs_run": len(history), "stopped_early": len(history) < training["max_epochs"],
              "train_seconds": seconds, "build_seconds": build_seconds, "history": history,
              "validation": next(r["validation"] for r in history if r["epoch"] == best["epoch"])}
    if best["gates"] is not None:
        result["gates_text_image_by_group"] = best["gates"]
    return result, best["vectors"]


def evaluate_fixed(vectors, data):
    """Ranks and metrics of fixed vectors on both held-out parts."""
    ranks = {split: rank_targets(*vectors, data, split) for split in ("validation", "test")}
    return ranks, {split: ranking_metrics(values) for split, values in ranks.items()}


def reference_runs(protocol, data, features, output, contract, device):
    """Popularity and two content baselines; the text weight of each is chosen on validation, then test once.

    ``content_profile`` is tuned for NDCG@10 over all targets, ``content_profile_cold`` for HR@10 over cold targets
    (the stronger opponent of the cold-start proposal).
    """
    path = output / "reference" / "reference.json"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8"))["contract"] != contract or not path.with_name("ranks.npz").exists():
            raise ValueError("Existing reference results belong to another setup or are incomplete")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    _, cold = target_labels(data, "validation", {})
    by_weight = {}
    for weight in protocol["content_profile_text_weights"]:
        ranks = rank_targets(*content_vectors(data, features, weight, device), data, "validation")
        by_weight[weight] = {"all": ranking_metrics(ranks), "cold": ranking_metrics(ranks[cold])}
    chosen = {"content_profile": max(by_weight, key=lambda w: (by_weight[w]["all"]["ndcg@10"],
                                                               by_weight[w]["all"]["hr@10"])),
              "content_profile_cold": max(by_weight, key=lambda w: (by_weight[w]["cold"]["hr@10"] or 0,
                                                                    by_weight[w]["cold"]["ndcg@10"] or 0))}
    result = {"contract": contract, "text_weight": chosen, "content_validation_by_weight": by_weight, "metrics": {}}
    vectors_by_name = {"popularity": popularity_vectors(data, device),
                       **{name: content_vectors(data, features, weight, device) for name, weight in chosen.items()}}
    arrays = {}
    for name, vectors in vectors_by_name.items():
        ranks, result["metrics"][name] = evaluate_fixed(vectors, data)
        arrays.update({f"{name}_{split}": values for split, values in ranks.items()})
    np.savez_compressed(path.with_name("ranks.npz"), **arrays)
    write_json(path, result)


def selected_settings(protocol, output, contract):
    """Best validation setting per method; refuses to choose from an incomplete grid."""
    selection = {}
    for method in protocol["learned_methods"]:
        scores = []
        for setting_id, setting in grid_for(protocol, method):
            path = run_path(output, "tune", method, setting_id, protocol["tuning_seed"])
            if not path.exists():
                raise ValueError(f"Tuning is incomplete: {method} {setting_id}")
            run = json.loads(path.read_text(encoding="utf-8"))
            if run["contract"] != contract:
                raise ValueError(f"Tuning run belongs to another setup: {method} {setting_id}")
            scores.append((run["validation"]["ndcg@10"], run["validation"]["hr@10"], setting_id, setting))
        best = max(scores, key=lambda row: (row[0], row[1]))
        selection[method] = {"setting_id": best[2], "setting": best[3], "validation_ndcg@10": best[0]}
    return selection


def planned_runs(protocol, phase, selection=None, methods=None):
    ablations = protocol.get("ablation_methods", {})  # name -> method whose selected setting it reuses
    if phase == "final" and not methods:
        methods = [*protocol["learned_methods"], *ablations]
    methods = methods or protocol["learned_methods"]
    if phase == "tune":
        return [(method, setting_id, setting, protocol["tuning_seed"])
                for method in methods for setting_id, setting in grid_for(protocol, method)]
    if phase == "final":
        return [(method, selection[ablations.get(method, method)]["setting_id"],
                 selection[ablations.get(method, method)]["setting"], seed)
                for method in methods for seed in protocol["final_seeds"]]
    heavy = {**protocol["base"], "dim": max(s.get("dim", protocol["base"]["dim"]) for s in protocol["grid"]), "layers": 3}
    return [(method, "heavy", heavy, protocol["tuning_seed"]) for method in methods]


def execute(args, protocol, data, features, contract, item_groups=None):
    selection = None
    if args.phase == "final":
        selection = selected_settings(protocol, args.output, contract)
        path = args.output / "selection.json"
        if not path.exists():
            write_json(path, selection)
        elif json.loads(path.read_text(encoding="utf-8")) != selection:
            raise ValueError("The frozen selection differs from the tuning results")
    training = dict(protocol["training"])
    if args.phase == "smoke":
        training = {"max_epochs": 2, "eval_every": 2, "patience": 1}
    index, count = (int(part) for part in args.shard.split("/"))
    runs = planned_runs(protocol, args.phase, selection, args.methods)[index::count]
    started = time.perf_counter()
    for number, (method, setting_id, setting, seed) in enumerate(runs, 1):
        path = run_path(args.output, args.phase, method, setting_id, seed)
        if path.exists():
            if json.loads(path.read_text(encoding="utf-8"))["contract"] != contract:
                raise ValueError(f"Existing run belongs to another setup: {path}")
            continue
        if args.max_hours and time.perf_counter() - started > args.max_hours * 3600:
            print("Time budget reached; repeat the command to continue.", flush=True)
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        if args.device.startswith("cuda"):
            torch.cuda.reset_peak_memory_stats()
        result, vectors = train(method, setting, seed, data, features, training, args.device, item_groups)
        result["contract"] = contract
        if args.device.startswith("cuda"):
            result["peak_gpu_mib"] = torch.cuda.max_memory_allocated() / 2 ** 20
        if args.phase == "smoke":
            timing = {key: result.get(key) for key in
                      ("method", "setting", "train_seconds", "build_seconds", "peak_gpu_mib", "contract")}
            timing["seconds_per_epoch"] = result["train_seconds"] / result["epochs_run"]
            write_json(path, timing)
            print(f"[{number}/{len(runs)}] {method}: {timing['seconds_per_epoch']:.1f} s/epoch (includes one validation "
                  f"every 2), build {timing['build_seconds']:.0f} s, peak GPU {timing['peak_gpu_mib'] or 0:.0f} MiB",
                  flush=True)
            continue
        if args.phase == "final":
            device_vectors = [value.to(args.device) for value in vectors]
            ranks = rank_targets(*device_vectors, data, "test")
            result["test"] = ranking_metrics(ranks)
            np.savez_compressed(path.with_suffix(".ranks.npz"), test=ranks,
                                validation=rank_targets(*device_vectors, data, "validation"))
            np.savez(path.with_suffix(".vectors.npz"), users=vectors[0].numpy(), items=vectors[1].numpy(),
                     bias=vectors[2].numpy())
        write_json(path, result)
        print(f"[{number}/{len(runs)}] {method} {setting_id} seed={seed}: validation NDCG@10 "
              f"{result['validation']['ndcg@10']:.5f}, best epoch {result['best_epoch']}/{result['epochs_run']}, "
              f"{result['train_seconds'] / 60:.1f} min", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("smoke", "tune", "reference", "final"), required=True)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--split", type=Path, default=ROOT / "data/external/benchmarks/product_groups_v1")
    parser.add_argument("--features", type=Path, default=ROOT / "artifacts/cache/group_features_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/evaluation/group_study_v1")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--methods", nargs="+", help="subset of the protocol's learned methods")
    parser.add_argument("--shard", default="0/1", help="i/n: run every n-th planned run, starting at i")
    parser.add_argument("--max-hours", type=float, default=0, help="do not start new runs after this many hours")
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    index, count = (int(part) for part in args.shard.split("/"))
    if not 0 <= index < count:
        parser.error("--shard must be i/n with 0 <= i < n")
    if args.methods and not set(args.methods) <= {*protocol["learned_methods"], *protocol.get("ablation_methods", {})}:
        parser.error("Unknown method in --methods")
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA is unavailable")
    data = InteractionData(args.split)
    features, _ = load_features(args.features, data)
    features = shared_specs(features, protocol["min_items_per_spec_value"])
    contract ={"protocol_sha256": sha256(args.protocol), "split_manifest_sha256": sha256(args.split / "manifest.json"),
                "feature_manifest_sha256": sha256(args.features / "manifest.json"),
                "source_sha256": {name: sha256(source_path(name)) for name in SOURCES},
                "packages": {name: importlib.metadata.version(name) for name in ("numpy", "torch")}}
    args.output.mkdir(parents=True, exist_ok=True)
    if args.phase == "reference":
        reference_runs(protocol, data, features, args.output, contract, args.device)
        print("reference done", flush=True)
        return
    item_groups = json.loads((args.split / "item_groups.json").read_text(encoding="utf-8"))["groups"]
    if execute(args, protocol, data, features, contract, item_groups):
        print(f"{args.phase} done", flush=True)


if __name__ == "__main__":
    main()

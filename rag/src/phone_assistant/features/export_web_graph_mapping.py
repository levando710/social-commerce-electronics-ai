"""Export the part of the trained graph model that can run on listings it has never seen.

The C3 ridge mapping turns a listing's text and image vectors into the item space the graph model learned.  Only the
vector part is exported: the base model's item bias is zero and a common rescaling does not change a dot-product
ranking.  One training seed is used because every seed has its own space.  This is for the web's experimental mode;
that construction was not part of the registered study.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from phone_assistant.recommendation.recsys_data import InteractionData, ROOT, load_features, sha256
from phone_assistant.training.fit_cold_mapping import content_matrix, ridge


def mapping_weights(content, items, warm, strength):
    """(content columns, vector size) fitted on the items that have a training interaction."""
    return ridge(content[warm], items[warm], strength)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=ROOT / "data/external/benchmarks/product_groups_v1")
    parser.add_argument("--features", type=Path, default=ROOT / "artifacts/cache/group_features_v1")
    parser.add_argument("--experiment", type=Path,
                        default=ROOT / "artifacts/evaluation/group_study_cold_mapping_v1/experiment.json")
    parser.add_argument("--vectors", type=Path, required=True, help="vectors.npz of one seed of the base model")
    parser.add_argument("--output", type=Path, required=True, help="npz file to write; must not exist")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new output file")
    chosen = json.loads(args.experiment.read_text(encoding="utf-8"))["variants"]["text and image"]["chosen"]
    data = InteractionData(args.split)
    features, manifest = load_features(args.features, data)
    with np.load(args.vectors, allow_pickle=False) as stored:
        items = torch.as_tensor(stored["items"])
    weights = mapping_weights(content_matrix(features, True, True, "cpu"), items,
                              torch.as_tensor(data.item_degree > 0), chosen["lambda"])
    record = {"source_vectors": args.vectors.name, "vectors_sha256": sha256(args.vectors),
              "ridge_lambda": chosen["lambda"], "encoders": manifest["encoders"],
              "input": ["unit text vector", "unit image vector", "has image", "1"]}
    np.savez_compressed(args.output, weights=weights.numpy().astype(np.float32),
                        record=np.asarray(json.dumps(record)))
    print(f"Wrote {args.output}: {tuple(weights.shape)}")


if __name__ == "__main__":
    main()

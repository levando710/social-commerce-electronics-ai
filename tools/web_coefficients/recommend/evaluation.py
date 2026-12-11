from math import fsum

import numpy as np

from fast import TOP_K

SEED = 20261211
BOOTSTRAPS = 10_000
SIGN_FLIPS = 100_000
RESAMPLE_BATCH = 256
CI_PERCENTILES = (2.5, 97.5)
ALPHA = 0.05
METRICS = ("ndcg_at_10", "hr_at_10", "diversity_at_10")
DISCOUNT = tuple(0.0 if rank == 0 else 1 / np.log2(rank + 1) for rank in range(TOP_K + 1))


def measure(engine, cfg, indices):
    records = []
    for index, ranked in zip(indices, engine.rank(cfg, indices)):
        user = engine.dataset.users[index]
        rank = ranked.index(user.target) + 1 if user.target in ranked else 0
        records.append({
            "target_rank": rank or None,
            "ndcg_at_10": DISCOUNT[rank],
            "hr_at_10": int(bool(rank)),
            "diversity_at_10": engine.diversity(cfg, ranked),
        })
    return records


def aggregate(records):
    histogram = np.bincount([row["target_rank"] or 0 for row in records], minlength=TOP_K + 1)
    diversity = [row["diversity_at_10"] for row in records if row["diversity_at_10"] is not None]
    return {
        "users": len(records),
        "ndcg_at_10": fsum(count * score for count, score in zip(histogram, DISCOUNT)) / len(records),
        "hr_at_10": int(histogram[1:].sum()) / len(records),
        "diversity_at_10": fsum(diversity) / len(diversity) if diversity else None,
        "defined_diversity_users": len(diversity),
    }


def paired(current, chosen, metric):
    diff = np.array([
        new[metric] - old[metric]
        for old, new in zip(current, chosen)
        if old[metric] is not None and new[metric] is not None
    ])
    if not len(diff):
        return {"paired_users": 0, "difference": None, "ci95": None, "p_raw": None}
    observed = fsum(diff)
    active = diff[diff != 0]
    if not len(active):
        return {"paired_users": len(diff), "difference": 0.0, "ci95": [0.0, 0.0], "p_raw": 1.0}

    rng = np.random.default_rng(SEED)
    boot = np.empty(BOOTSTRAPS)
    for start in range(0, BOOTSTRAPS, RESAMPLE_BATCH):
        size = min(RESAMPLE_BATCH, BOOTSTRAPS - start)
        indices = rng.integers(len(diff), size=(size, len(diff)), dtype=np.int32)
        boot[start:start + size] = diff[indices].mean(axis=1)

    rng = np.random.default_rng(SEED)
    tolerance = np.finfo(float).eps * fsum(abs(active)) * len(active)
    lower_bound = abs(observed) - tolerance
    extreme = 0
    for start in range(0, SIGN_FLIPS, RESAMPLE_BATCH):
        size = min(RESAMPLE_BATCH, SIGN_FLIPS - start)
        signs = rng.integers(0, 2, size=(size, len(active)), dtype=np.int8)
        flipped = 2 * (signs @ active) - observed
        extreme += np.count_nonzero(np.abs(flipped) >= lower_bound)
    return {
        "paired_users": len(diff),
        "difference": observed / len(diff),
        "ci95": np.percentile(boot, CI_PERCENTILES).tolist(),
        "p_raw": (int(extreme) + 1) / (SIGN_FLIPS + 1),
    }


def holm(pvalues):
    running = 0.0
    adjusted = {}
    for index, (name, pvalue) in enumerate(sorted(pvalues.items(), key=lambda entry: entry[1])):
        running = max(running, min(1.0, (len(pvalues) - index) * pvalue))
        adjusted[name] = running
    return adjusted

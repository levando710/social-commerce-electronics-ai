"""Full-catalog ranking, negative sampling and non-learned baselines for the product-group study.

Ranking follows ``train_recsys.evaluate_vectors`` (seen items removed, ties broken by item index) but runs in batches
on the GPU.  Negatives are drawn only from items that have a training interaction, so the items that exist solely as
validation or test targets never shape training.
"""
from __future__ import annotations

import numpy as np
import torch


class NegativeSampler:
    def __init__(self, data):
        train = data.pairs["train"]
        self.n_items = data.n_items
        self.warm = np.flatnonzero(data.item_degree)
        self.keys = np.unique(train[:, 0] * data.n_items + train[:, 1])
        seen = np.bincount(self.keys // data.n_items, minlength=data.n_users)
        if seen.max() >= len(self.warm):
            raise ValueError("A user has interacted with every trainable item; no negative exists")

    def _positive(self, keys):
        position = np.minimum(np.searchsorted(self.keys, keys), len(self.keys) - 1)
        return self.keys[position] == keys

    def __call__(self, users, rng):
        users = np.asarray(users, dtype=np.int64)
        result = self.warm[rng.integers(len(self.warm), size=len(users))]
        pending = np.flatnonzero(self._positive(users * self.n_items + result))
        while len(pending):
            result[pending] = self.warm[rng.integers(len(self.warm), size=len(pending))]
            pending = pending[self._positive(users[pending] * self.n_items + result[pending])]
        return result


def blocked_items(data, split):
    """(offsets, items) of what each user has already seen when ``split`` is predicted."""
    parts = [data.pairs["train"]] + ([data.pairs["validation"]] if split == "test" else [])
    pairs = np.concatenate(parts)
    order = np.argsort(pairs[:, 0], kind="stable")
    offsets = np.zeros(data.n_users + 1, dtype=np.int64)
    np.add.at(offsets, pairs[:, 0] + 1, 1)
    return np.cumsum(offsets), pairs[order, 1]


@torch.no_grad()
def rank_targets(user_vectors, item_vectors, bias, data, split, batch_size=512):
    """1-based rank of each held-out target, in the order of ``data.pairs[split]``."""
    device = item_vectors.device
    pairs = data.pairs[split]
    offsets, seen = blocked_items(data, split)
    positions = torch.arange(data.n_items, device=device)
    ranks = np.empty(len(pairs), dtype=np.int64)
    for start in range(0, len(pairs), batch_size):
        batch = pairs[start:start + batch_size]
        users = torch.as_tensor(batch[:, 0].copy(), device=device)
        targets = torch.as_tensor(batch[:, 1].copy(), device=device)
        scores = user_vectors[users] @ item_vectors.T + bias
        if not torch.isfinite(scores).all():
            raise ValueError("Model produced nonfinite recommendation scores")
        rows = np.concatenate([np.full(offsets[u + 1] - offsets[u], i) for i, u in enumerate(batch[:, 0])])
        columns = np.concatenate([seen[offsets[u]:offsets[u + 1]] for u in batch[:, 0]])
        scores[torch.as_tensor(rows, device=device), torch.as_tensor(columns, device=device)] = -torch.inf
        target_scores = scores.gather(1, targets[:, None])
        if torch.isinf(target_scores).any():
            raise ValueError("Held-out target is already present in context")
        higher = (scores > target_scores).sum(1)
        tied_before = ((scores == target_scores) & (positions < targets[:, None])).sum(1)
        ranks[start:start + len(batch)] = (1 + higher + tied_before).cpu().numpy()
    return ranks


def ranking_metrics(ranks, k_values=(5, 10, 20)):
    ranks = np.asarray(ranks)
    result = {"users": int(len(ranks))}
    for k in k_values:
        hit = ranks <= k
        result[f"hr@{k}"] = float(hit.mean()) if len(ranks) else None
        result[f"ndcg@{k}"] = float(np.where(hit, 1 / np.log2(ranks + 1), 0).mean()) if len(ranks) else None
    return result


def target_labels(data, split, item_groups):
    """(group of each target, whether it has no training interaction)."""
    targets = data.pairs[split][:, 1]
    groups = np.asarray([item_groups.get(data.item_ids[i], "other") for i in targets])
    return groups, data.item_degree[targets] == 0


def popularity_vectors(data, device="cpu"):
    return (torch.zeros((data.n_users, 1), device=device), torch.zeros((data.n_items, 1), device=device),
            torch.as_tensor(data.item_degree, dtype=torch.float32, device=device))


def content_vectors(data, features, text_weight, device="cpu"):
    """Untrained content baseline: a user is the mean content of their training items.  It can score cold items."""
    if not 0 <= text_weight <= 1:
        raise ValueError("text_weight must lie in [0, 1]")
    normalize = torch.nn.functional.normalize
    text = normalize(torch.as_tensor(features["text"], dtype=torch.float32, device=device))
    image = normalize(torch.as_tensor(features["image"], dtype=torch.float32, device=device))
    items = torch.cat((text * text_weight ** 0.5, image * (1 - text_weight) ** 0.5), dim=1)
    train = torch.as_tensor(data.pairs["train"].copy(), device=device)
    users = torch.zeros((data.n_users, items.shape[1]), device=device)
    users.index_add_(0, train[:, 0], items[train[:, 1]])
    return normalize(users), items, torch.zeros(data.n_items, device=device)

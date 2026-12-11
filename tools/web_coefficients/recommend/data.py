import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "webapp" / "ai-service"
sys.path.insert(0, str(WEB))

EXTERNAL = ROOT / "rag" / "data" / "external"
AMAZON = EXTERNAL / "benchmarks" / "product_groups_v1"
SEARCH = EXTERNAL / "web_coefficients_v1"
RETAIL = EXTERNAL / "retailrocket" / "prepared"
AMAZON_VECTORS = SEARCH / "english_vectors.npz"
AMAZON_POSTS = SEARCH / "english_posts.jsonl"
RETAIL_SUMMARY = RETAIL / "summary.json"
AMAZON_SIZE = 8_856
MIN_RETAIL_EVENTS = 3
MAX_RETAIL_USERS = 3_000
EVENT_KINDS = ("VIEW", "LIKE", "SAVE", "MESSAGE")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def jsonl(path):
    with path.open(encoding="utf-8-sig") as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


@dataclass
class User:
    id: str | int
    history: list[tuple[int, str]]
    target: int


@dataclass
class Dataset:
    name: str
    split: str
    posts: dict[int, dict]
    item_ids: dict[int, str | int]
    candidate_ids: list[int]
    users: list[User]
    vectors: dict[str, list[tuple[int, str, bytes]]]
    sources: list[Path]
    counts: dict

    def effective(self, settings):
        if self.name == "retailrocket":
            return {**settings, "text_weight": 1.0}
        return settings.copy()


class DatasetStore:
    """Expose the benchmark's chronological events and candidate universe as web Store data."""

    def __init__(self, dataset):
        self.dataset = dataset
        self.candidates = {pid: dataset.posts[pid] for pid in dataset.candidate_ids}
        self.has_history_only_posts = len(self.candidates) != len(dataset.posts)

    def recommendation_data(self, user_id, models):
        user = self.dataset.users[user_id]
        posts = self.candidates
        vectors = self.dataset.vectors
        if self.has_history_only_posts:
            posts = posts | {pid: self.dataset.posts[pid] for pid, _ in user.history}
            vectors = {
                channel: [row for row in rows if row[0] in posts]
                for channel, rows in vectors.items()
            }
        return posts, user.history, vectors

    def recent_searches(self, user_id, limit):
        return []


def _channel_rows(ids, matrix, present):
    if matrix.ndim != 2 or len(ids) != len(matrix):
        raise ValueError(f"Vector row count or shape does not match IDs: {matrix.shape}")
    present = np.asarray(present, dtype=bool)
    if present.shape != (len(ids),) or not np.all(np.isfinite(matrix[present])):
        raise ValueError("Invalid vector mask or non-finite available vector")
    return [
        (pid, "benchmark", np.asarray(vector, dtype="<f4").tobytes())
        for pid, vector, available in zip(ids, matrix, present)
        if available
    ]


def load_amazon(split):
    rows = list(jsonl(AMAZON_POSTS))
    post_ids = {row["item_id"]: row["postId"] for row in rows}
    posts = {row["postId"]: row for row in rows}
    if len(rows) != AMAZON_SIZE or len(post_ids) != AMAZON_SIZE or len(posts) != AMAZON_SIZE:
        raise ValueError(f"Expected {AMAZON_SIZE} unique Amazon item and web post IDs")

    with np.load(AMAZON_VECTORS, allow_pickle=False) as archive:
        file_ids = archive["ids"].tolist()
        if len(file_ids) != AMAZON_SIZE or set(file_ids) != post_ids.keys():
            raise ValueError("Amazon vector IDs do not match the English web post IDs")
        ids = [post_ids[item] for item in file_ids]
        if ids != archive["post_ids"].tolist():
            raise ValueError("Amazon vector and catalog post IDs are inconsistent")
        vectors = {
            "text": _channel_rows(ids, archive["text"], np.ones(len(ids), dtype=bool)),
            "image": _channel_rows(ids, archive["image"], archive["image_valid"]),
        }

    train = AMAZON / "train.jsonl"
    validation = AMAZON / "validation.jsonl"
    target_path = AMAZON / f"{split}.jsonl"
    history_paths = [train] if split == "validation" else [train, validation]
    targets = {
        row["user_id"]: post_ids[row["item_id"]]
        for row in jsonl(target_path)
        if row["item_id"] in post_ids
    }
    histories = defaultdict(list)
    for path in history_paths:
        for row in jsonl(path):
            if row["user_id"] in targets and row["item_id"] in post_ids:
                histories[row["user_id"]].append((row["timestamp"], post_ids[row["item_id"]]))
    users = [
        User(user_id, [(pid, "VIEW") for _, pid in sorted(history, key=lambda event: event[0])],
             targets[user_id])
        for user_id, history in sorted(histories.items())
    ]
    return Dataset(
        "amazon", split, posts, {pid: item for item, pid in post_ids.items()}, list(posts),
        users, vectors, [AMAZON_POSTS, AMAZON_VECTORS, *history_paths, target_path],
        {
            "targets_in_catalog": len(targets),
            "without_catalog_history": len(targets) - len(users),
            "targets_already_seen": sum(any(pid == u.target for pid, _ in u.history) for u in users),
        },
    )


def load_retailrocket(split):
    summary = read_json(RETAIL_SUMMARY)[split]
    users_path = RETAIL / f"{split}.jsonl"
    candidates_path = RETAIL / f"candidates_{split}.json"
    posts_path = RETAIL / "items.jsonl"
    matrix_path = RETAIL / "vectors.npy"
    ids_path = RETAIL / "vector_ids.json"
    candidate_ids = [int(item) for item in read_json(candidates_path)]
    candidates = set(candidate_ids)
    if len(candidates) != len(candidate_ids) or len(candidates) != summary["candidate_items"]:
        raise ValueError(f"Invalid RetailRocket candidates in {split}")
    users = []
    needed = candidates.copy()
    for row in jsonl(users_path):
        events = row["history"]
        history = [(int(item), kind) for item, kind, _ in events]
        times = [time for _, _, time in events]
        target = int(row["target"])
        seen = {item for item, _ in history}
        if (
            len(history) < MIN_RETAIL_EVENTS or times != sorted(times)
            or times[-1] >= summary["start_ms"] or row["window"] != split
            or target not in candidates or target in seen
            or any(kind not in EVENT_KINDS for _, kind in history)
        ):
            raise ValueError(f"Invalid RetailRocket {split} data for user {row['user_id']}")
        needed.update(seen)
        users.append(User(row["user_id"], history, target))
    if len(users) != summary["users"] or len(users) > MAX_RETAIL_USERS or (
        len({user.id for user in users}) != len(users)
    ):
        raise ValueError(f"Invalid RetailRocket user count in {split}")
    posts = {}
    for row in jsonl(posts_path):
        pid = int(row["item_id"])
        if pid in needed:
            post = row.get("post", row)
            if post.get("categorySlug") is not None:
                post = {**post, "categorySlug": str(post["categorySlug"])}
            posts[pid] = post
    if not candidates.issubset(posts):
        raise ValueError(f"RetailRocket {split} candidates lacking item properties")
    missing_history_posts = needed - posts.keys()
    for pid in missing_history_posts:
        posts[pid] = {}

    ids = [int(item) for item in read_json(ids_path)]
    matrix = np.load(matrix_path, mmap_mode="r", allow_pickle=False)
    if len(matrix) != len(ids) or len(ids) != len(set(ids)):
        raise ValueError("RetailRocket vector IDs must match the vector rows one-to-one")
    indices = [index for index, pid in enumerate(ids) if pid in needed]
    vectors = {"text": _channel_rows([ids[index] for index in indices], matrix[indices],
                                    np.ones(len(indices), dtype=bool))}
    return Dataset(
        "retailrocket", split, posts, {pid: pid for pid in posts}, candidate_ids, users, vectors,
        [RETAIL_SUMMARY, users_path, candidates_path, posts_path, matrix_path, ids_path],
        {
            "history_items_without_properties": len(missing_history_posts),
            "eligible_users_before_candidate_check": summary["eligible_users_before_candidate_check"],
            "dropped_target_not_in_candidates": summary["dropped_target_not_in_candidates"],
        },
    )

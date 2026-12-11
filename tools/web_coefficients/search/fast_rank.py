from contextlib import contextmanager
from functools import lru_cache
from math import log1p

import numpy as np

from common import TOP_K
import search.retrieval as web_retrieval
from search.constraints import SATISFIED, STATE_ORDER, check_constraint
from search.ranking import rank_posts
from search.retrieval import BM25Retriever, VectorRetriever, _terms
from store import newest_first


TEXT_CHANNELS = ("bm25", "text", "image")
PHOTO = "photo"
NO_MATCH = -1
STATE_INDEX = {state: index for index, state in enumerate(STATE_ORDER)}


class FastBM25:
    def __init__(self, web_index):
        self.index = web_index
        self.lengths = np.asarray([length for _, length in web_index.documents.values()], dtype=np.float64)

    @lru_cache(maxsize=4096)
    def term_counts(self, term):
        return np.asarray([frequencies[term] for frequencies, _ in self.index.documents.values()], dtype=np.float64)

    def search(self, query, depth, k1, b):
        count = len(self.lengths)
        if not count or not self.index.total_length:
            return np.empty(0, dtype=np.intp)
        average = self.index.total_length / count
        length_factor = k1 * (1 - b + b * self.lengths / average)
        scores = np.zeros(count, dtype=np.float64)
        for term in dict.fromkeys(_terms(query)):
            frequency = self.index.document_frequencies[term]
            if frequency:
                inverse_frequency = log1p((count - frequency + 0.5) / (frequency + 0.5))
                counts = self.term_counts(term)
                scores += inverse_frequency * counts * (k1 + 1) / (counts + length_factor)
        order = top_indices(scores, depth)
        return order[scores[order] > 0]


def top_indices(scores, limit):
    size = len(scores)
    if size <= limit:
        return np.argsort(-scores, kind="stable")
    cutoff = np.partition(scores, size - limit)[size - limit]
    above = np.flatnonzero(scores > cutoff)
    tied = np.flatnonzero(scores == cutoff)[:limit - len(above)]
    selected = np.concatenate((above, tied))
    return selected[np.argsort(-scores[selected], kind="stable")]


class Catalog:
    def __init__(self, posts, vectors):
        self.posts = {row["postId"]: row for row in posts}
        self.order = newest_first(self.posts)
        self.id_for_item = {row["item_id"]: row["postId"] for row in posts}
        if vectors["post_ids"].tolist() != list(self.posts) or vectors["ids"].tolist() != list(self.id_for_item):
            raise ValueError("Post and vector row IDs differ")
        self.rows = {
            "text": {post_id: (post_id, "", self._bytes(vector))
                     for post_id, vector in zip(vectors["post_ids"].tolist(), vectors["text"])},
            "image": {post_id: (post_id, self.posts[post_id]["imageUrls"][0], self._bytes(vector))
                      for post_id, vector, valid in zip(vectors["post_ids"].tolist(), vectors["image"],
                                                        vectors["image_valid"]) if valid},
        }

    @staticmethod
    def _bytes(vector):
        return vector.astype("<f4", copy=False).tobytes()

    @lru_cache(maxsize=8192)
    def checks(self, name, operator, value):
        constraint = {"name": name, "operator": operator, "value": value}
        return np.fromiter((STATE_INDEX[check_constraint(self.posts[post_id], constraint)["state"]]
                            for post_id in self.order), dtype=np.uint8, count=len(self.order))

    @lru_cache(maxsize=16)
    def eligible(self, categories):
        mask = np.ones(len(self.order), dtype=bool)
        for category in categories:
            mask &= self.checks(*category) == STATE_INDEX[SATISFIED]
        posts = {post_id: self.posts[post_id] for post_id, accepted in zip(self.order, mask) if accepted}
        ids = np.asarray(list(posts), dtype=np.int64)
        index = BM25Retriever(posts)
        return posts, mask, ids, {post_id: position for position, post_id in enumerate(posts)}, index, FastBM25(index)

    def query(self, row, vectors, max_depth):
        return PreparedQuery(self, row, vectors, max_depth)


class PreparedQuery:
    def __init__(self, catalog, row, vectors, max_depth):
        self.catalog = catalog
        self.row = row
        self.vectors = vectors
        self.max_depth = max_depth
        constraints = tuple((item["name"], item["operator"], item["value"]) for item in row["constraints"])
        categories = tuple(item for item in constraints if item[0] == "category")
        self.posts, mask, self.ids, self.positions, self.bm25, self.fast_bm25 = catalog.eligible(categories)
        self.counts = np.zeros((len(STATE_ORDER), len(self.ids)), dtype=np.float64)
        for constraint in constraints:
            states = catalog.checks(*constraint)[mask]
            for state_index in STATE_INDEX.values():
                self.counts[state_index] += states == state_index
        self.requirements = len(constraints)
        self.target = self.positions.get(catalog.id_for_item[row["item_id"]], NO_MATCH)
        self.channel_positions = {
            name: np.asarray([self.positions[post_id] for post_id, _ in retriever.search(row["query"], max_depth)],
                             dtype=np.intp)
            for name, retriever in self.vector_channels(include_photo=True).items()
        }
        self._bm25_positions = {}

    def vector_channels(self, include_photo):
        channels = {}
        for name in ("text", "image", PHOTO):
            if name == PHOTO and (not include_photo or self.vectors.get(PHOTO) is None):
                continue
            candidates = self.catalog.rows["image" if name == PHOTO else name]
            rows = [candidates[post_id] for post_id in self.posts if post_id in candidates]
            channels[name] = VectorRetriever(rows, lambda _, name=name: self.vectors.get(name))
        return channels

    def bm25_positions(self, k1, b):
        key = (k1, b)
        if key not in self._bm25_positions:
            self._bm25_positions[key] = self.fast_bm25.search(self.row["query"], self.max_depth, k1, b)
        return self._bm25_positions[key]

    def fused(self, k1, b, config, channels):
        scores = np.zeros(len(self.ids), dtype=np.float64)
        for name in channels:
            if name == "bm25":
                indices = self.bm25_positions(k1, b)[:config.channel_depth]
            else:
                indices = self.channel_positions[name][:config.channel_depth]
            ranks = np.arange(1, len(indices) + 1, dtype=np.float64)
            scores[indices] += config.weights[name] / (config.k0 + ranks)
        top = sum(config.weights[name] for name in channels) / (config.k0 + 1)
        return scores / top

    def rescore(self, fused, config):
        satisfied, unknown, violated = self.counts
        return fused + config.a * satisfied - config.b * unknown - config.c * violated

    def reference(self, k1, b, config, channels):
        retrievers = self.vector_channels(include_photo=PHOTO in channels)
        with bm25_constants(k1, b):
            bm25 = self.bm25.search(self.row["query"], self.max_depth)
            ranking = rank_posts(self.posts, self.bm25, self.row["query"], self.row["constraints"], TOP_K,
                                 config, {name: retrievers[name] for name in channels if name != "bm25"})
        return [hit["postId"] for hit in ranking], [post_id for post_id, _ in bm25]


@contextmanager
def bm25_constants(k1, b):
    old = web_retrieval.BM25_SATURATION, web_retrieval.BM25_LENGTH_NORMALIZATION
    web_retrieval.BM25_SATURATION, web_retrieval.BM25_LENGTH_NORMALIZATION = k1, b
    try:
        yield
    finally:
        web_retrieval.BM25_SATURATION, web_retrieval.BM25_LENGTH_NORMALIZATION = old

"""Channels, weighted RRF and soft constraint scoring of retrieval_study_v1.

Items are handled by their row number in the catalog (sorted by item identifier), so the last tie-break is the
identifier.  Every ranking is a list of rows, best first, cut at the fusion depth.
"""
from __future__ import annotations

from collections import Counter
import itertools
import re

import numpy as np
from scipy import sparse

RRF_K0 = 60
DEPTH = 100
FIELDS = ("title", "brand", "attributes", "body")
CHANNELS = ("lexical", "text", "image")
WEIGHT_VALUES = (0, 0.25, 0.5, 1, 2)


def tokenize(text):
    """Lower-case words and numbers; "16GB" and "16 GB" give the same tokens."""
    return re.findall(r"[a-z]+|\d+(?:\.\d+)?", text.casefold())


def fields_of(record):
    values = " ".join(f"{key} {value}" for key, value in record["details"].items())
    return {"title": record["title"], "brand": record["brand"], "attributes": values,
            "body": f"{record['features']} {record['description']}"}


def document_text(record):
    """The one text every dense encoder sees."""
    parts = fields_of(record)
    return "\n".join(part for part in (parts["title"], parts["brand"], parts["body"], parts["attributes"]) if part.strip())


def top_rows(scores, depth=DEPTH, positive_only=False, allowed=None):
    rows = np.arange(len(scores))
    if allowed is not None:
        rows = rows[allowed]
    if positive_only:
        rows = rows[scores[rows] > 0]
    return rows[np.lexsort((rows, -scores[rows]))][:depth].tolist()


class Lexical:
    """BM25 over one concatenated field and BM25F over the four fields, from the same term counts."""

    def __init__(self, records):
        self.vocabulary = {}
        columns = {name: ([], [], []) for name in FIELDS}
        for row, record in enumerate(records):
            for name, text in fields_of(record).items():
                for term, count in Counter(tokenize(text)).items():
                    data, rows, terms = columns[name]
                    data.append(count)
                    rows.append(row)
                    terms.append(self.vocabulary.setdefault(term, len(self.vocabulary)))
        shape = (len(records), len(self.vocabulary))
        self.counts = {name: sparse.csc_matrix((data, (rows, terms)), shape=shape, dtype=np.float64)
                       for name, (data, rows, terms) in columns.items()}
        self.lengths = {name: np.asarray(matrix.sum(axis=1)).ravel() for name, matrix in self.counts.items()}
        self.total = sum(self.counts.values()).tocsc()
        self.total_lengths = sum(self.lengths.values())
        present = np.diff(self.total.indptr)
        self.idf = np.log1p((len(records) - present + 0.5) / (present + 0.5))

    def _terms(self, query):
        return [self.vocabulary[term] for term in dict.fromkeys(tokenize(query)) if term in self.vocabulary]

    def bm25(self, query, k1, b):
        norm = k1 * (1 - b + b * self.total_lengths / self.total_lengths.mean())
        scores = np.zeros(len(norm))
        for term in self._terms(query):
            column = self.total[:, [term]]
            rows, counts = column.indices, column.data
            scores[rows] += self.idf[term] * counts * (k1 + 1) / (counts + norm[rows])
        return scores

    def bm25f(self, query, weights, k1, b):
        norms = {name: 1 - b + b * length / max(length.mean(), 1e-12) for name, length in self.lengths.items()}
        scores = np.zeros(len(self.total_lengths))
        for term in self._terms(query):
            weighted = np.zeros_like(scores)
            for name, weight in zip(FIELDS, weights):
                column = self.counts[name][:, [term]]
                weighted[column.indices] += weight * column.data / norms[name][column.indices]
            scores += self.idf[term] * weighted * (k1 + 1) / (weighted + k1)
        return scores


def bm25_settings():
    return [{"kind": "bm25", "k1": k1, "b": b} for k1 in (0.6, 0.9, 1.2, 1.5, 2.0) for b in (0.3, 0.5, 0.75, 0.9)]


def bm25f_settings():
    fields = ((1, 1, 1), (2, 1, 1), (4, 1, 1), (2, 2, 2), (4, 2, 2))
    pairs = ((0.9, 0.5), (1.2, 0.75), (1.5, 0.75), (2.0, 0.9))
    return [{"kind": "bm25f", "weights": (*weights, 1), "k1": k1, "b": b} for weights in fields for k1, b in pairs]


def lexical_ranking(lexical, query, setting):
    if setting["kind"] == "bm25":
        scores = lexical.bm25(query, setting["k1"], setting["b"])
    else:
        scores = lexical.bm25f(query, setting["weights"], setting["k1"], setting["b"])
    return top_rows(scores, positive_only=True)


def weight_grid():
    """Every distinct direction of the three channel weights; all-zero and proportional copies are left out."""
    seen, grid = set(), []
    for weights in itertools.product(WEIGHT_VALUES, repeat=len(CHANNELS)):
        largest = max(weights)
        if largest:
            direction = tuple(round(weight / largest, 6) for weight in weights)
            if direction not in seen:
                seen.add(direction)
                grid.append(weights)
    return grid


def fuse(rankings, weights, k0=RRF_K0):
    """Weighted RRF of {channel: ranking}; returns (rows best first, their scores)."""
    scores, found = Counter(), Counter()
    for channel, weight in zip(CHANNELS, weights):
        if weight > 0:
            for rank, row in enumerate(rankings[channel], start=1):
                scores[row] += weight / (k0 + rank)
                found[row] += 1
    order = sorted(scores, key=lambda row: (-scores[row], -found[row], row))
    return order, [scores[row] for row in order]


def max_rrf(weights, k0=RRF_K0):
    return sum(weight for weight in weights if weight > 0) / (k0 + 1)


def soft_rank(rows, scores, states, weights, a, b, c):
    """C1: rrf / max_rrf + a * satisfied - b * unknown - c * violated.

    ``states`` maps a row to the (satisfied, unknown, violated) counts of the parsed requirements.
    """
    top = max_rrf(weights)
    adjusted = {}
    for row, score in zip(rows, scores):
        satisfied, unknown, violated = states[row]
        adjusted[row] = score / top + a * satisfied - b * unknown - c * violated
    return sorted(rows, key=lambda row: (-adjusted[row], row))


def hard_filter(rows, states, drop_unknown):
    return [row for row in rows if not states[row][2] and not (drop_unknown and states[row][1])]

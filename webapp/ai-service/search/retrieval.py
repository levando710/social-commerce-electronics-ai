import re
from collections import Counter
from math import log1p
from typing import Protocol

from search.constraints import SATISFIED, check_constraint, normalize
from search.spec_text import spec_line
from store import newest_first


# Selected on Vietnamese validation in web_coefficients_v1.
BM25_SATURATION = 1.2
BM25_LENGTH_NORMALIZATION = 0.9
SEARCH_FIELDS = ("title", "description", "categorySlug", "brand", "model", "condition", "location")


class Retriever(Protocol):
    def search(self, query: str, limit: int) -> list[tuple[int, float]]: ...


def _terms(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", normalize(text))


class BM25Retriever:
    def __init__(self, posts: dict[int, dict]):
        self.documents = {}
        self.document_frequencies = Counter()
        self.total_length = 0
        for post_id in newest_first(posts):
            post = posts[post_id]
            text = " ".join([post[field] for field in SEARCH_FIELDS if post.get(field)] + [spec_line(post)])
            terms = _terms(text)
            self.documents[post_id] = Counter(terms), len(terms)
            self.document_frequencies.update(set(terms))
            self.total_length += len(terms)

    def search(
        self, query: str, limit: int, *, length_normalization: float | None = None,
    ) -> list[tuple[int, float]]:
        document_count = len(self.documents)
        if not document_count or not self.total_length:
            return []
        if length_normalization is None:
            length_normalization = BM25_LENGTH_NORMALIZATION
        average_length = self.total_length / document_count
        inverse_frequencies = {}
        for term in dict.fromkeys(_terms(query)):
            frequency = self.document_frequencies[term]
            inverse_frequencies[term] = log1p((document_count - frequency + 0.5) / (frequency + 0.5))

        matches = []
        for post_id, (frequencies, length) in self.documents.items():
            length_factor = BM25_SATURATION * (
                1 - length_normalization + length_normalization * length / average_length
            )
            score = 0.0
            for term, inverse_frequency in inverse_frequencies.items():
                count = frequencies[term]
                score += inverse_frequency * count * (BM25_SATURATION + 1) / (count + length_factor)
            if score > 0:
                matches.append((post_id, score))
        matches.sort(key=lambda match: match[1], reverse=True)
        return matches[:limit]


class VectorRetriever:
    def __init__(self, rows, encode_query):
        self.rows = rows
        self.encode_query = encode_query
        self.best_sources: dict[int, str] = {}

    def search(self, query: str, limit: int) -> list[tuple[int, float]]:
        self.best_sources.clear()
        if not self.rows or (vector := self.encode_query(query)) is None:
            return []
        import numpy as np

        best = {}
        for post_id, source, data in self.rows:
            candidate = np.frombuffer(data, dtype="<f4")
            if candidate.shape != vector.shape:
                continue
            score = float(candidate @ vector)
            if post_id not in best or (-score, source) < (-best[post_id], self.best_sources[post_id]):
                best[post_id] = score
                self.best_sources[post_id] = source
        return sorted(best.items(), key=lambda match: (-match[1], match[0]))[:limit]


def category_matches(post: dict, constraints: list[dict]) -> bool:
    return all(check_constraint(post, constraint)["state"] == SATISFIED
               for constraint in constraints if constraint["name"] == "category")

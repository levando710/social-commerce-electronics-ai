from collections import Counter
from typing import Protocol

from recommend.graph_model import GraphMapping
from recommend.interest import Interest
from search.constraints import normalize
from settings import RecommendationConfig
from store import Store, newest_first


PROFILE_FIELDS = ("categorySlug", "brand")


COLD_START_REASON = "Bài mới nhất vì chưa có lịch sử xem, thả tim hoặc lưu dùng được."
SIMILAR_REASON = "Nội dung bài gần với bài bạn đã quan tâm."
CATEGORY_REASON = "Có danh mục hoặc thương hiệu trùng với bài bạn đã quan tâm."
NEWEST_REASON = "Bài mới theo thời gian cập nhật."
SEARCH_REASON = "Khớp với nội dung bạn vừa tìm."
SPECS_REASON = "Cấu hình và giá gần với món bạn đã quan tâm."
GRAPH_NO_DATA_REASON = "Mô hình đồ thị cần bài bạn đã xem, thả tim hoặc lưu có đủ dữ liệu."
GRAPH_REASON = "Theo mô hình đồ thị đã huấn luyện (thử nghiệm)."


# A stable code for each reason, so that callers need not compare the Vietnamese text.
REASON_BASIS = {
    COLD_START_REASON: "newest",
    SIMILAR_REASON: "similar",
    CATEGORY_REASON: "category",
    NEWEST_REASON: "newest",
    SEARCH_REASON: "search",
    SPECS_REASON: "specs",
    # the graph model had nothing to go on: these are only the newest listings
    GRAPH_NO_DATA_REASON: "newest",
    GRAPH_REASON: "graph",
}


class Recommender(Protocol):
    def recommend(self, userId: int, limit: int) -> list[tuple[int, float, str]]: ...


def _features(post: dict) -> list[tuple[str, str]]:
    return [(field, normalize(post[field])) for field in PROFILE_FIELDS if post.get(field)]


def _content_vectors(vectors: dict, text_weight: float) -> dict:
    """One unit vector per post from its text and image vectors, joined as in the study's content profile."""
    if not any(vectors.values()):
        return {}
    import numpy as np

    def unit(vector):
        length = np.linalg.norm(vector)
        return vector / length if length > 0 else vector

    parts = []
    for channel, weight in (("text", text_weight), ("image", 1 - text_weight)):
        found = {}
        for post_id, _, data in vectors.get(channel, ()):
            found.setdefault(post_id, []).append(unit(np.frombuffer(data, dtype="<f4")))
        if found and weight > 0:
            means = {post_id: unit(np.mean(rows, axis=0)) * weight ** 0.5 for post_id, rows in found.items()}
            parts.append((means, np.zeros_like(next(iter(means.values())))))
    return {
        post_id: unit(np.concatenate([means.get(post_id, empty) for means, empty in parts]))
        for post_id in {post_id for means, _ in parts for post_id in means}
    }


def _product_key(post_id: int, post: dict) -> tuple:
    """Listings of the same product: same category, brand and model, or the same title when no model is given."""
    if post.get("model"):
        return post.get("categorySlug"), normalize(post.get("brand") or ""), normalize(post["model"])
    return post.get("categorySlug"), normalize(post.get("title") or str(post_id))


class ContentRecommender:
    """Ranks unseen listings by closeness to what the user viewed, saved, asked a seller about or searched for.

    The score is the content similarity plus three hand-set terms from structured fields; new listings are scored the
    same way as old ones.
    """

    def __init__(self, store: Store, models: dict[str, str] | None = None,
                 config: RecommendationConfig | None = None):
        self.store = store
        self.models = models or {}
        self.config = config or RecommendationConfig()

    def recommend(self, userId: int, limit: int,
                  graph: GraphMapping | None = None) -> list[tuple[int, float, str]]:
        """With graph, the score is the trained model's alone (experimental); nothing hand-set is added to it."""
        posts, history, vectors = self.store.recommendation_data(userId, self.models)
        searches = self.store.recent_searches(userId, self.config.search_limit)
        seen = {post_id for post_id, _ in history}
        candidates = [post_id for post_id in newest_first(posts)
                      if post_id not in seen and posts[post_id].get("authorId") != userId]
        weights = {"VIEW": self.config.view_weight, "LIKE": self.config.like_weight,
                   "SAVE": self.config.save_weight, "MESSAGE": self.config.message_weight}
        recent = [(post_id, weights[kind]) for post_id, kind in history[-self.config.history_limit:]]
        if not recent and (graph is not None or not searches):
            return [(post_id, 0.0, COLD_START_REASON) for post_id in candidates[:limit]]

        if graph is not None:
            return self._by_graph(graph, posts, vectors, candidates, recent, limit)

        items = _content_vectors(vectors, self.config.text_weight)
        profile = None
        for post_id, weight in recent:
            if post_id in items:
                profile = items[post_id] * weight if profile is None else profile + items[post_id] * weight
        length = float((profile @ profile) ** 0.5) if profile is not None else 0.0
        fields = Counter()
        for post_id, weight in recent:
            for feature in _features(posts[post_id]):
                fields[feature] += weight
        total = sum(weight for _, weight in recent)
        interest = Interest([(posts[post_id], weight) for post_id, weight in recent], searches)

        # Listings with a vector come first; the others can only be compared by category and brand.
        ranked = []
        for post_id in candidates:
            post = posts[post_id]
            alike, searched = interest.alike(post), interest.searched(post)
            extra = (self.config.category_weight * interest.category(post) + self.config.spec_weight * alike
                     + self.config.search_weight * searched)
            if length > 0 and post_id in items:
                tier, score = 1, float(profile @ items[post_id]) / length + extra
                reason = SIMILAR_REASON
            else:
                matched = sum(fields[feature] for feature in _features(post)) / total if total else 0.0
                # without any history vector, every listing is compared the same way
                tier, score = 0, matched + extra
                reason = CATEGORY_REASON if matched else NEWEST_REASON
            if searched >= 0.5:
                reason = SEARCH_REASON
            elif alike >= 0.7:
                reason = SPECS_REASON
            ranked.append((tier, score, post_id, reason))
        ranked.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)
        return self._one_per_product(posts, [(post_id, score, reason) for _, score, post_id, reason in ranked], limit)

    def _by_graph(self, graph, posts, vectors, candidates, recent, limit):
        items = graph.item_vectors(vectors)
        liked = [(items[post_id], weight) for post_id, weight in recent if post_id in items]
        if not liked:
            return [(post_id, 0.0, GRAPH_NO_DATA_REASON) for post_id in candidates[:limit]]
        profile = sum(vector * weight for vector, weight in liked) / sum(weight for _, weight in liked)
        ranked = sorted(((post_id, float(profile @ items[post_id]), GRAPH_REASON) for post_id in candidates
                         if post_id in items), key=lambda entry: entry[1], reverse=True)
        return self._one_per_product(posts, ranked, limit)

    @staticmethod
    def _one_per_product(posts, ranked, limit):
        # One listing per product first; further listings of the same product follow at the end.
        first, repeats, products = [], [], set()
        for post_id, score, reason in ranked:
            key = _product_key(post_id, posts[post_id])
            (repeats if key in products else first).append((post_id, score, reason))
            products.add(key)
        return (first + repeats)[:limit]

from collections import Counter
from typing import Protocol

from recommend.interest import Interest
from search.constraints import normalize
from settings import RecommendationConfig
from store import Store, newest_first


PROFILE_FIELDS = ("categorySlug", "brand")
# The joined text and image vector of every listing, the same for every user until a listing or vector changes.
_COMBINED: dict[tuple, dict] = {}


COLD_START_REASON = "Bài mới nhất vì chưa có lịch sử xem, thả tim hoặc lưu dùng được."
SIMILAR_REASON = "Nội dung bài gần với bài bạn đã quan tâm."
CATEGORY_REASON = "Có danh mục hoặc thương hiệu trùng với bài bạn đã quan tâm."
NEWEST_REASON = "Bài mới theo thời gian cập nhật."
SEARCH_REASON = "Khớp với nội dung bạn vừa tìm."
SPECS_REASON = "Cấu hình và giá gần với món bạn đã quan tâm."


# A stable code for each reason, so that callers need not compare the Vietnamese text.
REASON_BASIS = {
    COLD_START_REASON: "newest",
    SIMILAR_REASON: "similar",
    CATEGORY_REASON: "category",
    NEWEST_REASON: "newest",
    SEARCH_REASON: "search",
    SPECS_REASON: "specs",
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

    def recommend(self, userId: int, limit: int) -> list[tuple[int, float, str]]:
        # Read the version first: a change made while loading only makes the next request build the vectors again.
        key = (self.store.identity, self.store.version, tuple(sorted(self.models.items())), self.config.text_weight)
        items = _COMBINED.get(key)
        posts, history, vectors = self.store.recommendation_data(userId, self.models if items is None else {})
        searches = self.store.recent_searches(userId, self.config.search_limit)
        seen = {post_id for post_id, _ in history}
        candidates = [post_id for post_id in newest_first(posts)
                      if post_id not in seen and posts[post_id].get("authorId") != userId]
        weights = {"VIEW": self.config.view_weight, "LIKE": self.config.like_weight,
                   "SAVE": self.config.save_weight, "MESSAGE": self.config.message_weight}
        recent = self._decayed([(post_id, weights[kind]) for post_id, kind in history[-self.config.history_limit:]])
        if not recent and not searches:
            return [(post_id, 0.0, COLD_START_REASON) for post_id in candidates[:limit]]

        if items is None:
            items = _content_vectors(vectors, self.config.text_weight)
            _COMBINED.clear()  # only the latest is worth keeping
            _COMBINED[key] = items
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
        ranked = [(post_id, score, reason, tier) for tier, score, post_id, reason in ranked]
        ranked = self._diversified(ranked, items, limit)
        return self._one_per_product(posts, [(post_id, score, reason) for post_id, score, reason, _ in ranked], limit)

    def _decayed(self, recent):
        """Older events count less: the weight halves for every history_half_life newer events (oldest first)."""
        half_life = self.config.history_half_life
        if not half_life:
            return recent
        last = len(recent) - 1
        return [(post_id, weight * 0.5 ** ((last - position) / half_life))
                for position, (post_id, weight) in enumerate(recent)]

    def _diversified(self, ranked, items, limit):
        """Maximal marginal relevance within each tier: a listing too like one already picked drops down the list.

        Relevance is the score scaled to 0..1 inside the pool; likeness is the cosine of the content vectors, and
        a listing without a vector is not compared. The pool is only as long as the answer can reach. Each listing
        keeps its likeness to the closest one picked so far, so a step costs one comparison per listing left.
        """
        share = self.config.diversity
        if share >= 1 or len(ranked) < 2:
            return ranked
        pool = ranked[:max(limit * 4, 20)]
        result = []
        for tier in sorted({entry[3] for entry in pool}, reverse=True):
            left = [entry for entry in pool if entry[3] == tier]
            low, high = min(entry[1] for entry in left), max(entry[1] for entry in left)
            relevance = {entry[0]: (entry[1] - low) / (high - low) if high > low else 1.0 for entry in left}
            closest = {}
            while left:
                best = max(left, key=lambda entry: share * relevance[entry[0]]
                           - (1 - share) * closest.get(entry[0], 0.0))
                left.remove(best)
                result.append(best)
                if best[0] in items:
                    for entry in left:
                        if entry[0] in items:
                            alike = float(items[entry[0]] @ items[best[0]])
                            closest[entry[0]] = max(closest.get(entry[0], alike), alike)
        return result + ranked[len(pool):]

    @staticmethod
    def _one_per_product(posts, ranked, limit):
        # One listing per product first; further listings of the same product follow at the end.
        first, repeats, products = [], [], set()
        for post_id, score, reason in ranked:
            key = _product_key(post_id, posts[post_id])
            (repeats if key in products else first).append((post_id, score, reason))
            products.add(key)
        return (first + repeats)[:limit]

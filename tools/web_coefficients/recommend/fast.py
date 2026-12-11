from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from data import EVENT_KINDS
from recommend.interest import CHOICE_SPECS, TIERS_APART, Interest, _numbers
from recommend.recommender import _content_vectors, _features, _product_key
from store import newest_first

TOP_K = 10
MMR_POOL_MULTIPLIER = 4
MIN_MMR_POOL = 20
PROFILE_BATCH_SIZE = 64


@dataclass
class Content:
    items: dict[int, np.ndarray]
    matrix: np.ndarray
    available: np.ndarray
    roundoff: float


class FastRecommender:
    def __init__(self, dataset):
        self.dataset = dataset
        posts = {pid: dataset.posts[pid] for pid in dataset.candidate_ids}
        self.ids = newest_first(posts)
        self.positions = {pid: index for index, pid in enumerate(self.ids)}
        self.products = [_product_key(pid, posts[pid]) for pid in self.ids]
        categories = defaultdict(list)
        features = defaultdict(list)
        numbers = defaultdict(dict)
        choices = defaultdict(dict)
        self.by_author = defaultdict(list)
        for position, pid in enumerate(self.ids):
            post = posts[pid]
            categories[post.get("categorySlug")].append(position)
            for feature in _features(post):
                features[feature].append(position)
            for name, value in _numbers(post).items():
                numbers[name][position] = value
            for name in CHOICE_SPECS:
                value = (post.get("specs") or {}).get(name)
                if value is not None:
                    choices[name][position] = value
            if (author := post.get("authorId")) is not None:
                self.by_author[author].append(position)
        self.categories = {key: np.array(rows, dtype=np.intp) for key, rows in categories.items()}
        self.features = {key: np.array(rows, dtype=np.intp) for key, rows in features.items()}
        self.numbers = {}
        for name, values in numbers.items():
            column = np.full(len(posts), np.nan)
            column[list(values)] = list(values.values())
            self.numbers[name] = column
        self.choices = {}
        for name, values in choices.items():
            column = np.full(len(posts), None, dtype=object)
            for position, value in values.items():
                column[position] = value
            self.choices[name] = column
        self.excluded = [
            np.array(
                list({self.positions[pid] for pid, _ in user.history if pid in self.positions})
                + self.by_author.get(index, []), dtype=np.intp,
            )
            for index, user in enumerate(dataset.users)
        ]
        self.history_features = {pid: _features(post) for pid, post in dataset.posts.items()}
        self.content = lru_cache(maxsize=2)(self._content)

    def _content(self, text_weight):
        items = _content_vectors(self.dataset.vectors, text_weight)
        dimension = len(next(iter(items.values()))) if items else 0
        matrix = np.zeros((len(self.ids), dimension), dtype=np.float32)
        available = np.zeros(len(self.ids), dtype=bool)
        for index, pid in enumerate(self.ids):
            if pid in items:
                matrix[index] = items[pid]
                available[index] = True
        # A conservative bound for the difference between two float32 dot reductions,
        # including the norm of the float32 profile used as the divisor for both.
        unit_roundoff = np.finfo(matrix.dtype).eps / 2
        accumulation = (dimension + 1) * unit_roundoff
        roundoff = 4 * accumulation / (1 - accumulation)
        return Content(items, matrix, available, roundoff)

    def _interest_scores(self, interest, settings):
        extra = np.zeros(len(self.ids))
        for category, share in interest.categories.items():
            if category in self.categories:
                extra[self.categories[category]] = settings["category_weight"] * share
        if not settings["spec_weight"] or not (self.numbers or self.choices):
            return extra
        for category, positions in self.categories.items():
            means = interest.means.get(category, {})
            choices = interest.choices.get(category, {})
            count = len(means) + len(choices)
            if not count:
                continue
            similarity = np.zeros(len(positions))
            for name, mean in means.items():
                if name in self.numbers:
                    scale = TIERS_APART if name == "chip" else settings["doublings_apart"]
                    delta = np.abs(self.numbers[name][positions] - mean)
                    similarity += np.fmax(0.0, 1 - delta / scale)
            for name, shares in choices.items():
                if name in self.choices:
                    column = self.choices[name][positions]
                    for value, share in shares.items():
                        similarity[column == value] += share
            extra[positions] += settings["spec_weight"] * (similarity / count)
        return extra

    def _field_scores(self, recent):
        fields = Counter()
        for pid, weight in recent:
            for feature in self.history_features[pid]:
                fields[feature] += weight
        base = np.zeros(len(self.ids))
        for feature, weight in fields.items():
            if feature in self.features:
                base[self.features[feature]] += weight
        return base / sum(weight for _, weight in recent)

    def _profiles(self, indices, cfg, content):
        half_life = cfg["history_half_life"]
        weights = {kind: cfg[f"{kind.lower()}_weight"] for kind in EVENT_KINDS}
        histories = []
        profiles = np.zeros((len(indices), content.matrix.shape[1]), dtype=np.float32)
        lengths = []
        for row, index in enumerate(indices):
            history = self.dataset.users[index].history[-cfg["history_limit"]:]
            last = len(history) - 1
            recent = []
            for position, (pid, kind) in enumerate(history):
                weight = weights[kind]
                if half_life:
                    weight *= 0.5 ** ((last - position) / half_life)
                recent.append((pid, weight))
                if pid in content.items:
                    profiles[row] += content.items[pid] * weight
            histories.append(recent)
            profile = profiles[row]
            lengths.append(float((profile @ profile) ** 0.5))
        return histories, profiles, lengths

    @staticmethod
    def _prefix(tiers, scores, count, content, profile, length, extra):
        ordered = []
        for tier, eligible in enumerate(tiers):
            needed = min(len(eligible), count - len(ordered))
            if not needed:
                continue
            values = scores[eligible]
            if needed < len(eligible):
                cutoff = np.partition(values, len(values) - needed)[len(values) - needed]
                if tier == 0:
                    eligible = eligible[values >= cutoff - 2 * content.roundoff]
                else:
                    above = eligible[values > cutoff]
                    tied = eligible[values == cutoff][:needed - len(above)]
                    eligible = np.concatenate((above, tied))
            values = scores[eligible]
            if tier == 0:
                # Recalculate every possible prefix member with the same scalar dot as the web.
                values = np.fromiter(
                    (float(profile @ content.matrix[pos]) / length + extra[pos] for pos in eligible),
                    dtype=float, count=len(eligible),
                )
            order = np.lexsort((eligible, -values))[:needed]
            ordered.extend((int(eligible[i]), float(values[i]), tier) for i in order)
        return ordered

    def _select(self, ordered, content, diversity, pool_size):
        first, repeats, seen = [], [], set()

        def add(position):
            product = self.products[position]
            (repeats if product in seen else first).append(position)
            seen.add(product)

        pool = ordered[:pool_size]
        if diversity < 1 and len(pool) > 1:
            for tier in sorted({entry[2] for entry in pool}):
                entries = [(position, score) for position, score, level in pool if level == tier]
                positions = [position for position, _ in entries]
                values = np.array([score for _, score in entries])
                low, high = values.min(), values.max()
                relevance = (values - low) / (high - low) if high > low else np.ones_like(values)
                relevance *= diversity
                remaining = np.ones(len(entries), dtype=bool)
                closest = np.full(len(entries), -np.inf)
                likeness = np.zeros(len(entries))
                vectors = [content.items.get(self.ids[position]) for position in positions]
                for _ in entries:
                    utility = relevance - (1 - diversity) * likeness
                    utility[~remaining] = -np.inf
                    best = int(np.argmax(utility))
                    remaining[best] = False
                    add(positions[best])
                    if len(first) == TOP_K:
                        return first, repeats
                    if vectors[best] is not None:
                        for other in np.flatnonzero(remaining):
                            if vectors[other] is not None:
                                cosine = float(vectors[other] @ vectors[best])
                                closest[other] = max(closest[other], cosine)
                                likeness[other] = closest[other]
            ordered = ordered[pool_size:]
        for position, _, _ in ordered:
            add(position)
            if len(first) == TOP_K:
                break
        return first, repeats

    def _recommend(self, index, cfg, content, recent, profile, length, rough_dots):
        allowed = np.ones(len(self.ids), dtype=bool)
        allowed[self.excluded[index]] = False
        if not recent:
            return np.flatnonzero(allowed)[:TOP_K].tolist()
        available = content.available if length > 0 else np.zeros_like(allowed)
        tiers = np.flatnonzero(allowed & available), np.flatnonzero(allowed & ~available)
        interest = Interest([(self.dataset.posts[pid], weight) for pid, weight in recent], [])
        extra = self._interest_scores(interest, cfg)
        scores = extra.copy()
        if len(tiers[0]):
            scores[tiers[0]] += rough_dots[tiers[0]].astype(float) / length
        if len(tiers[1]):
            scores[tiers[1]] += self._field_scores(recent)[tiers[1]]
        pool_size = max(TOP_K * MMR_POOL_MULTIPLIER, MIN_MMR_POOL)
        available_count = sum(map(len, tiers))
        count = min(pool_size if cfg["diversity"] < 1 else TOP_K, available_count)
        while True:
            ordered = self._prefix(tiers, scores, count, content, profile, length, extra)
            first, repeats = self._select(ordered, content, cfg["diversity"], pool_size)
            if len(first) == TOP_K or count == available_count:
                return (first + repeats)[:TOP_K]
            count = min(count * 2, available_count)

    def rank(self, settings, indices):
        content = self.content(settings["text_weight"])
        for start in range(0, len(indices), PROFILE_BATCH_SIZE):
            batch = indices[start:start + PROFILE_BATCH_SIZE]
            histories, profiles, lengths = self._profiles(batch, settings, content)
            dots = profiles @ content.matrix.T
            for index, recent, profile, length, rough in zip(batch, histories, profiles, lengths, dots):
                positions = self._recommend(index, settings, content, recent, profile, length, rough)
                yield [self.ids[position] for position in positions]

    def diversity(self, settings, ranked):
        items = self.content(settings["text_weight"]).items
        vectors = [items[pid] for pid in ranked if pid in items]
        if len(vectors) < 2:
            return None
        matrix = np.asarray(vectors, dtype=float)
        pairs = np.triu_indices(len(vectors), k=1)
        return 1 - float((matrix @ matrix.T)[pairs].mean())

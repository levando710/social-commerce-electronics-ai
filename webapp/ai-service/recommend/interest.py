"""What the user seems to be after, read from structured fields: kind of device, RAM, storage, chip, price, searches.

The chip tiers and the way features are compared are rules written by hand. They are a rough guide, not a benchmark,
and none of this has been evaluated with real users.
"""
import re
from collections import Counter
from math import log2

from search.constraints import SATISFIED, check_constraint, normalize


# A gap of this many doublings (RAM, storage, price) or tiers (chip) counts as "not alike at all".
DOUBLINGS_APART = 2
TIERS_APART = 3
NUMERIC_SPECS = ("ramGb", "storageGb")
CHOICE_SPECS = ("connectivity", "noiseCancelling")


def _intel(match: re.Match) -> float:
    tier = {"3": 2, "5": 3, "7": 4, "9": 5}[match["series"]]
    number, suffix = match["number"] or "", match["suffix"] or ""
    if number:
        two = int(number[:2])
        generation = two if 10 <= two <= 14 and (len(number) == 5 or suffix.startswith("g")) else int(number[0])
        if generation <= 7:
            tier -= 1
    return tier


def _snapdragon(match: re.Match) -> float:
    if match["gen"]:
        return 5
    model = int(match["model"])
    if model >= 850:
        return 4
    return 3 if model >= 700 else 2 if model >= 600 else 1


CHIP_RULES = (
    (r"\bi(?P<series>[3579])(?:[- ]?(?P<number>\d{4,5})(?P<suffix>[a-z]\w*)?)?\b", _intel),
    (r"\bryzen ?(?P<series>[3579])\b", lambda m: {"3": 2, "5": 3, "7": 4, "9": 5}[m["series"]]),
    (r"\b(?:apple )?m(?P<series>[123])\b(?! ?\.2)", lambda m: {"1": 4, "2": 4.5, "3": 5}[m["series"]]),
    (r"\bsnapdragon ?(?:8 ?(?P<gen>gen ?\d)|(?P<model>\d{3}))\b", _snapdragon),
    (r"\ba(?P<series>1[1-8])\b(?= bionic| pro)", lambda m: 5 if int(m["series"]) >= 15 else 4 if int(m["series"]) >= 13
     else 3),
    (r"\bdimensity ?(?P<series>\d)\d{2,3}\b", lambda m: 5 if m["series"] == "9" else 4 if m["series"] == "8" else 3),
    (r"\bexynos ?(?P<series>\d)\d{2,3}\b", lambda m: 4 if m["series"] == "2" else 3 if m["series"] == "9" else 2),
    (r"\bhelio [a-z]\d{2}\b", lambda m: 2),
    (r"\b(?:celeron|pentium|athlon|core ?2 ?duo)\b", lambda m: 1),
)


def chip_tier(post: dict) -> float | None:
    """1 (entry) to 5 (top) from the CPU field, else from the title; None when neither names a known chip."""
    if post.get("categorySlug") not in ("laptop", "dien-thoai"):
        return None
    for text in ((post.get("specs") or {}).get("cpu"), post.get("title")):
        if not isinstance(text, str):
            continue
        for pattern, tier in CHIP_RULES:
            if match := re.search(pattern, normalize(text)):
                return tier(match)
    return None


def _numbers(post: dict) -> dict[str, float]:
    """Comparable values: sizes and price on a doubling scale, chip on its tier scale."""
    specs = post.get("specs") or {}
    values = {name: log2(specs[name]) for name in NUMERIC_SPECS
              if type(specs.get(name)) in (int, float) and specs[name] > 0}
    if post.get("price"):
        values["price"] = log2(post["price"])
    if (tier := chip_tier(post)) is not None:
        values["chip"] = tier
    return values


class Interest:
    """Built once per request from the weighted history and the recent searches (oldest first)."""

    def __init__(self, history: list[tuple[dict, float]], searches: list[list[dict]]):
        self.searches = [(constraints, position / len(searches)) for position, constraints in
                         enumerate(searches, start=1) if constraints]
        categories = Counter()
        for post, weight in history:
            categories[post.get("categorySlug")] += weight
        for constraints, recency in self.searches:
            for constraint in constraints:
                if constraint["name"] == "category":
                    categories[constraint["value"]] += recency
        total = sum(categories.values())
        self.categories = {name: value / total for name, value in categories.items() if name} if total else {}

        # Per kind of device, so that a headphone's price never says what a laptop should cost.
        self.means, self.choices = {}, {}
        sums, weights, choices = {}, {}, {}
        for post, weight in history:
            category = post.get("categorySlug")
            for name, value in _numbers(post).items():
                sums[category, name] = sums.get((category, name), 0) + value * weight
                weights[category, name] = weights.get((category, name), 0) + weight
            for name in CHOICE_SPECS:
                if (value := (post.get("specs") or {}).get(name)) is not None:
                    choices.setdefault((category, name), Counter())[value] += weight
        for (category, name), value in sums.items():
            self.means.setdefault(category, {})[name] = value / weights[category, name]
        for (category, name), counted in choices.items():
            self.choices.setdefault(category, {})[name] = {v: n / sum(counted.values()) for v, n in counted.items()}

    def category(self, post: dict) -> float:
        return self.categories.get(post.get("categorySlug"), 0.0)

    def alike(self, post: dict) -> float:
        """0..1: how near the listing's specs and price are to what the user looked at in the same kind of device.

        A feature the listing does not state counts as not alike.
        """
        category = post.get("categorySlug")
        means, choices = self.means.get(category, {}), self.choices.get(category, {})
        if not means and not choices:
            return 0.0
        values = _numbers(post)
        scores = [max(0.0, 1 - abs(values[name] - mean) / (TIERS_APART if name == "chip" else DOUBLINGS_APART))
                  if name in values else 0.0 for name, mean in means.items()]
        scores += [shares.get((post.get("specs") or {}).get(name), 0.0) for name, shares in choices.items()]
        return sum(scores) / len(scores)

    def searched(self, post: dict) -> float:
        """0..1: share of a recent search's conditions the listing satisfies; the best of them, newer counting more.

        The category of a search is a hard condition, as in the search itself.
        """
        best = 0.0
        # Newest first: a search can score at most its recency, so once that is no better the rest cannot be either.
        for constraints, recency in reversed(self.searches):
            if recency <= best:
                break
            if any(c["name"] == "category" and check_constraint(post, c)["state"] != SATISFIED for c in constraints):
                continue
            satisfied = sum(check_constraint(post, c)["state"] == SATISFIED for c in constraints)
            best = max(best, recency * satisfied / len(constraints))
        return best

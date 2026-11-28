"""The system's own requirement parser, attribute guard and query features for retrieval_study_v1.

This parser reads only the query text.  It never sees the requirements the query was generated from, and the judges
never see its output or the attribute table it checks against.
"""
from __future__ import annotations

from collections import Counter
import re

from phone_assistant.data.preparation.prepare_search_catalog import COLOR_ALIASES, COLORS

SCREEN_TOLERANCE = 0.3
MIN_UNLABELLED_STORAGE_GB = 32
MIN_BRAND_ITEMS = 3
# Brand strings of the catalog that are also ordinary words of a shopping query.
NOT_BRANDS = {"generic", "unknown", "apple store", "one", "new", "best", "smart", "sound", "audio", "tech", "pro",
              "phone", "laptop", "headphones", "wireless", "music", "sport", "beats by", "color", "super"}
RAM = r"(\d+)\s*(gb)\s*(?:of\s+)?(?:ram|memory)|(?:ram|memory)\s*(?:of\s+)?(\d+)\s*(gb)"
STORAGE = (r"(\d+)\s*(gb|tb)\s*(?:of\s+)?(?:internal\s+)?(?:storage|ssd|hdd|hard\s*(?:drive|disk)|space)"
           r"|(?:storage|ssd|hard\s*(?:drive|disk))\s*(?:of\s+)?(\d+)\s*(gb|tb)")
SCREEN = r"(\d+(?:\.\d+)?)\s*[- ]?\s*(?:inch(?:es)?\b|\"|”)"
PRICE = (r"(?:under|below|at most|no more than|less than|up to|max(?:imum)?(?: of)?|within|budget (?:of|is)|"
         r"not (?:more|over) than|cheaper than|capped at)\s*(?:about\s+)?\$?\s*(\d[\d,]*(?:\.\d+)?)\s*"
         r"(?:us\s+)?(?:dollars?|usd|bucks)?(?!\s*(?:gb|tb|inch|\"|hour|mm))"
         r"|\$\s*(\d[\d,]*(?:\.\d+)?)\s*(?:or (?:less|under|below)|max|maximum)"
         r"|(\d[\d,]*(?:\.\d+)?)\s*(?:us\s+)?(?:dollars?|usd|bucks)\s*(?:or (?:less|under|below)|max|maximum)")
NEGATED = r"(?:\bno|\bnot|\bwithout|\bdon't (?:need|want))\s+(?:\w+\s+)?$"
FORM_WORDS = {"in-ear": r"\bin[ -]ear\b|\bearbuds?\b", "over-ear": r"\bover[ -](?:the[ -])?ear\b",
              "on-ear": r"\bon[ -]ear\b"}
GROUP_WORDS = r"\b(?:phones?|smartphones?|laptops?|notebooks?|headphones?|earbuds?|earphones?|headsets?)\b"
APPEARANCE_WORDS = (r"\b(?:" + "|".join((*COLORS, *COLOR_ALIASES)) +
                    r"|colou?r(?:ed)?|slim|thin|sleek|compact|small|big|large|foldable|stylish|design|looks?)\b|"
                    + "|".join(FORM_WORDS.values()))
UNIT_NUMBER = r"\d+(?:\.\d+)?\s*(?:gb|tb|inch(?:es)?|\"|”|hours?|mm|dollars?|usd|bucks)|\$\s*\d"


def known_brands(records):
    counts = Counter(record["attributes"].get("brand") for record in records)
    return {brand for brand, count in counts.items()
            if brand and count >= MIN_BRAND_ITEMS and len(brand) > 1 and brand not in NOT_BRANDS}


def _unnegated(pattern, text):
    return next((match for match in re.finditer(pattern, text) if not re.search(NEGATED, text[:match.start()])), None)


def _gigabytes(match):
    value, unit = [group for group in match.groups() if group][:2]
    return int(value) * (1024 if unit == "tb" else 1)


def parse(query, brands):
    """{requirement: value} stated by the query."""
    text = " ".join(query.casefold().split())
    found = {}
    taken = []
    for name, pattern in (("ram_gb", RAM), ("storage_gb", STORAGE)):
        match = re.search(pattern, text)
        if match:
            found[name] = _gigabytes(match)
            taken.append(match.span())
    if "storage_gb" not in found:
        for match in re.finditer(r"(\d+)\s*(gb|tb)\b", text):
            overlaps = any(match.start() < end and start < match.end() for start, end in taken)
            if not overlaps and _gigabytes(match) >= MIN_UNLABELLED_STORAGE_GB:
                found["storage_gb"] = _gigabytes(match)
                break
    if match := re.search(SCREEN, text):
        found["screen_inch"] = float(match[1])
    if match := re.search(PRICE, text):
        found["price"] = float(next(group for group in match.groups() if group).replace(",", ""))
    if match := _unnegated(r"\b(" + "|".join((*COLORS, *COLOR_ALIASES)) + r")\b", text):
        found["color"] = COLOR_ALIASES.get(match[1], match[1])
    if brands:
        pattern = r"(?<![\w-])(" + "|".join(sorted(map(re.escape, brands), key=len, reverse=True)) + r")(?![\w-])"
        if match := _unnegated(pattern, text):
            found["brand"] = match[1]
    if _unnegated(r"\b(?:wireless|bluetooth|cordless)\b", text):
        found["connectivity"] = "wireless"
    elif _unnegated(r"\b(?:wired|corded)\b", text):
        found["connectivity"] = "wired"
    if _unnegated(r"\b(?:noise[ -]cancell?(?:ing|ation)|anc)\b", text):
        found["noise_cancelling"] = True
    for name, pattern in FORM_WORDS.items():
        if _unnegated(pattern, text):
            found["form_factor"] = name
            break
    return found


def state(attributes, name, value):
    """"satisfied", "unknown" or "violated" for one requirement against one item's structured attributes."""
    observed = attributes.get(name)
    if observed is None:
        return "unknown"
    if name in ("ram_gb", "storage_gb"):
        met = observed >= value
    elif name == "screen_inch":
        met = abs(observed - value) <= SCREEN_TOLERANCE
    elif name == "price":
        met = observed <= value
    elif name == "connectivity":
        met = set([value] if isinstance(value, str) else value) <= set(observed)
    else:
        met = observed == value
    return "satisfied" if met else "violated"


def counts(attributes, requirements):
    found = Counter(state(attributes, name, value) for name, value in requirements.items())
    return found["satisfied"], found["unknown"], found["violated"]


def query_features(query, brands):
    """The five features of the C2 selector, in the order of the protocol."""
    text = " ".join(query.casefold().split())
    return [float(bool(re.search(UNIT_NUMBER, text))), float(bool(re.search(APPEARANCE_WORDS, text))),
            float("brand" in parse(query, brands)), float(len(text.split())),
            float(bool(re.search(GROUP_WORDS, text)))]

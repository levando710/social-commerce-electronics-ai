"""Product groups from Amazon Reviews 2023 category paths, and the counts needed to choose them.

``--filter`` keeps the metadata of the candidate groups (device items only, decided by the catalog category path, never
by the title).  ``--report`` joins them with the 5-core rating files and reports, per group, items, interactions, users,
the within-group k-core sizes and how often each key specification is filled in.  Nothing is trained or labelled here.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from phone_assistant.recommendation.recsys_data import ROOT, sha256

METADATA = ROOT / "data/external/amazon_2023_groups_v1"
RATINGS = {"Electronics": ROOT / "data/external/amazon_5core_electronics/Electronics.csv.gz",
           "Cell_Phones_and_Accessories": ROOT / "data/external/amazon_5core/Cell_Phones_and_Accessories.csv.gz"}
# group -> (exact category-path element that marks a device, rating file that holds its interactions)
GROUPS = {"phone": ("Cell Phones", "Cell_Phones_and_Accessories"), "laptop": ("Laptops", "Electronics"),
          "headphones": ("Headphones & Earbuds", "Electronics"), "camera": ("Digital Cameras", "Electronics"),
          "tv": ("Televisions", "Electronics")}
KEPT_FIELDS = ("parent_asin", "title", "store", "main_category", "categories", "features", "description", "details",
               "price", "rating_number")
# attribute -> (words that a structured detail key must contain, pattern for free text)
ATTRIBUTES = {
    "phone": {"ram": (("ram",), r"\b\d{1,2}\s?GB\s+(of\s+)?RAM\b|\bRAM\s*[:\-]?\s*\d{1,2}\s?GB"),
              "storage": (("storage", "memory storage", "hard disk", "digital storage"), r"\b(8|16|32|64|128|256|512)\s?GB\b|\b1\s?TB\b"),
              "battery": (("battery capacity", "battery power", "battery_capacity"), r"\b\d{4}\s?mAh\b")},
    "laptop": {"cpu": (("processor", "cpu"), r"\b(core\s?i[3579]|ryzen\s?[3579]|celeron|pentium|apple\s?m[1-4]|snapdragon|athlon)\b"),
               "ram": (("ram",), r"\b\d{1,2}\s?GB\s+(of\s+)?(DDR\d\s+)?(RAM|memory)\b|\bRAM\s*[:\-]?\s*\d{1,2}\s?GB"),
               "screen": (("screen size", "display size", "standing screen"), r"\b1[0-9](\.\d)?\s?(\"|-?inch|in\b)")},
    "headphones": {"connectivity": (("connectivity", "wireless communication", "headphones jack"), r"\b(bluetooth|wireless|wired|3\.5\s?mm|usb-?c)\b"),
                   "noise_control": (("noise control", "noise cancel"), r"noise[\s-]?(cancel|isolat)|\bANC\b"),
                   "battery": (("battery life", "battery average life", "battery charge"), r"\b\d{1,3}\s?(hours|hrs|hour)\b|\b\d{2,4}\s?mAh\b")},
}


def group_of(product):
    path = [str(part).strip() for part in (product.get("categories") or [])]
    for name, (marker, _) in GROUPS.items():
        if marker in path[1:]:
            return name
    return None


def slim(product):
    kept = {field: product.get(field) for field in KEPT_FIELDS}
    images = product.get("images") or []
    first = images[0] if images else {}
    kept["image_url"] = first.get("large") or first.get("hi_res") if isinstance(first, dict) else None
    kept["image_count"] = len(images)
    return kept


def filter_metadata(source=METADATA):
    """Write one ASCII-escaped JSONL per group (a product appears once even if listed in both source files)."""
    folder = source / "groups"
    folder.mkdir(parents=True, exist_ok=True)
    markers = tuple(marker for marker, _ in GROUPS.values())
    seen, counts, scanned = set(), Counter(), {}
    handles = {name: (folder / f"{name}.jsonl").open("w", encoding="utf-8") for name in GROUPS}
    try:
        for path in sorted(source.glob("meta_*.jsonl")):
            lines = 0
            with path.open("rb") as stream:
                for raw in stream:
                    lines += 1
                    text = raw.decode("utf-8")
                    if not any(marker in text for marker in markers) and "\\u0026" not in text:
                        continue
                    product = json.loads(text)
                    name = group_of(product)
                    if name and product.get("parent_asin") not in seen:
                        seen.add(product["parent_asin"])
                        counts[name] += 1
                        handles[name].write(json.dumps(slim(product), ensure_ascii=True) + "\n")
            scanned[path.name] = lines
            print(f"scanned {path.name}: {lines} items", flush=True)
    finally:
        for handle in handles.values():
            handle.close()
    return {"scanned": scanned, "kept": dict(counts)}


def read_group(path):
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def attribute_coverage(name, products):
    result = {}
    for attribute, (keys, pattern) in ATTRIBUTES.get(name, {}).items():
        expression = re.compile(pattern, re.I)
        structured = either = 0
        for product in products:
            details = product.get("details") or {}
            has_detail = any(str(value).strip() and any(word in re.sub(r"[_\s]+", " ", key.lower()).split(" ")
                             or (" " in word and word in key.lower()) for word in keys) for key, value in details.items())
            text = " ".join([str(product.get("title") or ""), *map(str, product.get("features") or []),
                             *map(str, product.get("description") or [])])
            structured += has_detail
            either += has_detail or bool(expression.search(text))
        total = max(len(products), 1)
        result[attribute] = {"structured_field": round(structured / total, 3), "field_or_text": round(either / total, 3)}
    return result


def k_core(pairs, k):
    """Iteratively drop users and items with fewer than ``k`` interactions."""
    pairs = set(pairs)
    while True:
        users, items = Counter(u for u, _ in pairs), Counter(i for _, i in pairs)
        kept = {(u, i) for u, i in pairs if users[u] >= k and items[i] >= k}
        if len(kept) == len(pairs):
            return {"interactions": len(kept), "users": len({u for u, _ in kept}), "items": len({i for _, i in kept})}
        pairs = kept


def read_interactions(path, items, positive_rating=4.0):
    """-> {item_group_id: set of (user, item)} for positive ratings, plus the count of all ratings per group."""
    positive, every = defaultdict(set), Counter()
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            name = items.get(row["parent_asin"])
            if name:
                every[name] += 1
                if float(row["rating"]) >= positive_rating:
                    positive[name].add((row["user_id"], row["parent_asin"]))
    return positive, every


def report(source=METADATA, ratings=RATINGS):
    groups = {name: read_group(source / "groups" / f"{name}.jsonl") for name in GROUPS}
    result = {"rule": "device items by exact category-path element; positive means rating >= 4", "groups": {}}
    for category, rating_path in ratings.items():
        items = {p["parent_asin"]: name for name, (_, wanted) in GROUPS.items() if wanted == category for p in groups[name]}
        positive, every = read_interactions(rating_path, items)
        for name, (_, wanted) in GROUPS.items():
            if wanted != category:
                continue
            pairs = positive.get(name, set())
            per_user = Counter(u for u, _ in pairs)
            result["groups"][name] = {
                "catalog_items": len(groups[name]),
                "items_with_positive_ratings": len({i for _, i in pairs}),
                "ratings_all": every[name], "ratings_positive": len(pairs), "users_positive": len(per_user),
                "users_with_2plus": sum(c >= 2 for c in per_user.values()),
                "users_with_3plus": sum(c >= 3 for c in per_user.values()),
                "within_group_3core": k_core(pairs, 3), "within_group_5core": k_core(pairs, 5),
                "attributes": attribute_coverage(name, groups[name])}
        print(f"joined ratings of {category}", flush=True)
    result["source_sha256"] = sha256(Path(__file__))
    (source / "group_report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=METADATA)
    parser.add_argument("--filter", action="store_true")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if args.filter:
        print(json.dumps(filter_metadata(args.source), indent=2))
    if args.report:
        print(json.dumps(report(args.source), indent=2))


if __name__ == "__main__":
    main()

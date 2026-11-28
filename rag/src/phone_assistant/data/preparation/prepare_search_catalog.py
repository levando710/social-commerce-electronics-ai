"""Build the searchable catalog of retrieval_study_v1: one record per phone, laptop and headphones item.

Each record keeps the listing text, the structured attributes used by the constraint guard and the query fact cards,
and a family identifier so that variants of one product never serve as targets twice.  An attribute that is absent,
or that two fields state differently, is left out: it counts as unknown and is never guessed.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from phone_assistant.common.project_layout import source_path
from phone_assistant.data.preparation.prepare_corpus import DETAIL_KEYS
from phone_assistant.recommendation.recsys_data import ROOT, read_jsonl, sha256

GROUPS = ("phone", "laptop", "headphones")
MAX_PHONE_RAM_GB = 16
SPLIT = ROOT / "data/external/benchmarks/product_groups_v1"
OUTPUT = ROOT / "data/external/benchmarks/group_search_v1"
STORAGE_KEYS = {"phone": ("Memory Storage Capacity",), "laptop": ("Hard Disk Size", "Hard Drive")}
RAM_KEYS = ("Ram Memory Installed Size", "RAM")
SCREEN_KEYS = ("Screen Size", "Standing screen display size")
CONNECTION_KEYS = ("Connectivity Technology", "Connectivity technologies")
TEXT_DETAIL_KEYS = tuple(dict.fromkeys((*DETAIL_KEYS, *RAM_KEYS, *SCREEN_KEYS, *CONNECTION_KEYS, "Hard Disk Size",
                                        "Hard Drive", "Form Factor", "Operating System", "Processor",
                                        "Battery Capacity")))
COLORS = ("black", "white", "silver", "gray", "blue", "red", "green", "gold", "pink", "purple", "yellow", "orange",
          "brown", "beige")
COLOR_ALIASES = {"grey": "gray"}
BRAND_SUFFIXES = r"\b(consumer audio|electronics|computers?|mobile|official|inc|corp|corporation|co|ltd|llc)\b"
FORM_FACTORS = {"in-ear": r"\bin[ -]?ear\b|\bearbuds?\b", "over-ear": r"\bover[ -]?ear\b", "on-ear": r"\bon[ -]?ear\b"}
NOISE_CANCELLING = r"\b(?:active noise[ -]?cancel\w*|noise[ -]?cancell?(?:ing|ation))\b"
NEGATED_BEFORE = r"(?:\bno|\bnot|\bwithout|\bnon)[ -]+$"


def text_of(value):
    values = value if isinstance(value, list) else [value]
    return " ".join(str(item) for item in values if item)


def brand_of(product, details):
    raw = str(details.get("Brand") or product.get("store") or "").casefold()
    cleaned = " ".join(re.sub(BRAND_SUFFIXES, " ", re.sub(r"[^a-z0-9&+ -]", " ", raw)).split())
    return cleaned or None


def color_of(details):
    words = re.findall(r"[a-z]+", str(details.get("Color") or "").casefold())
    found = {COLOR_ALIASES.get(word, word) for word in words} & set(COLORS)
    return found.pop() if len(found) == 1 else None


def agreed(values):
    """The single value the stated fields agree on, otherwise None."""
    found = {value for value in values if value is not None}
    return found.pop() if len(found) == 1 else None


def gigabytes(raw):
    match = re.match(r"\s*(\d+(?:\.\d+)?)\s*(tb|gb)\b", str(raw or "").casefold())
    if not match:
        return None
    value = float(match[1]) * (1024 if match[2] == "tb" else 1)
    return int(value) if value > 0 and value.is_integer() else None


def inches(raw):
    match = re.match(r"\s*(\d+(?:\.\d+)?)\s*inch", str(raw or "").casefold())
    value = float(match[1]) if match else 0
    return value if 2 <= value <= 24 else None


def connectivity_of(details):
    text = " ".join(str(details.get(key) or "") for key in CONNECTION_KEYS).casefold()
    found = []
    if re.search(r"wireless|bluetooth", text):
        found.append("wireless")
    if re.search(r"\bwired\b", text):
        found.append("wired")
    return found or None


def form_factor_of(details):
    text = str(details.get("Form Factor") or "").casefold()
    found = {name for name, pattern in FORM_FACTORS.items() if re.search(pattern, text)}
    return found.pop() if len(found) == 1 else None


def noise_cancelling_of(product):
    """True only when the title or features state it; silence about it is unknown, not False."""
    text = f"{product.get('title') or ''} {text_of(product.get('features'))}".casefold()
    for match in re.finditer(NOISE_CANCELLING, text):
        # "noise cancelling microphone" is about the caller's voice, not about what the listener hears.
        if re.match(r"\s*(?:boom )?(?:mic\b|microphone)", text[match.end():]):
            continue
        if not re.search(NEGATED_BEFORE, text[:match.start()]):
            return True
    return None


def attributes_of(product, group):
    details = product.get("details") or {}
    price = product.get("price")
    found = {"brand": brand_of(product, details), "color": color_of(details),
             "price": float(price) if isinstance(price, (int, float)) and price > 0 else None}
    if group == "headphones":
        found.update(connectivity=connectivity_of(details), form_factor=form_factor_of(details),
                     noise_cancelling=noise_cancelling_of(product))
    else:
        found.update(storage_gb=agreed(gigabytes(details.get(key)) for key in STORAGE_KEYS[group]),
                     ram_gb=agreed(gigabytes(details.get(key)) for key in RAM_KEYS),
                     screen_inch=agreed(inches(details.get(key)) for key in SCREEN_KEYS))
        # Sellers often type the storage size into the RAM field of a phone.
        if group == "phone" and (found["ram_gb"] or 0) > MAX_PHONE_RAM_GB:
            found["ram_gb"] = None
    return {name: value for name, value in found.items() if value is not None}


def image_of(product):
    images = product.get("images") or []
    ordered = sorted((image for image in images if isinstance(image, dict)),
                     key=lambda image: image.get("variant") != "MAIN")
    return next((image.get("large") or image.get("hi_res") for image in ordered
                 if image.get("large") or image.get("hi_res")), None)


def families(records):
    """Family id per item: items are linked by an equal case-folded title or an equal main image."""
    parent = {record["item_id"]: record["item_id"] for record in records}

    def root(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    seen = {}
    for record in records:
        keys = [("title", " ".join(record["title"].casefold().split())), ("image", record["image_url"])]
        for key in (key for key in keys if key[1]):
            if key in seen:
                first, second = sorted((root(seen[key]), root(record["item_id"])))
                parent[second] = first
            else:
                seen[key] = record["item_id"]
    return {record["item_id"]: root(record["item_id"]) for record in records}


def record_of(product, group):
    details = product.get("details") or {}
    return {"item_id": product["parent_asin"], "group": group, "title": str(product.get("title") or ""),
            "brand": str(details.get("Brand") or product.get("store") or ""),
            "features": text_of(product.get("features")), "description": text_of(product.get("description")),
            "details": {key: str(details[key]) for key in TEXT_DETAIL_KEYS if details.get(key)},
            "attributes": attributes_of(product, group), "image_url": image_of(product)}


def build(products, groups):
    records = sorted((record_of(product, groups[product["parent_asin"]]) for product in products
                      if groups.get(product["parent_asin"]) in GROUPS), key=lambda record: record["item_id"])
    family = families(records)
    for record in records:
        record["family"] = family[record["item_id"]]
    return records


def summary(records):
    result = {}
    for group in GROUPS:
        rows = [record for record in records if record["group"] == group]
        coverage = Counter(name for record in rows for name in record["attributes"])
        result[group] = {"items": len(rows), "families": len({record["family"] for record in rows}),
                         "attribute_coverage": dict(sorted(coverage.items())),
                         "families_with_image_and_two_attributes": len({
                             record["family"] for record in rows
                             if record["image_url"] and len(record["attributes"]) >= 2})}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("The catalog already exists; use a new output for a changed method")
    groups = json.loads((args.split / "item_groups.json").read_text(encoding="utf-8"))["groups"]
    records = build(read_jsonl(args.split / "products.jsonl"), groups)
    args.output.mkdir(parents=True)
    with (args.output / "catalog.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        # ASCII output: listings contain U+2028 and friends, which would split a line when the file is read back.
        handle.writelines(json.dumps(record) + "\n" for record in records)
    manifest = {"split_manifest_sha256": sha256(args.split / "manifest.json"),
                "source_sha256": sha256(source_path("prepare_search_catalog.py")),
                "catalog_sha256": sha256(args.output / "catalog.jsonl"), "groups": summary(records)}
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest["groups"], indent=2))


if __name__ == "__main__":
    main()

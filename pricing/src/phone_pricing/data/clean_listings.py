"""Clean the collected sale listings of the three web categories without changing the raw files.

Every raw row stays in the output with `usable`, `exclude_reason` and `group_id`, so each exclusion
can be checked. `group_id` links reposts and near copies so they never cross a train/test split.
"""

from __future__ import annotations

import argparse
import hashlib
import re

import numpy as np
import pandas as pd

from phone_pricing.common.project_paths import (PROCESSED_DATA_DIR, RAW_DATA_DIR, RAW_PHONE_DATA,
                                                configure_utf8_output, ensure_project_dirs)
from phone_pricing.features.listing_features import extract, fold, is_broken, normalize_brand, remove_prices

RAW_FILES = {
    "laptop": RAW_DATA_DIR / "dataset_laptop.csv",
    "headphones": RAW_DATA_DIR / "dataset_headphones.csv",
    "phone": RAW_PHONE_DATA,
}
PRICE_BOUNDS = {"laptop": (500_000, 150_000_000), "headphones": (30_000, 30_000_000), "phone": (300_000, 100_000_000)}
QUALITY_FLAGS = ["is_accessory", "is_broken", "is_wanted", "is_suspected_fake", "price_suspicious"]
CONDITIONS = {"Mới": "new", "Đã sử dụng (qua sửa chữa)": "repaired"}
_PHONE_ACCESSORY = re.compile(r"^(?:op lung|bao da|kinh cuong luc|cu sac|cap sac|man hinh|vo may|hop|pin)\b")
_WANTED = re.compile(r"^(?:can mua|thu mua|can tim|mua lai)\b")
_FAKE = re.compile(r"(?<![a-z])(?:rep 1|hang rep|like auth|super fake|fake loai)(?![a-z])")


def listing_from_row(category: str, row: dict) -> dict:
    """A raw row seen the way the web form would send it."""
    def value(key):
        item = row.get(key)
        return None if item is None or (isinstance(item, float) and np.isnan(item)) else item

    specs = {
        "laptop": {"cpu": "cpu", "ramGb": "ram_gb", "storageGb": "storage_gb", "storageType": "storage_type",
                   "gpu": "gpu", "screenInch": "screen_inch", "resolution": "resolution"},
        "headphones": {"style": "type", "connectivity": "connectivity", "noiseCancelling": "noise_cancelling"},
        "phone": {"storageGb": "capacity"},
    }[category]
    found = {web: value(raw) for web, raw in specs.items() if value(raw) is not None}
    if category == "phone" and "storageGb" in found:
        match = re.match(r"\s*(\d+)\s*(TB|GB)", str(found.pop("storageGb")), re.I)
        if match:
            found["storageGb"] = int(match.group(1)) * (1024 if match.group(2).upper() == "TB" else 1)
    return {
        "category": category,
        "title": value("subject") or "",
        "description": value("body") or "",
        "brand": value("brand") or "",
        "model": value("model") or "",
        "condition": CONDITIONS.get(value("condition"), "used"),
        "conditionPercent": None,
        "specs": found,
    }


def _text_key(text) -> str:
    return re.sub(r"[^a-z0-9]+", " ", fold(text)).strip()


def group_ids(frame: pd.DataFrame) -> list[int]:
    """Union rows with the same long description, or the same title and price."""
    parent = list(range(len(frame)))

    def find(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    seen: dict[str, int] = {}
    for index, (subject, body, price) in enumerate(zip(frame["subject"], frame["body"], frame["price"])):
        description = _text_key(remove_prices(body))
        keys = [f"t:{_text_key(remove_prices(subject))}|{price}"]
        if len(description) >= 80:
            keys.append("b:" + hashlib.sha1(description.encode()).hexdigest())
        for key in keys:
            if key in seen:
                parent[find(index)] = find(seen[key])
            else:
                seen[key] = index
    return [find(index) for index in range(len(frame))]


def exclusion_reason(category: str, row: dict) -> str:
    text = f"{row.get('subject', '')}\n{row.get('body', '')}"
    title = fold(row.get("subject"))
    reasons = [flag for flag in QUALITY_FLAGS if str(row.get(flag, "")).lower() == "true"]
    if "is_broken" not in reasons and is_broken(text):
        reasons.append("broken_text")
    low, high = PRICE_BOUNDS[category]
    price = row.get("price")
    if not (price == price and low <= price <= high) and "price_suspicious" not in reasons:
        reasons.append("price_out_of_bounds")
    if category == "phone":
        if _PHONE_ACCESSORY.search(title) or "dien thoai ban" in title:
            reasons.append("not_a_phone")
        if _WANTED.search(title):
            reasons.append("is_wanted")
        if _FAKE.search(fold(text)):
            reasons.append("is_suspected_fake")
    return ";".join(reasons)


def clean_category(category: str, raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.copy()
    if "ad_id" in frame:
        frame = frame.drop_duplicates("ad_id")
    frame = frame.drop_duplicates(["subject", "price", "body"]).reset_index(drop=True)
    frame["price"] = pd.to_numeric(frame["price"], errors="coerce")
    records = frame.to_dict("records")
    frame["exclude_reason"] = [exclusion_reason(category, row) for row in records]

    # Prices far from the median of the same stated model are listing mistakes more often than bargains.
    if "model" in frame:
        key = frame["brand"].map(fold) + "|" + frame["model"].map(fold)
        usable = frame["exclude_reason"].eq("") & frame["model"].notna()
        stats = frame[usable].groupby(key[usable])["price"].agg(["median", "count"])
        median = key.map(stats["median"].where(stats["count"] >= 5))
        outlier = usable & median.notna() & ((frame["price"] > median * 5) | (frame["price"] < median / 5))
        frame.loc[outlier, "exclude_reason"] = "price_far_from_model"
    frame["usable"] = frame["exclude_reason"].eq("")
    frame["group_id"] = group_ids(frame)

    listings = [listing_from_row(category, row) for row in records]
    features = [extract({**item, "brand": normalize_brand(item["brand"], item["title"])}) for item in listings]
    for name in {"laptop": ("ram_gb", "storage_gb", "cpu_family"), "headphones": ("kind", "wireless"),
                 "phone": ("storage_gb",)}[category]:
        frame["parsed_" + name] = [item[name] for item in features]
    return frame


def main() -> None:
    configure_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--category", choices=[*RAW_FILES, "all"], default="all")
    args = parser.parse_args()
    ensure_project_dirs()
    for category in (RAW_FILES if args.category == "all" else [args.category]):
        raw = pd.read_csv(RAW_FILES[category], encoding="utf-8-sig", low_memory=False)
        frame = clean_category(category, raw)
        path = PROCESSED_DATA_DIR / f"{category}_listing_clean.csv"
        frame.to_csv(path, index=False, encoding="utf-8-sig")
        reasons = frame.loc[~frame["usable"], "exclude_reason"].str.split(";").explode().value_counts()
        print(f"{category}: raw={len(raw)} kept_rows={len(frame)} usable={int(frame['usable'].sum())} "
              f"groups={frame.loc[frame['usable'], 'group_id'].nunique()} -> {path}")
        print("  excluded:", reasons.to_dict())
        print("  filled:", {name[7:]: f"{(frame[name].notna() & frame[name].astype(str).ne('unknown')).mean():.1%}"
                            for name in frame.columns if name.startswith("parsed_")})


if __name__ == "__main__":
    main()

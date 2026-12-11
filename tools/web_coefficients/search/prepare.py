import random
from collections import Counter
from fractions import Fraction
from time import perf_counter

from common import (
    BENCHMARKS, DATA, EXPECTED_QUERIES, GROUP_SEARCH, OUTPUT, PARTS, PROTOCOL_PATH, SEED,
    digest, read_json, read_rows, write_json, write_rows,
)


ENGLISH_SIZE = 8_856
VIETNAMESE_SIZE = 3_000
CATEGORY_SLUGS = {"phone": "dien-thoai", "laptop": "laptop", "headphones": "tai-nghe"}
SPEC_KEYS = {
    "ram_gb": "ramGb", "storage_gb": "storageGb", "screen_inch": "screenInch",
    "battery_health": "batteryHealth", "color": "color", "connectivity": "connectivity",
    "noise_cancelling": "noiseCancelling", "form_factor": "formFactor",
}


def make_post(record, post_id):
    attributes = record["attributes"]
    specs = {name: attributes[key] for key, name in SPEC_KEYS.items() if key in attributes}
    if isinstance(connectivity := specs.get("connectivity"), list):
        specs["connectivity"] = " / ".join(connectivity)
    return {
        "postId": post_id, "item_id": record["item_id"], "title": record["title"],
        "description": "\n".join(text for text in (record["features"], record["description"]) if text),
        "brand": record["brand"], "categorySlug": CATEGORY_SLUGS[record["group"]],
        "specs": specs, "price": attributes.get("price"), "imageUrls": [record["image_url"]],
    }


def sample_catalog(records, targets):
    # Apply the catalog proportions to the slots left after reserving the targets.
    sizes = Counter(record["group"] for record in records)
    remaining = VIETNAMESE_SIZE - len(targets)
    quota = {group: Fraction(remaining * count, len(records)) for group, count in sizes.items()}
    counts = {group: int(value) for group, value in quota.items()}
    remainder_order = sorted(quota, key=lambda group: (counts[group] - quota[group], group))
    for group in remainder_order[:remaining - sum(counts.values())]:
        counts[group] += 1

    rng = random.Random(SEED)
    sampled = set(targets)
    for group in sorted(counts):
        pool = sorted(record["item_id"] for record in records
                      if record["group"] == group and record["item_id"] not in targets)
        sampled.update(rng.sample(pool, counts[group]))
    return sampled, counts


def photo_urls(targets):
    products_path = BENCHMARKS / "product_groups_v1/products.jsonl"
    result = {}
    seen = set()
    for product in read_rows(products_path):
        item_id = product["parent_asin"]
        if item_id not in targets:
            continue
        if item_id in seen:
            raise ValueError(f"Duplicate product metadata for {item_id}")
        seen.add(item_id)
        for image in product.get("images") or []:
            if image.get("variant") and image["variant"].upper() != "MAIN":
                result[item_id] = next((image[key] for key in ("large", "hi_res", "thumb") if image.get(key)), None)
                break
    if seen != targets:
        raise ValueError(f"Missing product metadata for {len(targets - seen)} targets")
    return {item_id: url for item_id, url in result.items() if url}


def prepare():
    started = perf_counter()
    catalog_path = GROUP_SEARCH / "catalog.jsonl"
    source_queries = GROUP_SEARCH / "queries/queries.jsonl"
    vietnamese_tests = GROUP_SEARCH / "queries/queries_vi.jsonl"
    translation_contract = GROUP_SEARCH / "queries/contract_vi.json"
    contract = read_json(translation_contract)
    if digest(source_queries) != contract["queries_sha256"]:
        raise ValueError("English queries do not match the Vietnamese query contract")

    records = list(read_rows(catalog_path))
    item_ids = {record["item_id"] for record in records}
    if len(records) != ENGLISH_SIZE or len(item_ids) != ENGLISH_SIZE:
        raise ValueError("Unexpected English catalog size or duplicate IDs")
    queries = [row for row in read_rows(source_queries) if row["part"] in PARTS]
    if Counter(row["part"] for row in queries) != EXPECTED_QUERIES:
        raise ValueError("Unexpected validation or test count")
    if len({row["query_id"] for row in queries}) != len(queries):
        raise ValueError("Duplicate query IDs")
    targets = {row["item_id"] for row in queries}
    if not targets <= item_ids:
        raise ValueError("Catalog is missing query targets")
    vi_test_rows = list(read_rows(vietnamese_tests))
    vi_test_ids = {row["query_id"] for row in vi_test_rows if row.get("query")}
    if len(vi_test_rows) != EXPECTED_QUERIES["test"] or vi_test_ids != {
        row["query_id"] for row in queries if row["part"] == "test"
    }:
        raise ValueError("Vietnamese test does not match the English test IDs")

    selected, sampled_counts = sample_catalog(records, targets)
    if len(selected) != VIETNAMESE_SIZE or not targets <= selected:
        raise ValueError("Unexpected Vietnamese sample")
    english = [make_post(row, post_id) for post_id, row in enumerate(records, start=1)]
    vietnamese_source = [post for post in english if post["item_id"] in selected]
    photos = photo_urls(targets)
    write_rows(DATA / "english_posts.jsonl", english)
    write_rows(DATA / "vietnamese_source_posts.jsonl", vietnamese_source)
    write_rows(DATA / "english_queries.jsonl", queries)
    write_json(DATA / "photo_urls.json", photos)
    manifest = {
        "inputs_sha256": {str(path.name): digest(path) for path in (
            PROTOCOL_PATH, catalog_path, source_queries, vietnamese_tests, translation_contract,
        )},
        "seed": SEED, "english_items": len(english), "vietnamese_items": len(vietnamese_source),
        "targets": len(targets), "sampled_non_targets_by_group": sampled_counts,
        "vietnamese_by_category": dict(Counter(post["categorySlug"] for post in vietnamese_source)),
        "query_counts": EXPECTED_QUERIES,
        "photo_queries": dict(Counter(row["part"] for row in queries if row["item_id"] in photos)),
        "source_price_items": len([post for post in english if post["price"] is not None]),
        "seconds": perf_counter() - started,
    }
    write_json(OUTPUT / "prepare.json", manifest)
    print(manifest, flush=True)


if __name__ == "__main__":
    prepare()

"""Sharded, resumable text and image features for a large catalog (GPU or CPU).

Same text policy and pinned encoders as ``build_connected_features``; differences needed at 100k items: images are
encoded from memory instead of being stored, and results are checkpointed per shard instead of per item.  The output
has the layout that ``recsys_data.load_features`` verifies.  No reviews or ratings enter the text.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import shutil
import threading
import time
import warnings

import numpy as np

from phone_assistant.common.catalog_schema import catalog_text, make_hierarchy
from phone_assistant.common.project_layout import source_path
from phone_assistant.features.build_connected_features import atomic_json, image_urls
from phone_assistant.recommendation.recsys_data import ROOT, sha256
from phone_assistant.retrieval.search.dense_search import load_encoder, text_chunks

SPLIT = ROOT / "data/external/benchmarks/product_groups_v1"
TEXT_DIMENSIONS, IMAGE_DIMENSIONS = 384, 512
FIELDS = ("parent_asin", "title", "store", "features", "description", "categories", "details", "images")
HTTP = threading.local()


def load_products(split):
    """Products in item-index order, keeping only the fields features may use (the full file is large)."""
    maps = json.loads((split / "id_maps.json").read_text(encoding="utf-8"))["items"]
    products = [None] * len(maps)
    with (split / "products.jsonl").open("r", encoding="utf-8") as stream:
        for line in stream:
            product = json.loads(line)
            products[maps[product["parent_asin"]]] = {field: product.get(field) for field in FIELDS}
    if any(product is None for product in products):
        raise ValueError("products.jsonl does not cover every item of the split")
    return products


def preferred_urls(product):
    """Main view only; the ~500 px rendition first, which already exceeds the encoder's 224 px input."""
    entries = [entry for entry in product.get("images") or [] if isinstance(entry, dict)]
    large = {entry.get("large") for entry in entries}
    return sorted(image_urls({"images": entries}), key=lambda url: url not in large)


def decode(content, short_side=448):
    """RGB picture, shrunk so a window of them stays small in memory (the encoder reads 224 px)."""
    from PIL import Image
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(content)) as image:
            if image.width * image.height > 20_000_000:
                raise ValueError("Image exceeds 20 million pixels")
            if min(image.size) < 16:
                raise ValueError("Image is a placeholder or too thin to encode")
            picture = image.convert("RGB")
    scale = short_side / min(picture.size)
    if scale < 1:
        picture = picture.resize((round(picture.width * scale), round(picture.height * scale)), Image.BICUBIC)
    return picture


def download(product, attempts=3):
    """(record, RGB image or None). Failures are recorded, never replaced by another picture."""
    import requests
    if not hasattr(HTTP, "session"):
        HTTP.session = requests.Session()
    item, error = product["parent_asin"], "No supported image URL"
    # Any failure stays with its own item: one bad record must not stop 100k. --max-failed bounds the total.
    try:
        urls = preferred_urls(product)
    except Exception as exc:
        urls, error = [], f"{type(exc).__name__}: {str(exc)[:160]}"
    for url in urls:
        for attempt in range(attempts):
            try:
                content = bytearray()
                with HTTP.session.get(url, stream=True, timeout=(8, 20)) as response:
                    response.raise_for_status()
                    for chunk in response.iter_content(65536):
                        content.extend(chunk)
                        if len(content) > 5_000_000:
                            raise ValueError("Image exceeds 5 MB limit")
                picture = decode(bytes(content))
                return ({"item_id": item, "status": "ok", "url": url, "bytes": len(content),
                         "sha256": hashlib.sha256(content).hexdigest()}, picture)
            except Exception as exc:
                error = f"{type(exc).__name__}: {str(exc)[:160]}"
                if attempt + 1 < attempts:
                    time.sleep(1 + attempt)
    return {"item_id": item, "status": "failed", "errors": [error]}, None


def normalize(rows):
    return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-12)


def text_vectors(products, encoder, batch_size):
    """Normalised mean of the normalised chunk vectors of each product."""
    chunks, lengths = [], []
    for product in products:
        values = text_chunks({"text": catalog_text(product)})
        lengths.append(len(values))
        chunks.extend(values)
    encoded = np.asarray(encoder.encode(chunks, batch_size=batch_size, normalize_embeddings=True,
                                        convert_to_numpy=True, show_progress_bar=False), dtype=np.float32)
    ends = np.cumsum(lengths)
    return normalize(np.stack([encoded[end - length:end].mean(axis=0) for end, length in zip(ends, lengths)]))


def image_vectors(products, encoder, batch_size, workers, fetch=download, step=256, max_failed=1.0):
    """Zero vector and ``mask=False`` where no picture could be read; stops early if the network looks down."""
    vectors = np.zeros((len(products), IMAGE_DIMENSIONS), dtype=np.float32)
    mask = np.zeros(len(products), dtype=bool)
    records = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(products), step):
            results = list(pool.map(fetch, products[start:start + step]))
            records.extend(record for record, _ in results)
            positions = [start + index for index, (_, picture) in enumerate(results) if picture is not None]
            if positions:
                pictures = [picture for _, picture in results if picture is not None]
                encoded = encoder.encode(pictures, batch_size=batch_size, normalize_embeddings=True,
                                         convert_to_numpy=True, show_progress_bar=False)
                vectors[positions] = normalize(np.asarray(encoded, dtype=np.float32))
                mask[positions] = True
            del results
            done = len(records)
            failed = 1 - float(mask[:done].mean())
            if failed > max_failed:
                errors = next(r for r in reversed(records) if r["status"] != "ok").get("errors")
                raise RuntimeError(f"{failed:.0%} of the first {done} images of this shard failed; "
                                   f"check the network before freezing zeros. Last error: {errors}")
    return vectors, mask, records


def shard_name(index):
    return f"shard_{index:04d}"


def shard_done(work, index):
    return (work / f"{shard_name(index)}.npz").exists() and (work / f"{shard_name(index)}.json").exists()


def build_shard(work, index, products, encoders, args, fetch=download):
    text = text_vectors(products, encoders["text"], args.batch_size)
    image, mask, records = image_vectors(products, encoders["clip"], args.batch_size, args.workers, fetch,
                                         max_failed=args.max_failed)
    atomic_json(work / f"{shard_name(index)}.json", records)
    temporary = work / f"{shard_name(index)}.tmp.npz"
    np.savez(temporary, item_ids=np.asarray([p["parent_asin"] for p in products]), text=text, image=image, image_mask=mask)
    temporary.replace(work / f"{shard_name(index)}.npz")  # written last: its presence marks the shard complete


def finalize(work, output, products, shard_size, contract):
    items = [product["parent_asin"] for product in products]
    text = np.zeros((len(items), TEXT_DIMENSIONS), dtype=np.float32)
    image = np.zeros((len(items), IMAGE_DIMENSIONS), dtype=np.float32)
    mask = np.zeros(len(items), dtype=bool)
    records = []
    for index, start in enumerate(range(0, len(items), shard_size)):
        end = min(start + shard_size, len(items))
        with np.load(work / f"{shard_name(index)}.npz", allow_pickle=False) as stored:
            if list(stored["item_ids"]) != items[start:end]:
                raise ValueError(f"Shard {index} belongs to different items")
            text[start:end], image[start:end], mask[start:end] = stored["text"], stored["image"], stored["image_mask"]
        records.extend(json.loads((work / f"{shard_name(index)}.json").read_text(encoding="utf-8")))
    specs, hierarchy = make_hierarchy(products)
    if output.exists():
        raise FileExistsError("Feature output exists; use a new path")
    # Written beside the target and renamed when complete, so an interrupted run can simply be repeated.
    staging = output.with_name(output.name + ".partial")
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    np.savez_compressed(staging / "features.npz", item_ids=np.asarray(items), text=text, image=image, image_mask=mask)
    atomic_json(staging / "specs.json", specs)
    atomic_json(staging / "spec_hierarchy.json", hierarchy)
    atomic_json(staging / "image_sources.json", records)
    manifest = {**contract, "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "text_policy": "catalog_metadata_allowlist_no_reviews_no_ratings", "items": len(items),
                "items_with_images": int(mask.sum()), "text_dimensions": TEXT_DIMENSIONS,
                "image_dimensions": IMAGE_DIMENSIONS,
                "pooling": "normalized mean of normalized text chunks; one main-view product image per item",
                "limitations": ["Static catalog text/images, not time-versioned per interaction.",
                                "Images are catalog photos downloaded after the interactions took place.",
                                "Failed image downloads are zero vectors with image_mask=False."],
                "artifacts_sha256": {p.name: sha256(p) for p in sorted(staging.iterdir()) if p.is_file()}}
    atomic_json(staging / "manifest.json", manifest)
    staging.rename(output)
    return {"items": len(items), "images": int(mask.sum()), "features": str(output)}


def resolve_device(name):
    if name != "auto":
        return name
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--work", type=Path, default=ROOT / "artifacts/cache/group_feature_work_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/cache/group_features_v1")
    parser.add_argument("--encoder-manifest", type=Path, default=ROOT / "artifacts/runtime/catalog/dense_index/manifest.json")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--allow-download", action="store_true", help="fetch the pinned encoders from Hugging Face")
    parser.add_argument("--shard-size", type=int, default=4096)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument("--max-failed", type=float, default=0.2, help="stop if a larger share of a shard has no image")
    parser.add_argument("--max-shards", type=int, default=0, help="stop after this many new shards (timing test)")
    args = parser.parse_args()
    if min(args.shard_size, args.batch_size, args.workers) < 1 or args.max_shards < 0 or not 0 <= args.max_failed <= 1:
        parser.error("Invalid processing limits")
    if (args.output / "manifest.json").exists():
        raise FileExistsError("Features are frozen; use a new output path")
    channels = json.loads(args.encoder_manifest.read_text(encoding="utf-8"))["channels"]
    encoders_used = {key: {field: channels[key][field] for field in ("model", "revision")} for key in ("text", "clip")}
    device = resolve_device(args.device)
    contract = {"schema_version": 3, "split_manifest_sha256": sha256(args.split / "manifest.json"),
                "source_metadata_sha256": sha256(args.split / "products.jsonl"), "encoders": encoders_used,
                "source_sha256": {name: sha256(source_path(name)) for name in
                                  ("build_group_features.py", "build_connected_features.py", "catalog_schema.py",
                                   "dense_search.py")},
                "packages": {name: importlib.metadata.version(name) for name in
                             ("numpy", "torch", "sentence-transformers", "transformers", "Pillow")},
                "shard_size": args.shard_size, "device": device}
    args.work.mkdir(parents=True, exist_ok=True)
    path = args.work / "contract.json"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != contract:
            raise ValueError("Work folder belongs to another setup; use a new --work")
    else:
        atomic_json(path, contract)
    products = load_products(args.split)
    starts = list(range(0, len(products), args.shard_size))
    pending = [index for index in range(len(starts)) if not shard_done(args.work, index)]
    print(f"{len(products)} items, {len(starts)} shards, {len(pending)} to do on {device}", flush=True)
    if args.max_shards:
        pending = pending[:args.max_shards]
    if pending:
        encoders = {key: load_encoder(value["model"], revision=value["revision"], device=device,
                                      allow_download=args.allow_download) for key, value in encoders_used.items()}
        started = time.perf_counter()
        for done, index in enumerate(pending, 1):
            build_shard(args.work, index, products[starts[index]:starts[index] + args.shard_size], encoders, args)
            print(f"shard {index + 1}/{len(starts)} done, {done}/{len(pending)} this run, "
                  f"{(time.perf_counter() - started) / 60:.1f} min", flush=True)
    if all(shard_done(args.work, index) for index in range(len(starts))):
        print(json.dumps(finalize(args.work, args.output, products, args.shard_size, contract), indent=2), flush=True)
    else:
        print("Not all shards are done; run the same command again to continue.", flush=True)


if __name__ == "__main__":
    main()

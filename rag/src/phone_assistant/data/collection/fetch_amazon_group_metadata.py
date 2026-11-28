"""Download Amazon Reviews 2023 item metadata for the product-group study (phones, laptops, headphones).

Only the metadata is fetched; the 5-core rating files are already local.  Each file is resumed after a network error,
checked against the size the server reports, and recorded with its SHA-256 in ``manifest.json``.  A manifest that no
longer matches the files is an error: a new snapshot goes to a new output folder.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from phone_assistant.data.collection.fetch_amazon_category_2023 import BASE_URL, SOURCE_PAGE, download, remote_size
from phone_assistant.recommendation.recsys_data import ROOT, sha256

CATEGORIES = ("Electronics", "Cell_Phones_and_Accessories")
MAX_ATTEMPTS = 40
WAIT_SECONDS = 15
OUTPUT = ROOT / "data/external/amazon_2023_groups_v1"


def fetch_with_retries(url, path, size):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            download(url, path, size)
            return
        except (requests.RequestException, ValueError, OSError) as error:
            if attempt == MAX_ATTEMPTS:
                raise
            print(f"attempt {attempt} failed ({str(error)[:160]}); resuming in {WAIT_SECONDS}s", flush=True)
            time.sleep(WAIT_SECONDS)


def fetch(output=OUTPUT, categories=CATEGORIES):
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "manifest.json"
    files = {}
    for category in categories:
        name = f"meta_{category}.jsonl"
        url = f"{BASE_URL}/raw/meta_categories/{name}"
        size = remote_size(url)
        path = output / name
        if not path.exists():
            print(f"downloading {name}: {size / 1024 ** 3:.2f} GiB", flush=True)
            fetch_with_retries(url, path, size)
        if path.stat().st_size != size:
            raise ValueError(f"{name} has {path.stat().st_size} bytes but the server reports {size}")
        files[name] = {"url": url, "bytes": size, "sha256": sha256(path)}
        print(f"verified {name}", flush=True)
    if manifest_path.exists():
        if json.loads(manifest_path.read_text(encoding="utf-8"))["files"] != files:
            raise ValueError("Files no longer match the recorded manifest; use a new output folder")
    else:
        manifest = {"dataset": "McAuley-Lab/Amazon-Reviews-2023 item metadata", "source_page": SOURCE_PAGE,
                    "files": files, "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                    "source_sha256": sha256(Path(__file__)),
                    "limitations": ["Public research dataset; check its terms before redistribution.",
                                    "Size is verified against the server; no content audit is performed here."]}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--categories", nargs="+", default=list(CATEGORIES))
    args = parser.parse_args()
    print(json.dumps(fetch(args.output, args.categories), indent=2))


if __name__ == "__main__":
    main()

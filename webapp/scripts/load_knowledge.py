"""Upload the guide documents in docs/knowledge to the assistant of a local TechMarket, as the admin.

A document whose title is already there is left alone; --replace deletes it and uploads the file again.
"""

import argparse
import json
import os
from pathlib import Path
import sys

from seed_demo_listings import DEFAULT_BASE_URL, DemoApi, local_base_url

DOCUMENTS = Path(__file__).resolve().parent.parent / "docs" / "knowledge"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--email", default=os.environ.get("ADMIN_EMAIL", "admin@techmarket.local"))
    parser.add_argument("--password", default=os.environ.get("ADMIN_PASSWORD", "Admin@12345"))
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    admin = DemoApi(args.base_url, args.email, args.password)
    # titles are unique regardless of case
    existing = {item["title"].casefold(): item["id"] for item in admin.request("/admin/knowledge")}
    for path in sorted(DOCUMENTS.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        title = content.splitlines()[0].removeprefix("# ").strip()
        if title.casefold() in existing:
            if not args.replace:
                print(f"Đã có: {title}")
                continue
            try:
                admin.request(f"/admin/knowledge/{existing[title.casefold()]}", method="DELETE")
            except json.JSONDecodeError:
                pass  # 204 has no body
        saved = admin.request("/admin/knowledge", {"title": title, "fileName": path.name, "content": content})
        print(f"Đã thêm: {title}" + ("" if saved["indexedAt"] else " (chưa lập chỉ mục)"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

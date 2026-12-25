"""Put the English titles and colours of the Amazon demo posts (seed_demo_listings.py) into Vietnamese.

With --descriptions, also replace their description (only the line saying the post was made from Amazon data)
by a short seller-style text written from the post's title, condition and specs.

The translations are in demo_titles_vi.json, keyed by the English title. Runs as the account that posted them,
through the public API, so the search index and the AI service see the change like any edit. A post whose
title is not in the file is left alone, so running again does nothing.
"""

import argparse
import json
from pathlib import Path
import random
import re
import sys

from enrich_demo_specs import my_posts, update_body
import seed_demo_listings
from seed_demo_listings import (DEFAULT_BASE_URL, DEFAULT_EMAIL, DEFAULT_PASSWORD, DESCRIPTION_PREFIX, DemoApi,
                                local_base_url)

TRANSLATIONS = Path(__file__).with_name("demo_titles_vi.json")
# editing is limited to 60 posts an hour per account; keep waiting instead of giving up after five minutes
seed_demo_listings.RATE_LIMIT_RETRIES = 90
STATE_TEXT = {
    "NEW": ["Hàng mới, chưa qua sử dụng.", "Máy mới nguyên, mua về chưa dùng tới."],
    "LIKE_NEW": ["Máy như mới, không trầy xước.", "Ngoại hình đẹp như mới, dùng rất giữ gìn."],
    "GOOD": ["Máy đẹp, hoạt động ổn định, có vài vết dùng nhẹ.", "Máy dùng tốt, đầy đủ chức năng, ngoại hình còn đẹp."],
    "FAIR": ["Máy có vài vết xước theo thời gian, chức năng vẫn ổn.", "Ngoại hình có trầy nhẹ, dùng bình thường."],
    "POOR": ["Máy có nhiều vết sử dụng, chức năng vẫn hoạt động.", "Ngoại hình xấu, bán giá rẻ cho ai cần dùng tạm."],
}
OPENING = ["Cần bán {t}.", "Thanh lý {t}.", "Pass lại {t}.", "Dư dùng nên bán {t}."]
CLOSING = ["Ưu tiên giao dịch trực tiếp, có ship COD.", "Giá có thương lượng nhẹ.", "Bao test 7 ngày cho bạn yên tâm.",
           "Ai cần inbox mình nhé.", "Xem máy thoải mái trước khi mua."]


def describe(post, title):
    """A short seller-style description from what the post already says."""
    rng = random.Random(post["id"])
    specs = post.get("specs") or {}
    headphone = post["category"]["slug"] == "tai-nghe"
    first = title.split(" ", 1)[0]
    named = title[:1].lower() + title[1:] if first in {"Tai", "Laptop", "Điện"} else title
    state = rng.choice(STATE_TEXT[post["condition"]])
    if headphone:
        state = state.replace("Máy", "Tai nghe").replace("máy", "tai nghe")
    parts = [rng.choice(OPENING).format(t=named), state]
    if "tân trang" in title:
        parts.append("Hàng tân trang, đã được kiểm tra kỹ trước khi bán.")
    details = []
    if specs.get("ramGb"):
        details.append(f"RAM {specs['ramGb']}GB")
    if specs.get("storageGb"):
        size = specs["storageGb"]
        details.append(f"bộ nhớ {size // 1024}TB" if size >= 1024 and size % 1024 == 0 else f"bộ nhớ {size}GB")
    if specs.get("screenInch"):
        details.append(f"màn {specs['screenInch']:g} inch")
    if specs.get("color"):
        details.append(f"màu {specs['color'].lower()}")
    if specs.get("connectivity"):
        details.append("kết nối không dây" if specs["connectivity"] == "wireless" else "tai nghe có dây")
    if specs.get("noiseCancelling") is True:
        details.append("có chống ồn")
    if details:
        parts.append("Thông tin: " + ", ".join(details) + ".")
    closing = rng.choice(CLOSING)
    parts.append(closing.replace("Xem máy", "Xem hàng") if headphone else closing)
    return " ".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--descriptions", action="store_true", help="Viết lại mô tả thay cho dòng nguồn Amazon")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    data = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))
    titles, colours = data["titles"], data["colors"]
    client = DemoApi(args.base_url, args.email, args.password)
    changed = 0
    vietnamese = set(titles.values())
    for item in list(my_posts(client)):
        if item["title"] not in titles and not (args.descriptions and item["title"] in vietnamese):
            continue
        post = client.request(f"/posts/{item['id']}")
        if not (post.get("description") or "").startswith(DESCRIPTION_PREFIX):
            continue
        specs = dict(post["specs"])
        colour = specs.get("color")
        if colour in colours:
            if colours[colour] is None:
                del specs["color"]  # not a colour at all, e.g. "16GB RAM | 512GB SSD"
            else:
                specs["color"] = colours[colour]
        if post["category"]["slug"] == "tai-nghe":
            # the Amazon data marks some wired earphones as wireless; the title says which it is
            if "có dây" in titles.get(item["title"], item["title"]) and "Bluetooth" not in titles.get(item["title"], ""):
                specs["connectivity"] = "wired"
        inch = re.search(r"(\d{1,2}(?:\.\d)?) inch", titles.get(item["title"], item["title"]))
        if inch and post["category"]["slug"] != "tai-nghe":
            specs["screenInch"] = float(inch[1])  # the title's screen size wins over the Amazon field
        post = {**post, "specs": specs}
        body = update_body(post, specs)
        body["title"] = titles.get(item["title"], item["title"])
        if args.descriptions:
            body["description"] = describe(post, body["title"])
        if post.get("group"):
            body["visibility"] = None  # a group post keeps the group's visibility
        changed += 1
        print(f"#{post['id']}: {body['title']}" + (f" | màu: {specs.get('color')}" if colour else ""))
        if args.descriptions:
            print(f"    {body['description']}")
        if not args.dry_run:
            client.request(f"/posts/{post['id']}", body, method="PUT")
    print(f"{'Sẽ sửa' if args.dry_run else 'Đã sửa'} {changed} bài.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"Không thể dịch tiêu đề: {exc}")

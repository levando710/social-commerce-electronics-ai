"""Link demo posts that have no product model to one, now that the catalog lists many more models.

For every demo account, reads its posts; a phone, laptop or headphone post without a model gets the model of its
brand and category whose name its title contains (the longest such name, so "iPhone 13 Pro Max" beats
"iPhone 13"). A name that is only a number or starts with one ("10", "8.3 5G") must follow the brand's name, so a
"10GB" in a title is not read as the realme 10. Nothing else in the post changes. Run with --dry-run first.
"""

import argparse
from collections import Counter
import re
import sys
from urllib.error import HTTPError, URLError

from enrich_demo_specs import my_posts, update_body
from refresh_demo_photos import DEMO_USERS
import seed_demo_listings
from seed_demo_listings import DEFAULT_BASE_URL, DEFAULT_PASSWORD, DemoApi, local_base_url
from seed_chotot_listings import MODEL_VARIANTS, unaccent

seed_demo_listings.REQUEST_TIMEOUT_SECONDS = 60
seed_demo_listings.RATE_LIMIT_RETRIES = 90  # post-update is 60 an hour per account: wait instead of skipping
CATEGORIES = {"dien-thoai", "laptop", "tai-nghe"}
# How sellers shorten names in titles, written out the way the catalog spells them.
SPELLINGS = [(r"\bpromax\b", "pro max"), (r"\bip\s*(?=\d)", "iphone "), (r"\bss\b", "samsung"),
             (r"\bmacbook\s*air\b", "macbook air"), (r"\bmba\b", "macbook air"), (r"\bmbp\b", "macbook pro"),
             (r"\b(?:gen|the he)\s*(?=\d)", "")]  # "AirPods Pro Gen 2" is the AirPods Pro 2


def words(text):
    text = unaccent(text).replace("+", " plus ")  # "Buds+" is not just any Galaxy Buds
    for pattern, spelled in SPELLINGS:
        text = re.sub(pattern, spelled, text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    # "Buds 3" and "Buds3", "S23" and "S 23" are written both ways: split letters from digits everywhere
    text = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", text)
    return " " + " ".join(text.split()) + " "


def keys_for(name, brand):
    key = words(name).strip()
    if key[0].isdigit():
        return [f"{words(brand).strip()} {key}"]
    keys = [key]
    if key.startswith("galaxy "):  # "Samsung S23 Ultra" is the Galaxy S23 Ultra
        keys.append(key.removeprefix("galaxy "))
    return keys


def find_model(title, brand, models):
    text = words(title)
    best = None
    for model in models:
        for key in keys_for(model["name"], brand):
            for m in re.finditer(rf" {re.escape(key)} ", text):
                if text[m.end():].split(" ", 1)[0] in MODEL_VARIANTS:
                    continue  # "iPhone 13" in "iPhone 13 Pro" is not the iPhone 13
                if best is None or len(key) > best[0]:
                    best = (len(key), model)
    return best[1] if best else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    catalog = {}

    def models(client, brand_id, category_id):
        if (brand_id, category_id) not in catalog:
            catalog[brand_id, category_id] = client.request(f"/models?brandId={brand_id}&categoryId={category_id}")
        return catalog[brand_id, category_id]

    totals, found = Counter(), Counter()
    for user in DEMO_USERS:
        try:
            client = DemoApi(args.base_url, f"{user}@demo.local", args.password)
        except HTTPError as exc:
            print(f"Bỏ qua {user}: không đăng nhập được ({exc.code}).", file=sys.stderr)
            continue
        linked = 0
        try:
            for item in list(my_posts(client)):
                post = client.request(f"/posts/{item['id']}")
                if post["category"]["slug"] not in CATEGORIES or post.get("model"):
                    continue
                totals["chưa có model"] += 1
                model = find_model(post["title"], post["brand"]["name"],
                                   models(client, post["brand"]["id"], post["category"]["id"]))
                if not model:
                    continue
                found[post["category"]["slug"]] += 1
                if args.dry_run:
                    if True:
                        print(f"  #{post['id']} {post['title'][:70]!r} → {post['brand']['name']} {model['name']}")
                    continue
                body = update_body(post, post["specs"])
                body["modelId"] = model["id"]
                client.request(f"/posts/{post['id']}", body, method="PUT")
                linked += 1
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            print(f"Lỗi với {user}: {exc}. Chạy lại để làm tiếp.", file=sys.stderr)
        if not args.dry_run:
            print(f"{user}: gắn model cho {linked} bài")
    print(f"Bài chưa có model: {totals['chưa có model']}; tìm được model: {sum(found.values())} {dict(found)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()

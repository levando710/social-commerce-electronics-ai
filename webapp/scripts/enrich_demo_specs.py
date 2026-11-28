"""Add the specs a demo listing's title states (CPU, graphics, OS...) to the Amazon-based demo posts.

Only posts seeded by seed_demo_listings.py are touched, only missing keys are added, and nothing is guessed:
a value is written when the title names exactly one candidate. Runs against the local server only.

    python scripts/enrich_demo_specs.py --email an.nguyen@demo.local --email binh.tran@demo.local [--dry-run]
"""
import argparse
import re
import sys

from seed_demo_listings import (DEFAULT_BASE_URL, DEFAULT_PASSWORD, DESCRIPTION_PREFIX, DemoApi, POST_PAGE_SIZE,
                                local_base_url)


def one(pattern, title):
    """The only distinct match of the pattern, or None when there is none or several disagree."""
    found = {re.sub(r"\s+", " ", match.group(0)).strip(" ,-") for match in re.finditer(pattern, title, re.I)}
    return found.pop() if len({value.casefold() for value in found}) == 1 else None


def first_of(patterns, title):
    return next((value for pattern in patterns if (value := one(pattern, title))), None)


def listed(pairs, title):
    return [label for label, pattern in pairs if re.search(pattern, title, re.I)]


LAPTOP_CPU = (
    r"\b(?:(?:intel )?core )?i[3579][- ]?\d{4,5}[a-z]{0,2}\d?\b",
    r"\b(?:amd )?ryzen ?[3579](?:[- ]?\d{4}[a-z]{0,2})?\b",
    r"\b(?:intel )?(?:celeron|pentium)(?: [a-z]?\d{4}[a-z]?)?\b",
    r"\bapple m[123](?: pro| max)?\b",
    r"\b(?:intel )?core 2 duo\b",
    r"\b(?:intel )?core i[3579]\b",
)
GPU = (
    r"\b(?:nvidia )?(?:geforce )?(?:gtx|rtx|mx) ?\d{3,4}(?: ?ti)?\b",
    r"\b(?:amd )?radeon(?: (?:rx|vega|r\d)(?: ?\d{1,4}[a-z]?)?)?\b",
    r"\b(?:intel )?(?:iris xe|uhd graphics(?: \d{3})?|hd graphics(?: \d{3,4})?)\b",
)
LAPTOP_OS = (
    r"\bwindows ?(?:11|10|8\.1|8|7|xp)(?: (?:pro|home|professional))?\b",
    r"\bwin ?(?:11|10|8|7)(?: pro| home)?\b",
    r"\bchrome ?os\b",
    r"\bmac ?os(?: x)?\b",
)
PHONE_CPU = (r"\bsnapdragon ?\d{3,4}(?: gen ?\d)?\b", r"\bsnapdragon 8 gen ?\d\b", r"\ba1\d bionic\b",
             r"\bexynos ?\d{3,4}\b", r"\bdimensity ?\d{3,4}\b", r"\bhelio [a-z]\d{2}\b")
RESOLUTION = (r"\b\d{3,4} ?[x×] ?\d{3,4}\b", r"\b(?:4k(?: uhd)?|uhd\+?|qhd\+?|fhd\+?|full hd\+?|hd\+|retina)(?!\w)")


def extra_specs(title, group):
    specs = {}
    if group in ("laptop", "dien-thoai"):
        specs["resolution"] = first_of(RESOLUTION, title)
        if (rates := one(r"\b(?:60|90|120|144|165|240|360) ?hz\b", title)):
            specs["refreshRateHz"] = int(re.match(r"\d+", rates)[0])
    if group == "laptop":
        specs["cpu"] = first_of(LAPTOP_CPU, title)
        specs["gpu"] = first_of(GPU, title)
        specs["os"] = first_of(LAPTOP_OS, title) or ("ChromeOS" if re.search(r"\bchromebook\b", title, re.I) else None)
        specs["storageType"] = " + ".join(listed(
            (("SSD", r"\bssd\b"), ("HDD", r"\bhdd\b"), ("eMMC", r"\bemmc\b")), title))
        specs["ports"] = ", ".join(listed(
            (("USB-C", r"\busb[- ]?(?:type[- ]?)?c\b"), ("USB 3.0", r"\busb ?3\.\d\b"), ("HDMI", r"\bhdmi\b"),
             ("LAN", r"\bethernet\b")), title))
    elif group == "dien-thoai":
        specs["cpu"] = first_of(PHONE_CPU, title)
        specs["os"] = first_of((r"\bandroid(?: \d{1,2}(?:\.\d)?(?!\w))?", r"\bios ?\d{1,2}\b"), title)
        cameras = list(dict.fromkeys(f"{size}MP" for size in re.findall(r"\b(\d{1,3}(?:\.\d)?) ?mp\b", title, re.I)))
        specs["camera"] = " + ".join(cameras)
        if (battery := one(r"\b\d{4,5} ?mah\b", title)):
            specs["batteryMah"] = int(re.match(r"\d+", battery)[0])
    elif group == "tai-nghe":
        styles = listed((("Chụp tai", r"\bover[- ](?:the[- ])?ear\b"), ("Đặt trên tai", r"\bon[- ]ear\b"),
                         ("Nhét tai", r"\bin[- ]ear\b|\bearbuds?\b|\bearphones?\b"), ("Đeo cổ", r"\bneckband\b")), title)
        specs["style"] = styles[0] if len(styles) == 1 else None
        hours = re.findall(r"\b(\d{1,3}) ?(?:h|hrs?|hours?)\b(?: of)? (?:play ?time|playback|battery)", title, re.I)
        if len(set(hours)) == 1:
            specs["batteryHours"] = int(hours[0])
        if re.search(r"\bmic(?:rophone)?\b", title, re.I) and not re.search(r"\b(?:no|without) mic", title, re.I):
            specs["microphone"] = "Có"
    return {key: value for key, value in specs.items() if value not in (None, "")}


def my_posts(client):
    page = 0
    while True:
        response = client.request(f"/users/me/posts?page={page}&size={POST_PAGE_SIZE}")
        yield from response["items"]
        page += 1
        if page >= response["totalPages"]:
            return


def update_body(post, specs):
    return {
        "title": post["title"], "description": post["description"], "price": post["price"],
        "condition": post["condition"], "conditionPercent": post.get("conditionPercent"),
        "categoryId": post["category"]["id"], "brandId": post["brand"]["id"],
        "modelId": (post.get("model") or {}).get("id"), "location": post.get("location"),
        "accessories": post.get("accessories"), "visibility": post["visibility"], "specs": specs,
        "imageUrls": [image["url"] for image in post["images"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--email", action="append", required=True)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    changed = checked = 0
    for email in args.email:
        client = DemoApi(args.base_url, email, args.password)
        for item in list(my_posts(client)):
            post = client.request(f"/posts/{item['id']}")
            if not (post.get("description") or "").startswith(DESCRIPTION_PREFIX) or post.get("group"):
                continue
            checked += 1
            found = extra_specs(post["title"], post["category"]["slug"])
            added = {key: value for key, value in found.items() if post["specs"].get(key) in (None, "")}
            if not added:
                continue
            changed += 1
            print(f"#{post['id']} {post['category']['slug']}: {added}")
            if not args.dry_run:
                client.request(f"/posts/{post['id']}", update_body(post, {**post["specs"], **added}), method="PUT")
    print(f"{'Sẽ sửa' if args.dry_run else 'Đã sửa'} {changed}/{checked} bài minh hoạ.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"Không thể bổ sung thông số: {exc}")

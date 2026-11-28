"""Seed local TechMarket demo listings from Amazon Reviews 2023 metadata."""

import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from email.utils import parsedate_to_datetime
import gzip
import json
import random
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import uuid4


API_PREFIX = "/api/v1"
DEFAULT_BASE_URL = "http://localhost:8080"
DEFAULT_EMAIL = "an.nguyen@demo.local"
DEFAULT_PASSWORD = "Password1"
DEFAULT_PER_GROUP = 25
DEFAULT_SEED = 2023
DEFAULT_VND_RATE = Decimal("25000")
PRICE_STEP = Decimal("10000")
GB_PER_TB = 1024  # Keep storage comparable to the AI service's query parser.
MAX_PHONE_RAM_GB = 24  # a larger "RAM" on a phone is the storage size written in the wrong field
MAX_POST_PRICE = Decimal("10000000000")
MAX_TITLE_UTF16_UNITS = 200
POST_PAGE_SIZE = 50
REQUEST_TIMEOUT_SECONDS = 20
MAX_IMAGE_BYTES = 5 * 1024 * 1024
RATE_LIMIT_RETRIES = 5
DEFAULT_RETRY_SECONDS = 60
AMAZON_IMAGE_HOST = "m.media-amazon.com"
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
DESCRIPTION_PREFIX = "Bài đăng minh hoạ tạo từ dữ liệu công khai Amazon Reviews 2023 (không phải bài bán thật)."
PRODUCT_CATEGORIES = {
    "dien-thoai": {"cell phones", "unlocked cell phones", "carrier cell phones", "smartphones"},
    "laptop": {"laptops", "traditional laptops", "2 in 1 laptops", "2 in 1 laptop computers", "gaming laptops"},
    "tai-nghe": {"headphones", "headphones & earbuds", "over-ear headphones", "on-ear headphones",
                 "in-ear headphones", "earbud headphones", "earbuds"},
}
ACCESSORY_CATEGORY = re.compile(
    r"\b(accessories|replacements?|cases|covers|chargers|cables|adapters|stands|earpads|ear pads|ear tips)\b"
)
PRODUCT_DEPARTMENTS = {"cell phones & accessories", "computers & accessories", "headphones, earbuds & accessories"}
# These are the brands available from Flyway on an unmodified local database.
DEFAULT_BRANDS = {name.casefold(): name for name in ("Apple", "Samsung", "Xiaomi", "OPPO", "Dell", "HP", "Lenovo", "ASUS")}
MEMORY_PATTERNS = {
    "ramGb": r"\b(\d+(?:\.\d+)?)\s*(GB|TB)\s*(?:of\s+)?(?:RAM|(?:LP)?DDR\d*\b)",
    "storageGb": r"\b(\d+(?:\.\d+)?)\s*(GB|TB)\s*(?:of\s+)?(?:storage|SSD|HDD|eMMC|UFS)\b",
}
DETAIL_MEMORY_KEYS = {
    "ramGb": {"ram", "ram memory installed size", "computer memory size", "installed ram memory size"},
    "storageGb": {"hard drive", "hard disk size", "digital storage capacity", "memory storage capacity",
                  "storage capacity", "solid state drive capacity"},
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


HTTP = build_opener(ProxyHandler({}), NoRedirect())


@dataclass(frozen=True)
class Listing:
    title: str
    price: int
    brand: str
    specs: dict
    images: tuple


def local_base_url(value):
    try:
        url = urlsplit(value)
        valid = (url.scheme in {"http", "https"} and url.hostname in {"localhost", "127.0.0.1"}
                 and url.username is None and url.password is None and url.path in {"", "/"}
                 and not url.query and not url.fragment)
        if valid:
            return f"{url.scheme}://{url.hostname}" + (f":{url.port}" if url.port is not None else "")
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("--base-url chỉ chấp nhận http(s)://localhost hoặc 127.0.0.1.")


def image_allowed(value):
    if not isinstance(value, str):
        return False
    try:
        url = urlsplit(value)
        return url.scheme == "https" and url.netloc.lower() == AMAZON_IMAGE_HOST and bool(url.path.strip("/"))
    except ValueError:
        return False


def retry_delay(header):
    if header:
        try:
            return max(0, int(header))
        except ValueError:
            try:
                return max(0, parsedate_to_datetime(header).timestamp() - time.time())
            except (TypeError, ValueError, OverflowError):
                pass
    return DEFAULT_RETRY_SECONDS


def open_request(request):
    for attempt in range(RATE_LIMIT_RETRIES + 1):
        try:
            return HTTP.open(request, timeout=REQUEST_TIMEOUT_SECONDS)
        except HTTPError as exc:
            if exc.code != 429 or attempt == RATE_LIMIT_RETRIES:
                raise
            delay = retry_delay(exc.headers.get("Retry-After"))
            exc.close()
            print(f"Máy chủ giới hạn tần suất. Chờ {delay:.0f} giây.", file=sys.stderr)
            time.sleep(delay)


def api(base, path, payload=None, token=None, content_type="application/json", method=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if payload is not None:
        headers["Content-Type"] = content_type
        if content_type == "application/json":
            payload = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    with open_request(Request(base + API_PREFIX + path, payload, headers, method=method)) as response:
        return json.load(response)["data"]


class DemoApi:
    def __init__(self, base, email, password):
        self.base = base
        self.tokens = api(base, "/auth/login", {"email": email, "password": password})

    def request(self, path, payload=None, content_type="application/json", method=None):
        try:
            return api(self.base, path, payload, self.tokens["accessToken"], content_type, method)
        except HTTPError as exc:
            if exc.code != 401:
                raise
            with exc:
                error = json.load(exc)
            if error.get("error", {}).get("code") != "TOKEN_EXPIRED":
                raise
        self.tokens = api(self.base, "/auth/refresh", {"refreshToken": self.tokens["refreshToken"]})
        return api(self.base, path, payload, self.tokens["accessToken"], content_type, method)


def group_for(categories):
    if not isinstance(categories, list):
        return None
    path = [value.strip().casefold() for value in categories if isinstance(value, str) and value.strip()]
    if not path or any(ACCESSORY_CATEGORY.search(part) for part in path if part not in PRODUCT_DEPARTMENTS):
        return None
    return next((group for group, names in PRODUCT_CATEGORIES.items() if path[-1] in names), None)


def vnd_price(value, rate):
    try:
        dollars = Decimal(str(value))
        if not dollars.is_finite() or dollars <= 0:
            return None
        price = (dollars * rate / PRICE_STEP).to_integral_value(rounding=ROUND_HALF_UP) * PRICE_STEP
        return int(price) if PRICE_STEP <= price <= MAX_POST_PRICE else None
    except (InvalidOperation, ValueError):
        return None


def strings(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [part for part in value if isinstance(part, str)]
    return []


def read_specs(row, details, group):
    text = "\n".join(strings(row.get("title")) + strings(row.get("features")) + strings(row.get("description")))
    specs = {}
    colour = details.get("color")
    if isinstance(colour, str) and 0 < len(colour.strip()) <= 30:
        specs["color"] = colour.strip()
    if group == "tai-nghe":
        connection = str(details.get("connectivity technology", details.get("connectivity", "")))
        for evidence in (connection, text):
            wired = re.search(r"\bwired\b", evidence, re.I)
            wireless = re.search(r"\b(wireless|bluetooth)\b", evidence, re.I)
            if wired or wireless:
                if not (wired and wireless):
                    specs["connectivity"] = "wired" if wired else "wireless"
                break
        control = str(details.get("noise control", details.get("noise cancelling", "")))
        negative = re.search(r"\b(?:no|without|non[- ])\s*(?:active )?noise cancel(?:l)?(?:ing|ation)\b", text, re.I)
        positive = re.search(r"\bactive noise cancel(?:l)?(?:ing|ation)\b", text, re.I)
        if control.casefold() in {"none", "no", "false", "no noise cancellation"} or negative:
            specs["noiseCancelling"] = False
        elif control.casefold() in {"active noise cancellation", "noise cancellation", "yes", "true"} or positive:
            specs["noiseCancelling"] = True
        return specs

    for key, pattern in MEMORY_PATTERNS.items():
        matches = re.findall(pattern, text, re.I)
        for field in DETAIL_MEMORY_KEYS[key] & details.keys():
            matches.extend(re.findall(r"\b(\d+(?:\.\d+)?)\s*(GB|TB)\b", str(details[field]), re.I))
        amounts = {Decimal(amount) * (GB_PER_TB if unit.upper() == "TB" else 1) for amount, unit in matches}
        if len(amounts) == 1:
            amount = amounts.pop()
            if 0 < amount <= sys.maxsize and amount == amount.to_integral_value():
                specs[key] = int(amount)

    if group == "dien-thoai" and specs.get("ramGb", 0) > MAX_PHONE_RAM_GB:
        del specs["ramGb"]

    screens = re.findall(r'\b(\d+(?:\.\d+)?)\s*(?:-?inch(?:es)?\b|")\s*(?:screen|display)\b', text, re.I)
    for key in ("screen size", "standing screen display size", "display size"):
        screens.extend(re.findall(r'\b(\d+(?:\.\d+)?)\s*(?:inches?\b|")', str(details.get(key, "")), re.I))
    sizes = {float(size) for size in screens}
    if len(sizes) == 1:
        size = sizes.pop()
        if 0 < size < float("inf"):
            specs["screenInch"] = size
    return specs


def resolve_brand(row, details, brands):
    for value in (details.get("brand"), details.get("manufacturer"), row.get("store"), row["title"]):
        if not isinstance(value, str):
            continue
        normalized = re.sub(r"^(?:visit the\s+)", "", value.strip().casefold())
        for key in sorted(brands, key=len, reverse=True):
            if re.match(re.escape(key) + r"(?!\w)", normalized):
                return brands[key]
    return brands.get("khác") or brands.get("other")


def sample_listings(files, brands, rate, per_group, seed):
    rng = random.Random(seed)
    groups = {group: [] for group in PRODUCT_CATEGORIES}
    counts = dict.fromkeys(groups, 0)
    seen = set()
    for path in files:
        compressed = path.lower().endswith(".gz")
        opener = gzip.open if compressed else open
        with opener(path, "rt", encoding="utf-8") as rows:
            for line in rows:
                if not line.strip():
                    continue
                row = json.loads(line)
                group = group_for(row.get("categories"))
                title = row.get("title")
                if not group or not isinstance(title, str) or not title.strip():
                    continue
                title = title.strip().encode("utf-16-le")[:MAX_TITLE_UTF16_UNITS * 2].decode("utf-16-le", "ignore").rstrip()
                if title.casefold() in seen:
                    continue
                price = vnd_price(row.get("price"), rate)
                images = tuple(dict.fromkeys(
                    image[key] for image in (row.get("images") or []) if isinstance(image, dict)
                    for key in ("hi_res", "large") if image_allowed(image.get(key))
                ))
                if not price or not images:
                    continue
                details = {key.casefold(): value for key, value in (row.get("details") or {}).items()}
                brand = resolve_brand(row, details, brands)
                if brand is None:
                    continue
                seen.add(title.casefold())
                counts[group] += 1
                index = rng.randrange(counts[group]) if counts[group] > per_group else len(groups[group])
                if index < per_group:
                    listing = Listing(title, price, brand, read_specs(row, details, group), images)
                    if index == len(groups[group]):
                        groups[group].append(listing)
                    else:
                        groups[group][index] = listing
    return groups


def upload_photo(client, urls):
    for url in urls:
        try:
            with open_request(Request(url)) as response:
                mime = response.headers.get_content_type()
                if mime not in IMAGE_TYPES:
                    continue
                image = response.read(MAX_IMAGE_BYTES + 1)
                if not image or len(image) > MAX_IMAGE_BYTES:
                    continue
        except (URLError, TimeoutError):
            continue
        boundary = uuid4().hex
        head = (f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\nPOST\r\n'
                f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="product.{IMAGE_TYPES[mime]}"\r\n'
                f'Content-Type: {mime}\r\n\r\n')
        payload = head.encode("ascii") + image + f"\r\n--{boundary}--\r\n".encode("ascii")
        return client.request("/uploads/images", payload, f"multipart/form-data; boundary={boundary}")[0]["url"]
    return None


def posted_titles(client):
    titles = set()
    page = 0
    while True:
        response = client.request(f"/users/me/posts?page={page}&size={POST_PAGE_SIZE}")
        titles.update(item["title"].strip().casefold() for item in response["items"])
        page += 1
        if page >= response["totalPages"]:
            return titles


def category_ids(nodes):
    for node in nodes:
        yield node["slug"], node["id"]
        yield from category_ids(node.get("children") or [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", nargs="+", required=True, help="Tệp metadata JSONL hoặc JSONL.GZ")
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--per-group", type=int, default=DEFAULT_PER_GROUP)
    parser.add_argument("--vnd-rate", type=Decimal, default=DEFAULT_VND_RATE)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.per_group <= 0 or not args.vnd_rate.is_finite() or args.vnd_rate <= 0:
        parser.error("--per-group và --vnd-rate phải lớn hơn 0.")

    brands = DEFAULT_BRANDS
    if not args.dry_run:
        client = DemoApi(args.base_url, args.email, args.password)
        categories = dict(category_ids(client.request("/categories")))
        missing = PRODUCT_CATEGORIES.keys() - categories.keys()
        if missing:
            parser.error(f"Thiếu danh mục trong TechMarket: {', '.join(sorted(missing))}.")
        catalog = client.request("/brands")
        brands = {brand["name"].casefold(): brand["name"] for brand in catalog}
        brand_ids = {brand["name"]: brand["id"] for brand in catalog}
        existing = posted_titles(client)

    groups = sample_listings(args.metadata, brands, args.vnd_rate, args.per_group, args.seed)
    for group, listings in groups.items():
        if len(listings) < args.per_group:
            print(f"{group}: chỉ tìm thấy {len(listings)}/{args.per_group} mục phù hợp.", file=sys.stderr)
        for listing in listings:
            if args.dry_run:
                print(f"{group} | {listing.price:,} VND | {listing.brand} | {listing.title} | "
                      f"{json.dumps(listing.specs, ensure_ascii=False)} | {listing.images[0]}")
                continue
            title_key = listing.title.casefold()
            if title_key in existing:
                print(f"Đã có: {listing.title}")
                continue
            photo = upload_photo(client, listing.images)
            if photo is None:
                print(f"Bỏ qua vì không tải được ảnh: {listing.title}", file=sys.stderr)
                continue
            client.request("/posts", {
                "title": listing.title, "description": DESCRIPTION_PREFIX, "price": listing.price,
                "condition": "LIKE_NEW" if re.search(r"\b(renewed|refurbished|used|open box)\b", listing.title, re.I)
                else "NEW", "visibility": "PUBLIC", "categoryId": categories[group],
                "brandId": brand_ids[listing.brand], "specs": listing.specs, "imageUrls": [photo],
            })
            existing.add(title_key)
            print(f"Đã đăng: {listing.title}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"Không thể tạo bài đăng minh hoạ: {exc}")

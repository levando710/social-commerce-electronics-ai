"""Seed local TechMarket demo listings from public Chợ Tốt ads (phones, laptops, headphones).

Two steps, so the cleaned data can be read before anything is posted:

  crawl  reads the public listing API of Chợ Tốt slowly, keeps ads that describe one product with one price,
         strips everything about the seller (names, phone numbers, addresses, shop pages) and writes JSON.
  post   posts that JSON through the TechMarket API, spread over the demo accounts and, where a topic fits,
         into the demo groups. Posted ads are remembered, so running again only posts what is left.

The ads and their photos belong to their sellers: use the result only as demo data on your own machine.
"""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import re
import sys
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4

from refresh_demo_photos import DEMO_USERS
import seed_demo_listings
from seed_demo_listings import DEFAULT_BASE_URL, DEFAULT_PASSWORD, DemoApi, api, local_base_url

CACHE = Path(__file__).with_name(".cache")
DEFAULT_OUT = CACHE / "chotot_listings.json"
STATE = CACHE / "chotot_posted.json"
LISTING_API = "https://gateway.chotot.com/v1/public/ad-listing"
IMAGE_HOST = "cdn.chotot.com"
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json"}
PAGE_SIZE = 50
PAGE_PAUSE_SECONDS = 1.5
MAX_IMAGES = 4
MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
CATEGORIES = {
    "dien-thoai": {"query": {"cg": 5010}, "price": (800_000, 60_000_000)},
    "laptop": {"query": {"cg": 5030}, "price": (2_000_000, 90_000_000)},
    # headphones sit inside "Tivi, Âm thanh"; auvi_type 4 is its headphone kind
    "tai-nghe": {"query": {"cg": 5020, "auvi_type": 4}, "price": (150_000, 15_000_000)},
}
# Catalog brand -> words that name it in an ad title (unaccented, lower case).
BRAND_WORDS = {
    "Apple": ["iphone", "macbook", "airpods", "apple", "imac"],
    "Samsung": ["samsung", "galaxy"],
    "Xiaomi": ["xiaomi", "redmi", "poco"],
    "OPPO": ["oppo", "reno"],
    "vivo": ["vivo"],
    "realme": ["realme"],
    "OnePlus": ["oneplus"],
    "Google": ["pixel", "google"],
    "Huawei": ["huawei", "matebook", "freebuds"],
    "Nokia": ["nokia"],
    "Motorola": ["motorola", "moto"],
    "Sony": ["sony", "xperia"],
    "LG": ["lg"],
    "Dell": ["dell", "xps", "latitude", "inspiron", "vostro", "alienware", "precision"],
    "HP": ["hp", "elitebook", "probook", "pavilion", "envy", "omen", "victus", "spectre", "zbook"],
    "Lenovo": ["lenovo", "thinkpad", "ideapad", "legion", "thinkbook", "yoga"],
    "ASUS": ["asus", "rog", "tuf", "zenbook", "vivobook", "expertbook"],
    "Acer": ["acer", "nitro", "predator", "aspire", "swift"],
    "MSI": ["msi", "katana"],
    "Gigabyte": ["gigabyte", "aorus"],
    "Razer": ["razer"],
    "Microsoft": ["surface", "microsoft"],
    "Toshiba": ["toshiba", "dynabook"],
    "JBL": ["jbl"],
    "Bose": ["bose", "quietcomfort"],
    "Sennheiser": ["sennheiser"],
    "Anker": ["anker", "soundcore"],
    "Beats": ["beats"],
    "Skullcandy": ["skullcandy"],
    "Logitech": ["logitech"],
    "Philips": ["philips"],
}
# Words a model name may be followed by that make it another model ("iPhone 15" is not "iPhone 15 Pro").
MODEL_VARIANTS = {"pro", "max", "plus", "mini", "ultra", "lite", "fe", "promax", "air", "s", "e", "t", "neo"}
NOT_SALE = ["trả góp", "góp 0", "nợ xấu", "thu mua", "thu cũ", "lên đời", "cầm đồ", "icloud", "bán sỉ",
            "giá sỉ", "bán cho thợ", "bán xác", "xác máy", "linh kiện", "đủ màu", "nhiều màu", "nhiều mẫu",
            "đủ dung lượng", "cho thuê", "fake", "rep 1:1", "replica", "hàng nhái", "đài loan", "super copy",
            "mua 1 tặng", "tuyển", "đổi máy", "trao đổi", "cần mua", "hổ vằn", "1:1", "like auth", "auth ",
            "bản rep", "hàng rep", "loại 1", "sạc không dây"]
BROKEN = ["lỗi", "hư", "hỏng", "liệt", "sọc", "ám màn", "bể", "vỡ", "nứt", "treo logo", "mất vân tay",
          "mất face", "không lên", "ko lên"]
NOT_BROKEN = re.compile(r"\b(?:không|ko|k|chưa|0|hok|khong)\s+(?:có\s+)?(?:lỗi|hư|hỏng|bể|vỡ|nứt|sọc)\b")
PART_TITLE = {
    "dien-thoai": re.compile(r"^(?:ốp|sạc|cáp|củ sạc|màn hình|kính|miếng dán|dán|vỏ|main|bao da|pin\b)|"
                             r"\b(?:ipad|tablet|máy tính bảng|watch|đồng hồ|tai nghe|loa)\b"),
    "laptop": re.compile(r"^(?:sạc|pin|bàn phím|màn hình|ram|ổ cứng|ssd|main|balo|túi|loa|đế|chuột)|"
                         r"\b(?:phụ kiện|bàn phím rời|màn hình rời|case|pc)\b"),
    "tai-nghe": re.compile(r"\b(?:loa|dock|hộp sạc|case|ốp|đệm|nút tai|mút|1 bên|bên trái|bên phải|tai lẻ|lẻ|"
                           r"dây tai nghe|jack chuyển|adapter|bộ chuyển|micro|mic thu)\b"),
}
HEADPHONE_TITLE = re.compile(r"\b(?:tai nghe|airpods|buds|headphones?|headset|earbuds|earphones?|"
                             r"wh-?1000|wf-?1000|quietcomfort|momentum|soundcore)\b")
PRICE_TOKEN = re.compile(r"\b\d{1,3}(?:[.,]\d{3}){1,2}\s*(?:đ|vnđ|vnd|d)?(?!\d)|\b\d{1,3}(?:[.,]\d)?\s*(?:tr|triệu|k)\b")
PHONE_NUMBER = re.compile(r"(?:\+?84|0)[\s.\-]?\d{2,3}[\s.\-]?\d{3}[\s.\-]?\d{3,4}")
CONTACT_LINE = re.compile(
    r"zalo|facebook|\bfb\b|fanpage|tiktok|youtube|instagram|http|www\.|\.com|\.vn\b|địa chỉ|đ/c|\bdc\s*:|số nhà|"
    r"hẻm|ngõ|ngách|đường|phường|quận|huyện|\btp\.|liên hệ|\blh\b|\balo\b|inbox|\bib\b|nhắn tin|\bgọi\b|sđt|"
    r"\bsdt\b|shop|cửa hàng|store|showroom|mở cửa|giờ làm|\*\*\*|góp|nợ xấu|thu mua|thu cũ|cầm đồ|chi nhánh|"
    r"hotline|website|kênh|follow|theo dõi|\bcs\s*\d|cơ sở|\bđc\s*:|số \d+ \w")
COLOURS = ["titan tự nhiên", "titan sa mạc", "titan đen", "titan trắng", "xanh dương", "xanh lá", "xanh rêu",
           "xanh navy", "vàng hồng", "đen", "trắng", "xanh", "vàng", "tím", "hồng", "đỏ", "bạc", "xám", "cam",
           "kem", "titan"]
CASING = {w.casefold(): w for w in (
    "iPhone iPad MacBook iMac AirPods Galaxy ThinkPad ThinkBook IdeaPad ZenBook VivoBook ExpertBook ROG TUF XPS HP "
    "ASUS MSI LG JBL OPPO vivo realme OnePlus Pixel Xiaomi Redmi POCO Samsung Apple Dell Lenovo Acer Sony Bose "
    "Sennheiser Anker Soundcore Beats Huawei Nokia Motorola Surface Razer Gigabyte Logitech Philips Pro Max Plus "
    "Ultra Air Mini Lite FE GB TB SSD HDD RAM RTX GTX OLED AMOLED ANC Bluetooth Core Ryzen Legion Nitro Predator "
    "Aspire Swift Pavilion Envy Omen Victus EliteBook ProBook Latitude Inspiron Vostro Alienware Precision Katana "
    "Yoga Reno Note QuietComfort QC Buds Momentum Studio Tune Fold Flip WH-1000XM4 WH-1000XM5 WF-1000XM4 "
    "WF-1000XM5 M1 M2 M3 M4 5G LTE VN/A LL/A ZA/A Fullbox TWS").split()}
GROUP_RULES = {
    "Hội mua bán iPhone cũ": lambda l: l["category"] == "dien-thoai" and l["brand"] == "Apple",
    "Laptop sinh viên giá rẻ": lambda l: l["category"] == "laptop" and l["price"] <= 12_000_000,
    "Samsung Fan Club VN": lambda l: l["brand"] == "Samsung",
    "Đồ công nghệ Hà Nội": lambda l: "hà nội" in (l["location"] or "").casefold(),
    "Đồ công nghệ Sài Gòn": lambda l: "hồ chí minh" in (l["location"] or "").casefold(),
    "Hội săn deal MacBook": lambda l: l["category"] == "laptop" and l["brand"] == "Apple",
    "Hội tai nghe Việt Nam": lambda l: l["category"] == "tai-nghe",
    "Thanh lý nội bộ công ty ABC": lambda l: True,
    "Game thủ Việt Nam": lambda l: l["category"] != "dien-thoai" and bool(re.search(
        r"\b(?:gaming|game|rog|tuf|legion|nitro|predator|victus|omen|katana|rtx|gtx|razer|alienware)\b",
        unaccent(l["title"]))),
}
GROUP_SHARE = 0.5  # about this share of listings that fit some group are posted into one

HTTP = build_opener(ProxyHandler({}))
# Uploading four photos goes on to Cloudinary when it is configured and can take longer than the shared 20 s.
seed_demo_listings.REQUEST_TIMEOUT_SECONDS = 120
seed_demo_listings.RATE_LIMIT_RETRIES = 90  # wait out hourly limits instead of skipping


def unaccent(text):
    text = (text or "").replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).casefold()


def strip_symbols(text):
    """Drop emoji and decorative symbols, keep letters, digits and ordinary punctuation."""
    out = []
    for c in text or "":
        cat = unicodedata.category(c)
        if cat in {"So", "Sk", "Cs", "Co", "Cn"} or c in "\ufe0f\u200d":
            out.append(" ")
        else:
            out.append(c)
    return "".join(out)


# ---------------------------------------------------------------- crawl

def fetch_page(query, offset):
    url = f"{LISTING_API}?{urlencode({**query, 'o': offset, 'limit': PAGE_SIZE, 'st': 's,k'})}"
    for attempt in range(4):
        try:
            with HTTP.open(Request(url, headers=BROWSER), timeout=30) as response:
                return json.load(response).get("ads", [])
        except (HTTPError, URLError, TimeoutError) as exc:
            if attempt == 3:
                raise
            print(f"Lỗi khi đọc Chợ Tốt ({exc}), thử lại.", file=sys.stderr)
            time.sleep(10 * (attempt + 1))


def tidy_title(subject):
    title = re.sub(r"\s+", " ", strip_symbols(subject)).strip(" -–—|*~.,!:;_+=")
    letters = [c for c in title if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        title = title.lower()
    words = []
    for word in title.split(" "):
        core = word.strip("()[],.!")
        fixed = CASING.get(core.casefold())
        if fixed is None and re.fullmatch(r"\d+(?:gb|g|tb)", core, re.I):
            fixed = re.sub(r"(?i)(gb|g|tb)$", lambda m: "GB" if m[1].lower() in {"gb", "g"} else "TB", core)
        words.append(word.replace(core, fixed) if fixed and core else word)
    title = " ".join(words)
    first = title.split(" ", 1)[0].strip("()[],.!")
    if first.casefold() not in CASING:  # keep "iPhone", "vivo" as their makers write them
        title = title[:1].upper() + title[1:]
    return title[:200].rstrip()


def find_brand(title, body, brands):
    def first_in(text):
        best = None
        for brand, words in BRAND_WORDS.items():
            if brand not in brands:
                continue
            for word in words:
                m = re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text)
                if m and (best is None or m.start() < best[0]):
                    best = (m.start(), brand)
        return best[1] if best else None
    return first_in(unaccent(title)) or first_in(unaccent(body)[:200])


def find_model(title, models):
    text = " " + re.sub(r"[^a-z0-9]+", " ", unaccent(title)) + " "
    best = None
    for name in models:
        key = re.sub(r"[^a-z0-9]+", " ", unaccent(name)).strip()
        for m in re.finditer(rf" {re.escape(key)} ", text):
            following = text[m.end():].split(" ", 1)[0]
            if following in MODEL_VARIANTS:
                continue
            if best is None or len(key) > len(best[0]):
                best = (key, name)
    return best[1] if best else None


def gb(amount, unit):
    value = float(amount.replace(",", "."))
    return int(value * 1024) if unit and unit.lower().startswith("t") else int(value)


def read_specs(category, title, body, brand):
    t = unaccent(title)
    b = unaccent(body)
    specs = {}
    lower_title = title.casefold()
    for colour in COLOURS:
        if re.search(rf"(?<!\w){re.escape(colour)}(?!\w)", lower_title):
            specs["color"] = colour[:1].upper() + colour[1:]
            break
    if category == "tai-nghe":
        both = t + " " + b[:600]
        wired = re.search(r"\bco day\b|\btai nghe day\b|\bday 3[.,]5|3[.,]5 ?mm|\bjack 3[.,]5\b|\bwired\b", both)
        wireless = re.search(r"\bbluetooth\b|\bkhong day\b|\btws\b|\bwireless\b|airpods|\bbuds\b", both)
        if wired or wireless:
            specs["connectivity"] = "wired" if wired and not wireless else "wireless"
        if re.search(r"\bchong on\b|\banc\b|noise cancel", both):
            specs["noiseCancelling"] = True
        return specs, False

    sizes = {32, 64, 128, 256, 512, 1024, 2048}
    storage_tokens = {gb(a, u) for a, u in re.findall(r"(?<![\d/])(\d{2,4}|[12])\s*(gb|g|tb|t)\b", t)}
    pair = re.search(r"(?<!\d)(\d{1,2})\s*(?:gb|g)?\s*/\s*(\d{2,4}|[12])\s*(gb|g|tb|t)?\b", t)
    if pair and int(pair[1]) <= 64 and gb(pair[2], pair[3] or ("t" if pair[2] in {"1", "2"} else "g")) in sizes:
        specs["ramGb"] = int(pair[1])
        specs["storageGb"] = gb(pair[2], pair[3] or ("t" if pair[2] in {"1", "2"} else "g"))
    ram = re.search(r"\bram\s*(\d{1,2})\s*(?:gb|g)?\b|\b(\d{1,2})\s*(?:gb|g)\s*(?:ram|ddr\d?)\b", t + " " + b[:400])
    if ram and "ramGb" not in specs:
        specs["ramGb"] = int(ram[1] or ram[2])
    if category == "dien-thoai":
        storage = {s for s in storage_tokens if s in sizes and s != specs.get("ramGb")}
        if len(storage) > 1:
            return specs, True  # several versions for sale in one ad
        if storage and "storageGb" not in specs:
            specs["storageGb"] = storage.pop()
        if specs.get("ramGb", 0) > 24:
            del specs["ramGb"]
        battery = re.search(r"\bpin\s*(?:con\s*)?(\d{2,3})\s*%|\bp(\d{2})\s*%|\bbattery\s*(\d{2,3})", t + " " + b[:300])
        if battery:
            value = int(next(g for g in battery.groups() if g))
            if 60 <= value <= 100:
                specs["batteryHealth"] = value
        return specs, False

    storage = re.search(r"\bssd\s*(\d{3,4}|[12])\s*(gb|g|tb|t)?\b|\b(\d{3,4}|[12])\s*(gb|g|tb|t)?\s*(?:ssd|nvme|hdd)\b",
                        t + " " + b[:400])
    if storage and "storageGb" not in specs:
        amount, unit = (storage[1], storage[2]) if storage[1] else (storage[3], storage[4])
        value = gb(amount, unit or ("t" if amount in {"1", "2"} else "g"))
        if value in sizes:
            specs["storageGb"] = value
    if specs.get("ramGb") not in {4, 8, 12, 16, 18, 20, 24, 32, 36, 40, 48, 64}:
        specs.pop("ramGb", None)
    cpu = re.search(r"\b(?:core\s*)?(i[3579])[\s-]*(\d{4,5}[a-z]{0,2}\d?)?\b", t)
    ryzen = re.search(r"\b(?:ryzen\s*|r)([3579])[\s-]*(\d{4}[a-z]{0,2})?\b", t)
    ultra = re.search(r"\bultra\s*([579])\s*(\d{3}[a-z]{0,2})?\b", t)
    apple = re.search(r"\bm([1-4])\s*(pro|max)?\b", t) if brand == "Apple" else None
    if cpu:
        specs["cpu"] = f"Core {cpu[1]}" + (f"-{cpu[2].upper()}" if cpu[2] else "")
    elif ryzen:
        specs["cpu"] = f"Ryzen {ryzen[1]}" + (f" {ryzen[2].upper()}" if ryzen[2] else "")
    elif ultra:
        specs["cpu"] = f"Core Ultra {ultra[1]}" + (f" {ultra[2].upper()}" if ultra[2] else "")
    elif apple:
        specs["cpu"] = f"Apple M{apple[1]}" + (f" {apple[2].capitalize()}" if apple[2] else "")
    gpu = re.search(r"\b(rtx|gtx)\s*(\d{4})\b", t)
    if gpu:
        specs["gpu"] = f"{gpu[1].upper()} {gpu[2]}"
    screen = re.search(r"\b(1[0-8](?:[.,]\d)?)\s*(?:inch|in\b|icnh|\"|”|')", t + " " + b[:400])
    if screen:
        specs["screenInch"] = float(screen[1].replace(",", "."))
    return specs, False


def read_condition(ad, title, body):
    lower = (title + "\n" + body[:300]).casefold()
    percent = None
    for m in re.finditer(r"(\d{2,3}(?:[.,]\d)?)\s*%", title.casefold()):
        before = unaccent(title[max(0, m.start() - 5):m.start()])
        if re.search(r"pin\s*$|\bp\s*$|sac\s*$", before):
            continue
        value = float(m[1].replace(",", "."))
        if 70 <= value <= 100:
            percent = int(value)
            break
    if percent == 100 or (percent is None and (ad.get("elt_condition") == 1 or re.search(
            r"mới 100|nguyên seal|new seal|chưa kích hoạt|chưa active|newseal", lower))):
        return "NEW", None
    if percent is None and re.search(r"like ?new|như mới|đẹp keng|keng", lower):
        percent = 99
    if percent is None:
        return "GOOD", None
    if percent >= 98:
        return "LIKE_NEW", percent
    if percent >= 93:
        return "GOOD", percent
    if percent >= 85:
        return "FAIR", percent
    return "POOR", percent


def clean_description(body, title, condition, seller):
    seller = (seller or "").casefold().strip()
    lines = []
    for raw in strip_symbols(body).replace("\r", "").split("\n"):
        line = re.sub(r"[ \t]+", " ", raw).strip(" -–•*·.")
        lower = line.casefold()
        if not line:
            if lines and lines[-1]:
                lines.append("")
            continue
        if PHONE_NUMBER.search(line) or CONTACT_LINE.search(lower) or (seller and seller in lower):
            continue
        if len(PRICE_TOKEN.findall(lower)) > 1:
            continue
        lines.append(line)
    text = "\n".join(lines).strip()
    if len(text) > 1200:
        text = text[:1200].rsplit("\n", 1)[0].strip()
    if len(text) < 30:
        state = {"NEW": "mới", "LIKE_NEW": "như mới", "GOOD": "đẹp, dùng tốt", "FAIR": "có vài vết xước",
                 "POOR": "nhiều vết sử dụng"}[condition]
        text = f"Cần bán {title}. Máy {state}, xem trực tiếp trước khi mua."
    return text


def accessories_of(text):
    lower = text.casefold()
    if re.search(r"full ?box|đủ hộp|fullbox", lower):
        return "Fullbox"
    found = [name for word, name in (("sạc", "sạc"), ("cáp", "cáp"), ("hộp", "hộp"), ("túi", "túi"))
             if re.search(rf"\b(?:kèm|tặng|có|đủ)\s+(?:\w+\s+)?{word}\b", lower)]
    return ("Kèm " + ", ".join(found)) if found else None


def clean_ad(ad, category, brands, models, rules):
    if ad.get("type") != "s" or ad.get("is_price_not_valid"):
        return None
    price = ad.get("price")
    low, high = rules["price"]
    if not isinstance(price, int) or not low <= price <= high or price % 1000:
        return None
    subject, body = ad.get("subject") or "", ad.get("body") or ""
    lower = (subject + "\n" + body).casefold()
    lower_title = subject.casefold()
    if any(word in lower for word in NOT_SALE):
        return None
    broken_check = NOT_BROKEN.sub(" ", lower_title)
    if any(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", broken_check) for word in BROKEN):
        return None
    if PART_TITLE[category].search(lower_title):
        return None
    if category == "tai-nghe" and not HEADPHONE_TITLE.search(unaccent(subject)):
        return None
    if len(PRICE_TOKEN.findall(lower)) >= 3:
        return None  # a price list, not one item
    images = [i.get("image") for i in ad.get("image_thumbnails") or []]
    images = [u for u in images if isinstance(u, str) and urlsplit(u).netloc == IMAGE_HOST][:MAX_IMAGES]
    if not images:
        return None
    title = tidy_title(subject)
    if len(title) < 8:
        return None
    brand = find_brand(subject, body, brands)
    if brand is None:
        return None
    specs, several = read_specs(category, subject, body, brand)
    if several:
        return None
    condition, percent = read_condition(ad, subject, body)
    location = ad.get("region_name_v3") or ad.get("region_name")
    if location and location.casefold().startswith("tp "):
        # the demo data writes "TP Hồ Chí Minh" but "Hà Nội", "Đà Nẵng" for the other cities
        location = location[3:].strip()
        if location == "Hồ Chí Minh":
            location = "TP Hồ Chí Minh"
    if category == "tai-nghe" and brand == "Apple" and price < 1_200_000 and "earpods" not in unaccent(subject):
        return None  # AirPods this cheap are copies
    return {
        "sourceId": ad.get("list_id"), "seller": ad.get("account_id"), "category": category, "title": title,
        "description": clean_description(body, title, condition, ad.get("account_name")),
        "price": price, "condition": condition, "conditionPercent": percent, "specs": specs,
        "accessories": accessories_of(subject + "\n" + body), "location": location, "brand": brand,
        "model": find_model(subject, models.get(brand, [])), "images": images,
    }


def choose(candidates, target, seed):
    """Pick target listings so no brand, model or seller crowds out the rest.

    Caps grow with target: a brand at most 40 %, a model at most 6 %, one seller at most 1 %. When the caps
    leave too few, the rest is filled from what they held back.
    """
    rng = random.Random(seed)
    rng.shuffle(candidates)
    brand_cap, model_cap, seller_cap = max(1, target * 2 // 5), max(6, target * 6 // 100), max(2, target // 100)
    picked, held, brands, models, sellers = [], [], Counter(), Counter(), Counter()
    for item in candidates:
        if len(picked) == target:
            break
        model = (item["brand"], item["model"])
        if sellers[item["seller"]] >= seller_cap:
            continue
        if brands[item["brand"]] >= brand_cap or (item["model"] and models[model] >= model_cap):
            held.append(item)
            continue
        picked.append(item)
        brands[item["brand"]] += 1
        models[model] += 1
        sellers[item["seller"]] += 1
    return picked + held[:target - len(picked)]


def catalog(base):
    brands = {b["name"]: b["id"] for b in api(base, "/brands")}
    categories = {}

    def walk(nodes):
        for node in nodes:
            categories[node["slug"]] = node["id"]
            walk(node.get("children") or [])
    walk(api(base, "/categories"))
    return brands, categories


def models_of(base, brand_ids, category_id):
    """Brand name -> {model name: id} in one category."""
    out = {}
    for name, brand_id in brand_ids.items():
        items = api(base, f"/models?brandId={brand_id}&categoryId={category_id}")
        if items:
            out[name] = {m["name"]: m["id"] for m in items}
    return out


def crawl(args):
    brand_ids, category_ids = catalog(args.base_url)
    missing = CATEGORIES.keys() - category_ids.keys()
    if missing:
        sys.exit(f"Thiếu danh mục trong TechMarket: {', '.join(sorted(missing))}.")
    result = []
    for category, rules in CATEGORIES.items():
        models = models_of(args.base_url, brand_ids, category_ids[category])
        seen_titles, seen_ids, candidates = set(), set(), []
        reasons = Counter()
        for page in range(args.max_pages):
            ads = fetch_page(rules["query"], page * PAGE_SIZE)
            if not ads:
                break
            for ad in ads:
                if ad.get("list_id") in seen_ids:
                    continue
                seen_ids.add(ad.get("list_id"))
                item = clean_ad(ad, category, brand_ids, models, rules)
                if item is None:
                    reasons["loại"] += 1
                    continue
                key = re.sub(r"[^a-z0-9]+", " ", unaccent(item["title"])).strip()
                if key in seen_titles:
                    reasons["trùng"] += 1
                    continue
                seen_titles.add(key)
                candidates.append(item)
            print(f"{category}: trang {page + 1}, {len(candidates)} tin dùng được / {len(seen_ids)} tin đã đọc")
            if len(candidates) >= args.per_category * 3 // 2:
                break
            time.sleep(PAGE_PAUSE_SECONDS)
        picked = choose(candidates, args.per_category, args.seed)
        if len(picked) < args.per_category:
            print(f"{category}: chỉ chọn được {len(picked)}/{args.per_category} tin, thử tăng --max-pages.",
                  file=sys.stderr)
        brands = Counter(item["brand"] for item in picked)
        print(f"{category}: chọn {len(picked)} tin; {dict(brands.most_common())}; bỏ {dict(reasons)}")
        result.extend(picked)
    for item in result:
        del item["seller"]  # only needed to keep one seller from filling a category
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi {len(result)} tin vào {args.out}")


# ---------------------------------------------------------------- post

def download(url):
    if urlsplit(url).scheme != "https" or urlsplit(url).netloc != IMAGE_HOST:
        raise ValueError(f"Nguồn ảnh không được phép: {url}")
    for attempt in range(3):
        for wait in (10, 30, 60, 120, 300, 0):
            try:
                with HTTP.open(Request(url, headers={"User-Agent": BROWSER["User-Agent"]}), timeout=30) as response:
                    mime = response.headers.get_content_type()
                    data = response.read(MAX_IMAGE_BYTES + 1)
                break
            except URLError as exc:
                # a dropped connection (no DNS) is not the picture's fault; wait for the network to return
                if isinstance(exc, HTTPError) or not wait:
                    raise
                print(f"  mất mạng ({exc.reason}), đợi {wait}s", file=sys.stderr)
                time.sleep(wait)
        if mime in IMAGE_TYPES and data and len(data) <= MAX_IMAGE_BYTES:
            return mime, data
        # the CDN sometimes answers a burst with a page instead of the picture; wait and ask again
        time.sleep(5 * (attempt + 1))
    print(f"  ảnh không hợp lệ ({mime}, {len(data)} byte): {url}", file=sys.stderr)
    return None


def upload_images(client, urls):
    files = []
    for url in urls:
        try:
            picture = download(url)
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            print(f"  không tải được ảnh {url}: {exc}", file=sys.stderr)
            continue
        if picture:
            files.append(picture)
        time.sleep(0.3)
    if not files:
        return []
    boundary = uuid4().hex
    body = f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\nPOST\r\n'.encode("ascii")
    for index, (mime, data) in enumerate(files):
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="files"; '
                 f'filename="photo{index}.{IMAGE_TYPES[mime]}"\r\nContent-Type: {mime}\r\n\r\n').encode("ascii")
        body += data + b"\r\n"
    body += f"--{boundary}--\r\n".encode("ascii")
    return [item["url"] for item in
            client.request("/uploads/images", body, f"multipart/form-data; boundary={boundary}")]


def pages(client, path):
    items, page = [], 0
    while True:
        response = client.request(f"{path}{'&' if '?' in path else '?'}page={page}&size=50")
        items.extend(response["items"])
        page += 1
        if page >= response["totalPages"]:
            return items


def interleave(listings):
    by_category = defaultdict(list)
    for item in listings:
        by_category[item["category"]].append(item)
    queues = list(by_category.values())
    out = []
    while any(queues):
        for queue in queues:
            if queue:
                out.append(queue.pop(0))
    return out


def post(args):
    listings = interleave(json.loads(args.input.read_text(encoding="utf-8")))
    posted = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    users = list(DEMO_USERS)
    plan = [(item, users[i % len(users)]) for i, item in enumerate(listings)]
    todo = [(item, user) for item, user in plan if str(item["sourceId"]) not in posted]
    print(f"{len(listings)} tin, {len(listings) - len(todo)} đã đăng, còn {len(todo)}; chia cho {len(users)} tài khoản.")
    if args.dry_run:
        for item, user in todo:
            print(f"{user:12} | {item['category']:10} | {item['price']:>11,} | {item['brand']:9} | "
                  f"{item['model'] or '-':18} | {item['condition']:8} | {item['title']}")
        return

    brand_ids, category_ids = catalog(args.base_url)
    model_ids = {c: models_of(args.base_url, brand_ids, category_ids[c]) for c in CATEGORIES}
    clients, membership = {}, {}
    group_use = Counter()
    groups = None
    for index, (item, user) in enumerate(todo):
        if user not in clients:
            try:
                clients[user] = DemoApi(args.base_url, f"{user}@demo.local", args.password)
            except (HTTPError, URLError, TimeoutError) as exc:
                print(f"Bỏ qua {user}: không đăng nhập được ({exc}).", file=sys.stderr)
                clients[user] = None
        client = clients[user]
        if client is None:
            continue
        if groups is None:
            groups = [g for g in pages(client, "/groups") if g.get("status") == "ACTIVE"]
        if user not in membership:
            membership[user] = {g["id"] for g in pages(client, "/groups?joined=true")}

        group_id = None
        fits = [g for g in groups if GROUP_RULES.get(g["name"], lambda l: False)(item)
                and (g["id"] in membership[user] or g["privacy"] == "PUBLIC")]
        if fits and random.Random(item["sourceId"]).random() < GROUP_SHARE and not args.no_groups:
            fits.sort(key=lambda g: (group_use[g["id"]], g["id"] not in membership[user]))
            group = fits[0]
            if group["id"] not in membership[user]:
                try:
                    joined = client.request(f"/groups/{group['id']}/join", {})
                    if joined.get("status") == "JOINED":
                        membership[user].add(group["id"])
                except HTTPError as exc:
                    print(f"  {user} không vào được nhóm {group['name']} ({exc.code}).", file=sys.stderr)
            if group["id"] in membership[user]:
                group_id = group["id"]
                group_use[group_id] += 1

        try:
            images = upload_images(client, item["images"])
            if not images:
                print(f"Bỏ qua vì không tải được ảnh: {item['title']}", file=sys.stderr)
                continue
            detail = client.request("/posts", {
                "title": item["title"], "description": item["description"], "price": item["price"],
                "condition": item["condition"], "conditionPercent": item["conditionPercent"],
                "specs": item["specs"], "accessories": item["accessories"], "location": item["location"],
                "visibility": "PUBLIC", "categoryId": category_ids[item["category"]],
                "brandId": brand_ids[item["brand"]],
                "modelId": model_ids[item["category"]].get(item["brand"], {}).get(item["model"]),
                "groupId": group_id, "imageUrls": images,
            })
        except HTTPError as exc:
            with exc:
                reason = exc.read().decode("utf-8", "replace")[:300]
            print(f"Lỗi {exc.code} khi đăng '{item['title']}': {reason}", file=sys.stderr)
            continue
        except (URLError, TimeoutError, OSError) as exc:
            print(f"Lỗi mạng khi đăng '{item['title']}': {exc}. Chạy lại để thử tin này.", file=sys.stderr)
            continue
        posted[str(item["sourceId"])] = detail["id"]
        STATE.write_text(json.dumps(posted, indent=1), encoding="utf-8")
        where = next((g["name"] for g in groups if g["id"] == group_id), "trang cá nhân")
        print(f"[{index + 1}/{len(todo)}] {user}: {item['title']} → {where}")
    print(f"Xong. Bài vào nhóm: {dict((g['name'], group_use[g['id']]) for g in groups or [] if group_use[g['id']])}")


OLD_NOTE = "(Bài minh hoạ dựng từ tin đăng công khai trên Chợ Tốt, đã bỏ thông tin người bán.)"


def strip_note(args):
    """Take the source line that earlier runs put at the end of every description off the posted ads."""
    from enrich_demo_specs import update_body
    listings = interleave(json.loads(args.input.read_text(encoding="utf-8")))
    posted = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    by_user = defaultdict(list)
    for i, item in enumerate(listings):
        if str(item["sourceId"]) in posted:
            by_user[DEMO_USERS[i % len(DEMO_USERS)]].append(posted[str(item["sourceId"])])
    fixed = 0
    for user, post_ids in by_user.items():
        client = DemoApi(args.base_url, f"{user}@demo.local", args.password)
        for post_id in post_ids:
            try:
                post = client.request(f"/posts/{post_id}")
                text = post.get("description") or ""
                if OLD_NOTE not in text:
                    continue
                body = update_body(post, post["specs"])
                body["description"] = text.replace(OLD_NOTE, "").rstrip()
                if post.get("group"):
                    body["visibility"] = None
                client.request(f"/posts/{post_id}", body, method="PUT")
                fixed += 1
            except (HTTPError, URLError, TimeoutError) as exc:
                print(f"Lỗi với bài #{post_id}: {exc}", file=sys.stderr)
        print(f"{user}: xong, tổng {fixed} bài đã sửa")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("crawl", help="Đọc và làm sạch tin Chợ Tốt, ghi ra JSON")
    c.add_argument("--per-category", type=int, default=1000)
    c.add_argument("--max-pages", type=int, default=200, help="Số trang tối đa mỗi loại (50 tin/trang)")
    c.add_argument("--seed", type=int, default=2026)
    c.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p = sub.add_parser("post", help="Đăng tin trong JSON lên TechMarket")
    p.add_argument("--input", type=Path, default=DEFAULT_OUT)
    p.add_argument("--password", default=DEFAULT_PASSWORD)
    p.add_argument("--no-groups", action="store_true", help="Chỉ đăng lên trang cá nhân")
    p.add_argument("--dry-run", action="store_true")
    n = sub.add_parser("strip-note", help="Xóa dòng ghi nguồn ở cuối mô tả các bài đã đăng")
    n.add_argument("--input", type=Path, default=DEFAULT_OUT)
    n.add_argument("--password", default=DEFAULT_PASSWORD)
    args = parser.parse_args()
    if args.command == "strip-note":
        strip_note(args)
        return
    if args.command == "crawl":
        if args.per_category <= 0 or args.max_pages <= 0:
            parser.error("--per-category và --max-pages phải lớn hơn 0.")
        crawl(args)
    else:
        post(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"Không thể tạo bài từ Chợ Tốt: {exc}")

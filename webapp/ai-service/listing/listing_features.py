"""Features of one sale listing, shared by price training and the web service.

Standard library only: this file is copied unchanged into the web AI service, so training and serving
cannot drift apart. A listing is a dict with the fields the web post form has:
category, title, description, brand, model, condition (new|used|repaired), conditionPercent, specs.

Prices written inside the text are removed before anything is read, otherwise a model could read
its own label.
"""

from __future__ import annotations

import math
import re
import unicodedata

CATEGORIES = ("laptop", "headphones", "phone")
NAN = float("nan")

_PRICE_PATTERNS = [
    re.compile(pattern, re.I) for pattern in (
        r"\bgi[áa]\b[^\d\n]{0,15}\d[\d.,]*\s*(?:triệu|trieu|tr|củ|k|đ|vnđ|vnd|nghìn|ngàn)?\d{0,3}(?!\w)",
        r"(?<![\w-])\d{1,3}(?:[.,]\d+)?\s*(?:triệu|trieu|tr|củ)\s?\d{0,3}(?!\w)",
        r"(?<![\w.,-])\d{1,3}(?:[.,]\d{3}){1,3}\s*(?:đ|vnđ|vnd)?(?!\w)",
        r"(?<![\w-])\d{2,5}\s*(?:k|nghìn|ngàn)(?!\w)",
        r"(?<![\w-])\d{2,}\s*(?:đ|vnđ|vnd)(?!\w)",
        r"(?<![\w-])\d{6,9}(?!\w)",
    )
]
_COLOURS = {
    "den", "trang", "xanh", "do", "hong", "tim", "vang", "bac", "xam", "nau", "kem", "cam", "black", "white", "blue",
    "silver", "gray", "grey", "gold", "pink", "red", "green", "purple", "midnight", "starlight", "titan",
}
_COLOUR_TAILS = _COLOURS | {"mau", "duong", "nhat", "dam", "la", "khoi"}
_BRAND_ALIASES = {"iphone": "apple", "macbook": "apple", "airpods": "apple", "thinkpad": "lenovo", "galaxy": "samsung"}
_UNKNOWN_BRANDS = {"", "unknown", "khac", "hang khac", "other", "dong khac"}
_DAMAGE = re.compile(
    # Every alternative starts a word, so "như pin" is not read as "hư pin".
    r"(?<!\w)(?:"
    # "xác" alone means a dead unit, but not in "chính xác", "xác nhận", "xác còn đẹp" (the body) ...
    r"(?<!chính )(?<!chuẩn )(?<!đích )(?<!danh )(?<!minh )(?<!đẹp )(?<!xước )xác(?!\w)(?!\s*(?:thực|nhận|minh|định|"
    r"suất|thật|đáng|thẩm|lập|tín|còn|đẹp|mới|keng))|"
    r"để lấy linh kiện|bán linh kiện|không lên nguồn|ko lên nguồn|chết nguồn|đứt dây|"
    r"(?:tai|bên)(?:\s+(?:trái|phải))?\s*(?:không|ko|k) nghe đ|k nghe đc|mất tiếng (?:một|1) bên|chết (?:một|1) bên|"
    r"(?:bị )?hư (?:main\w*|nguồn|màn|tai|pin|loa|mic|bản lề|phím)|(?:main\w*|màn|loa|tai trái|tai phải) (?:bị )?(?:hư|hỏng)|"
    r"(?:bị )?hỏng (?:main\w*|nguồn|màn|tai|pin|loa|mic)|vỡ màn|bể màn|sọc màn|gãy bản lề|gãy gọng|dính icloud|icloud ẩn)",
    re.I,
)
_HARMLESS_BEFORE = re.compile(
    r"(?:(?<!\w)(?:không|ko|k|chưa|chẳng|nếu|lỗi|bảo hành|bh|lo|sợ|tránh)\s*(?:bị|hề|có)?|"
    r"nói\s*(?:ko|không)\s*với\s*(?:máy)?|(?:trường hợp|đổi trả|từ chối)[^.\n]{0,20}?)\s*$", re.I)


def fold(value) -> str:
    """Lower-case text without Vietnamese accents."""
    text = unicodedata.normalize("NFD", str(value or "").lower().replace("đ", "d"))
    return " ".join("".join(ch for ch in text if unicodedata.category(ch) != "Mn").split())


def remove_prices(text) -> str:
    text = unicodedata.normalize("NFC", str(text or ""))
    for pattern in _PRICE_PATTERNS:
        text = pattern.sub(" ", text)
    return " ".join(text.split())


def is_broken(text) -> bool:
    """A stated fault that makes the item not work, ignoring "no damage" and warranty promises."""
    text = unicodedata.normalize("NFC", str(text or "")).lower()
    return any(not _HARMLESS_BEFORE.search(text[max(0, m.start() - 40):m.start()]) for m in _DAMAGE.finditer(text))


def normalize_brand(brand, title="", known=()) -> str:
    value = fold(brand)
    value = _BRAND_ALIASES.get(value, value)
    if value not in _UNKNOWN_BRANDS:
        return value
    words = re.findall(r"[a-z0-9&-]+", fold(title))
    for word in words:
        word = _BRAND_ALIASES.get(word, word)
        if word in known:
            return word
    return "unknown"


def model_words(brand, text) -> list[str]:
    """Words usable to name a product line: no brand, no colour, no storage sizes."""
    words = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*\+?", fold(text))
    skip = set(fold(brand).split()) | {"laptop", "tai", "nghe", "dien", "thoai", "may", "chinh", "hang", "bluetooth"}
    words = [w for w in words if w not in skip and not re.fullmatch(r"\d+(?:gb|tb|g)", w)]
    while words and words[-1] in _COLOUR_TAILS:
        words.pop()
    return [w for w in words if w not in _COLOURS]


def product_line(brand, model, title, vocabulary) -> str:
    """Longest product line from the training vocabulary named in the model field or the title."""
    for source in (model, title):
        words = model_words(brand, source)
        for size in range(min(6, len(words)), 0, -1):
            for start in range(len(words) - size + 1):
                candidate = " ".join(words[start:start + size])
                if candidate in vocabulary:
                    return candidate
    return "unknown"


def _number(value):
    if value is None or value == "":
        return NAN
    try:
        number = float(str(value).replace(",", "."))
    except ValueError:
        return NAN
    return number if math.isfinite(number) else NAN


def _first(*values):
    for value in values:
        if not (isinstance(value, float) and math.isnan(value)):
            return value
    return NAN


def _search_number(patterns, text, allowed=None):
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            value = float(match.group(1).replace(",", "."))
            if allowed is None or value in allowed:
                return value
    return NAN


RAM_SIZES = {1, 2, 3, 4, 6, 8, 12, 16, 18, 20, 24, 32, 36, 48, 64, 96, 128}
STORAGE_SIZES = {16, 32, 64, 120, 128, 240, 250, 256, 480, 500, 512, 1000, 1024, 2000, 2048, 4096}


def _storage_from(text):
    terabytes = _search_number([r"(?<![\w.])([1248])\s*(?:tb|t)(?!\w)"], text, {1, 2, 4, 8})
    if not math.isnan(terabytes):
        return terabytes * 1024
    stated = _search_number([
        r"(?:ssd|hdd|nvme|o cung|bo nho(?: trong)?)\s*:?\s*(\d{2,4})(?!\d)",
        r"(?<![\w.])(?:\d{1,2})\s*(?:gb|g)?\s*[/\-+|]\s*(?:ssd\s*)?(\d{2,4})(?!\d)",
    ], text, STORAGE_SIZES)
    if not math.isnan(stated):
        return stated
    # "8GB ... 256GB": the larger figure is the storage.
    sizes = [float(value) for value in re.findall(r"(?<![\w.])(\d{2,4})\s*(?:gb|g)(?!\w)(?!\s*ram)", text)]
    return max((value for value in sizes if value in STORAGE_SIZES), default=NAN)


def _ram_from(text):
    return _search_number([
        r"ram\s*:?\s*(\d{1,3})(?!\d)",
        r"(?<![\w.])(\d{1,3})\s*(?:gb|g)?\s*(?:ram|ddr\d)",
        r"(?<![\w.])(\d{1,2})\s*(?:gb|g)?\s*[/\-+|]\s*(?:ssd\s*)?(?:120|128|240|256|480|500|512|1024|1\s*tb?|2\s*tb?)(?!\d)",
        r"(?<![\w.])(4|8|12|16|24|32|64)\s*(?:gb|g)(?!\w)",
    ], text, RAM_SIZES)


def parse_cpu(text, apple):
    """(family, generation, power suffix) from folded text."""
    match = re.search(r"(?<![a-z])i\s?([3579])(?:\s*-?\s*(\d{3,5})([a-z]{0,2}\d?))?(?!\d)", text)
    if match:
        family, digits, suffix = "i" + match.group(1), match.group(2), match.group(3) or ""
        generation = NAN
        if digits:
            if len(digits) == 5 or (len(digits) == 4 and digits[0] == "1"):
                generation = float(digits[:2])
            elif len(digits) == 4:
                generation = float(digits[0])
            else:
                generation = 1.0
        return family, generation, re.sub(r"\d", "", suffix) or "unknown"
    match = re.search(r"ultra\s*([579])(?:\s*-?\s*(\d{3})([a-z]{0,2}))?(?!\d)", text)
    if match:
        generation = 14.0 + (int(match.group(2)) // 100 - 1) if match.group(2) else NAN
        return "ultra" + match.group(1), generation, match.group(3) or "unknown"
    match = re.search(r"(?:ryzen|(?<![a-z])r)\s*(?:ai\s*)?([3579])(?![\d.])(?:\s*-?\s*(?:pro\s*)?(\d{4})([a-z]{0,2}))?", text)
    if match and ("ryzen" in text or match.group(2)):
        generation = float(match.group(2)[0]) if match.group(2) else NAN
        return "ryzen" + match.group(1), generation, match.group(3) or "unknown"
    if apple:
        match = re.search(r"(?<![a-z0-9])m([1-5])(?:\s*(pro|max|ultra))?(?![a-z0-9])", text)
        if match:
            return "m", float(match.group(1)), match.group(2) or "base"
    for name in ("celeron", "pentium", "athlon", "xeon", "atom", "snapdragon", "core 2"):
        if name in text:
            return name, NAN, "unknown"
    return "unknown", NAN, "unknown"


def parse_gpu(text):
    """(class, number) of the graphics card."""
    match = re.search(r"(rtx|gtx)\s*-?\s*(a?)(\d{3,4})\s*(ti)?(?!\d)", text)
    if match:
        kind = "quadro" if match.group(2) else match.group(1)
        return kind + (" ti" if match.group(4) else ""), float(match.group(3))
    match = re.search(r"(?<![a-z])mx\s*(\d{3})", text)
    if match:
        return "mx", float(match.group(1))
    match = re.search(r"(?:radeon\s*)?(?<![a-z])rx\s*(\d{3,4})", text)
    if match:
        return "radeon rx", float(match.group(1))
    if re.search(r"quadro|(?<![a-z])[tp]\d{3,4}(?!\d)", text):
        return "quadro", NAN
    if re.search(r"iris|uhd|onboard|intel hd|radeon graphics|vega", text):
        return "integrated", NAN
    return "unknown", NAN


def _warranty(text):
    match = re.search(r"(?:bao hanh|(?<![a-z])bh)\D{0,25}?(\d{1,2})\s*(?:thang|th(?![a-z]))", text)
    months = float(match.group(1)) if match else NAN
    active = 1.0 if re.search(r"con (?:bao hanh|bh)|bh chinh hang|bao hanh chinh hang", text) else 0.0
    return months, active


def common_features(listing, folded):
    condition = listing.get("condition") if listing.get("condition") in ("new", "used", "repaired") else "used"
    percent = _number(listing.get("conditionPercent"))
    if math.isnan(percent):
        percent = _search_number([r"(?:moi|new|dep|like new)\s*(\d{2,3})\s*%", r"(?<!\d)(9\d)\s*%(?!\s*pin)"], folded)
    if not 0 <= percent <= 100:
        percent = NAN
    months, active = _warranty(folded)
    damaged_look = re.search(r"(?<!khong )(?<!ko )(?<!chua )(?:can mop|mop goc|be goc|tray nhieu|nut vo|am man|loang)", folded)
    return {
        "condition": condition,
        "condition_percent": percent,
        "sealed": 1.0 if re.search(r"chua active|nguyen seal|new ?seal|brand new|moi 100%|chua khui", folded) else 0.0,
        "like_new": 1.0 if re.search(r"like ?new|nhu moi|99%", folded) else 0.0,
        "worn": 1.0 if damaged_look else 0.0,
        "warranty_months": months,
        "warranty_active": active,
        "shop": 1.0 if re.search(r"cua hang|shop|tra gop|bao test|1 doi 1|vat(?![a-z])", folded) else 0.0,
        "full_box": 1.0 if re.search(r"full ?box|fullbox|con hop|nguyen hop", folded) else 0.0,
    }


def extract(listing) -> dict:
    """Features that do not depend on the training data."""
    category = listing["category"]
    specs = listing.get("specs") or {}
    title = remove_prices(listing.get("title"))
    body = remove_prices(listing.get("description"))
    folded_title, folded = fold(title), fold(f"{title} . {body}")
    brand = fold(listing.get("brand"))
    features = common_features(listing, folded)

    def spec_text(key):
        return fold(specs.get(key))

    if category == "laptop":
        features["ram_gb"] = _first(_number(specs.get("ramGb")), _ram_from(folded_title), _ram_from(folded))
        features["storage_gb"] = _first(_number(specs.get("storageGb")), _storage_from(folded_title),
                                        _storage_from(folded))
        kind = spec_text("storageType")
        features["storage_type"] = kind or ("ssd" if "ssd" in folded else "hdd" if "hdd" in folded else "unknown")
        apple = "apple" in brand or "macbook" in folded
        found = ("unknown", NAN, "unknown")
        for source in (spec_text("cpu"), folded_title, folded):
            candidate = parse_cpu(source, apple)
            if found[0] == "unknown" or (math.isnan(found[1]) and candidate[0] == found[0]):
                found = candidate if candidate[0] != "unknown" else found
        features["cpu_family"], features["cpu_generation"], features["cpu_suffix"] = found
        gpu = ("unknown", NAN)
        for source in (spec_text("gpu"), folded_title, folded):
            candidate = parse_gpu(source)
            if gpu[0] == "unknown" or (math.isnan(gpu[1]) and not math.isnan(candidate[1])):
                gpu = candidate if candidate[0] != "unknown" else gpu
        features["gpu_class"], features["gpu_number"] = gpu
        screen = _first(_number(specs.get("screenInch")),
                        _search_number([r"(?<![\d.])(1[0-8](?:[.,]\d)?)\s*(?:inch|in(?![a-z])|\")"], folded))
        features["screen_inch"] = screen if 9 <= screen <= 19 else NAN
        resolution = spec_text("resolution") or folded
        features["resolution"] = (
            "4k" if re.search(r"4k|uhd\+|3840", resolution) else
            "2k" if re.search(r"2k|2\.5k|3k|qhd|retina|2560|2880|1600p|wqxga", resolution) else
            "fhd" if re.search(r"fhd|full hd|1920|wuxga", resolution) else
            "hd" if re.search(r"1366|(?<![a-z])hd(?![a-z])", resolution) else "unknown")
        features["touch"] = 1.0 if re.search(r"cam ung|touch|x360|2 in 1|2-in-1", folded) else 0.0
        features["gaming"] = 1.0 if re.search(
            r"gaming|legion|(?<![a-z])tuf|(?<![a-z])rog|nitro|predator|victus|omen|loq|katana", folded) else 0.0
    elif category == "headphones":
        style = spec_text("style") or folded
        features["kind"] = (
            "over_ear" if re.search(r"chup tai|chup dau|over.?ear|headphone|on.?ear|wh-|airpods max", style) else
            "neckband" if re.search(r"deo co|neckband", style) else
            "earbuds" if re.search(r"true wireless|buds|airpods|tws|earbud|wf-", style) else
            "in_ear" if re.search(r"nhet tai|in.?ear|earpod|earphone", style) else "unknown")
        link = spec_text("connectivity") or folded
        features["wireless"] = (
            "wireless" if re.search(r"wireless|khong day|bluetooth|true wireless|airpods", link) else
            "wired" if re.search(r"wired|co day|jack|3\.5|type ?c|lightning|earpod", link) else "unknown")
        anc = str(specs.get("noiseCancelling", "")).lower()
        features["noise_cancelling"] = (
            1.0 if anc == "true" else 0.0 if anc == "false" else
            1.0 if re.search(r"chong on|(?<![a-z])anc(?![a-z])|noise cancel|wh-1000|wf-1000|quietcomfort", folded) else NAN)
        features["gaming"] = 1.0 if "gaming" in folded else 0.0
        features["studio"] = 1.0 if re.search(r"kiem am|studio|monitor|hi-?res|audiophile", folded) else 0.0
        features["single_side"] = 1.0 if re.search(r"(?:1|mot) (?:ben )?tai|tai le|chi con (?:1|mot)", folded) else 0.0
    elif category == "phone":
        features["storage_gb"] = _first(_number(specs.get("storageGb")), _storage_from(folded_title),
                                        _storage_from(folded))
        ram = _first(_number(specs.get("ramGb")), _search_number(
            [r"ram\s*:?\s*(\d{1,2})(?!\d)", r"(?<![\w.])(\d{1,2})\s*(?:gb|g)?\s*[/\-+|]\s*(?:64|128|256|512|1)"],
            folded, RAM_SIZES))
        features["ram_gb"] = ram if ram <= 24 else NAN
        health = _first(_number(specs.get("batteryHealth")),
                        _search_number([r"pin\s*[:\-]?\s*(\d{2,3})\s*%"], folded))
        features["battery_health"] = health if 40 <= health <= 100 else NAN
        features["locked"] = 1.0 if re.search(r"(?<![a-z])lock(?![a-z])|khoa mang", folded) else 0.0
        features["international"] = 1.0 if re.search(r"quoc te|(?<![a-z])qte?(?![a-z])", folded) else 0.0
        features["official_vn"] = 1.0 if re.search(r"vn/?a|chinh hang vn|the gioi di dong|fpt", folded) else 0.0
        features["repaired_parts"] = 1.0 if re.search(
            r"thay pin|thay man|ep kinh|thay kinh|pin linh kien|man lo|man linh kien", folded) else 0.0
        features["face_id_issue"] = 1.0 if re.search(r"mat face|(?:loi|hu|hong) face", folded) else 0.0
    else:
        raise ValueError(f"Unknown category: {category}")
    return features


def title_tokens(listing) -> set[str]:
    return set(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", fold(remove_prices(listing.get("title")))))


def build_row(listing, meta) -> dict:
    """The full feature row in the training order: shared features, brand, line and title words."""
    brand = normalize_brand(listing.get("brand"), listing.get("title"), set(meta["brands"]))
    row = extract({**listing, "brand": brand})
    row["brand"] = brand
    row["line"] = product_line(brand, listing.get("model"), remove_prices(listing.get("title")),
                               set(meta["lines"]))
    tokens = title_tokens(listing)
    for token in meta["tokens"]:
        row["w_" + token] = 1.0 if token in tokens else 0.0
    return {name: row[name] for name in meta["features"]}


KEY_SPECS = {"laptop": ("cpu_family", "ram_gb"), "headphones": ("kind",), "phone": ("storage_gb",)}


def baseline_keys(category, row) -> list[str]:
    """Most to least specific groups for the "median of similar listings" estimate."""
    spec = "|".join(str(row[name]) for name in KEY_SPECS[category])
    brand, line = row["brand"], row["line"]
    keys = []
    if line != "unknown":
        keys += [f"{brand}|{line}|{spec}", f"{brand}|{line}"]
    return keys + [f"{brand}|{spec}", brand, ""]

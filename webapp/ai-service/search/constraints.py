from functools import lru_cache
import re
import unicodedata
from math import isfinite

from search.needs import expand as expand_needs


CATEGORIES = {
    "dien-thoai": r"dien[ -]thoai|dt|smartphones?|phones?|mobiles?",
    "laptop": r"laptops?|notebooks?|may tinh xach tay",
    "tai-nghe": r"tai[ -]nghe|headphones?|earphones?|earbuds?|headsets?",
}
# The marketplace sells phones, laptops and headphones only. Asking for anything else yields a category no post has.
OUT_OF_SCOPE = "ngoai-pham-vi"
# Accessories name the device they fit ("ốp lưng cho iPhone"), so they are checked together with the device words.
UNSUPPORTED = (r"op lung|bao da|cuong luc|mieng dan|cu sac|bo sac|sac du phong|day sac|cap sac|gia do|cases?|chargers?|"
               r"may tinh bang|tablets?|ipad|galaxy tab|dong ho thong minh|smart ?watch(?:es)?|apple watch")
# Product lines that imply their maker.
BRAND_ALIASES = {"iphone": "Apple", "macbook": "Apple", "ipad": "Apple", "airpods": "Apple",
                 "galaxy": "Samsung", "redmi": "Xiaomi", "thinkpad": "Lenovo", "zenbook": "ASUS"}
# Product lines that also say what kind of device is wanted ("galaxy" covers phones and earbuds, so it does not).
LINE_CATEGORIES = {"iphone": "dien-thoai", "redmi": "dien-thoai", "macbook": "laptop", "thinkpad": "laptop",
                   "zenbook": "laptop", "airpods": "tai-nghe"}
# "sạc cho iphone" names the device an accessory fits, not the thing wanted.
FITS_DEVICE = r"\b(?:cho|for|sac|cap|op|tuong thich voi|dung voi) $"
# "8/128" is RAM and storage in gigabytes.
RAM_STORAGE = re.compile(
    r"(?<![\w.,/-])(?P<ram>2|3|4|6|8|12|16|18|24|32|64)\s*(?:gb)?\s*/\s*"
    r"(?P<storage>64|128|256|512|1024)\s*(?:gb)?(?![\w/]|[.,]\d)"
)
REMOVE_PRICE = (r"\b(?:bo|khong) gioi han (?:gia|ngan sach)\b|\bbo (?:dieu kien |loc )?(?:gia|ngan sach)\b|"
                r"\b(?:gia|ngan sach) (?:nao|bao nhieu) cung duoc\b|\bany price\b|\bno price limit\b")
REMOVE_ALL = (r"\b(?:bo|xoa) (?:tat ca|het)(?: cac)? (?:dieu kien|rang buoc|bo loc|tieu chi|yeu cau)\b|"
              r"\bdoi y\b|\bchange my mind\b")
NEGATION = r"(?:khong phai|khong lay|khong thich|khong muon|tru|ngoai tru|not|except|without)(?: \w+){0,2} $"
# A need, not a spec: config/needs.json says which criteria the listings are checked against.
PERFORMANCE_NEED = (r"choi game|game nang|gaming|may khoe|may manh|cau hinh (?:cao|manh|khung)|hieu nang cao|"
                    r"chip manh|play games?|powerful")
EITHER_BRAND = r"\s*(?:,|/|hoac|hay|or)\s*"
APPROXIMATE = r"(?:khoang|tam|xap xi|around|about|approximately)\s*$"
APPROXIMATE_MARGIN = 0.15
BRANDS = (
    "Apple", "Samsung", "Xiaomi", "OPPO", "Dell", "HP", "Lenovo", "ASUS",
    "Acer", "MSI", "Sony", "Bose", "JBL", "Sennheiser", "Huawei", "Google",
    "Realme", "Vivo", "OnePlus", "Microsoft", "LG", "Anker", "Beats",
)
# Colour asked for -> words that confirm it in the seller's colour field (accents removed on both sides).
COLORS = {
    "đen": ("den", "black"), "trắng": ("trang", "white"), "xám": ("xam", "gray", "grey", "than chi", "graphite"),
    "bạc": ("bac", "silver"), "vàng": ("vang", "gold", "yellow"), "đỏ": ("do", "red"), "hồng": ("hong", "pink"),
    "tím": ("tim", "purple", "violet"), "cam": ("cam", "orange"), "xanh lá": ("xanh la", "green"),
    "xanh dương": ("xanh duong", "blue", "navy"), "xanh": ("xanh", "blue", "green", "navy"),
}
# Without accents "tím" reads as "tìm" and "đỏ" as "do", so a Vietnamese colour counts only after "màu".
COLOR_QUERY = (("xanh la", "xanh lá"), ("xanh duong", "xanh dương"), ("xanh", "xanh"), ("den", "đen"),
               ("trang", "trắng"), ("xam", "xám"), ("bac", "bạc"), ("vang", "vàng"), ("do", "đỏ"), ("hong", "hồng"),
               ("tim", "tím"), ("cam", "cam"))
ENGLISH_COLORS = {"black": "đen", "white": "trắng", "gray": "xám", "grey": "xám", "silver": "bạc", "gold": "vàng",
                  "yellow": "vàng", "red": "đỏ", "pink": "hồng", "purple": "tím", "orange": "cam",
                  "green": "xanh lá", "blue": "xanh dương"}
UPPER_BOUND = r"khong qua|toi da|nho hon|duoi|thap hon|under|below|less than|at most|up to|<=|<"
LOWER_BOUND = r"it nhat|toi thieu|lon hon|tro len|tren|hon|tu|at least|over|above|more than|from|>=|>"
BOUND = rf"(?:(?P<upper>{UPPER_BOUND})|(?P<lower>{LOWER_BOUND}))"
NUMBER = r"\d+(?:[.,]\d+)?"
MONEY_NUMBER = r"(?:\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)"
PRICE_UNITS = {
    "trieu": 1_000_000, "tr": 1_000_000, "million": 1_000_000, "m": 1_000_000,
    "nghin": 1_000, "ngan": 1_000, "thousand": 1_000, "k": 1_000,
    "vnd": 1, "dong": 1, "d": 1, "₫": 1,
}
PRICE_UNIT = "|".join(PRICE_UNITS)
PRICE_LABEL = r"gia|price|ngan sach|budget"
PRICE_RANGE = re.compile(
    rf"(?<![\w.,-])(?:(?P<label>{PRICE_LABEL})[\s:=]+)?(?:tu\s+|from\s+|between\s+)?"
    rf"(?P<low>{MONEY_NUMBER})\s*(?P<low_unit>{PRICE_UNIT})?\s*"
    rf"(?:den|toi|to|and|va|[-–])\s*(?P<high>{MONEY_NUMBER})(?:\s*(?P<high_unit>{PRICE_UNIT}))?(?!\w|[.,]\d)"
)
PRICE_BOUND = re.compile(
    rf"(?<!\w)(?:(?:{PRICE_LABEL})\s+)?{BOUND}\s*"
    rf"(?P<amount>{MONEY_NUMBER})\s*(?P<unit>{PRICE_UNIT})(?!\w)"
)
LABELED_PRICE = re.compile(
    rf"\b(?:{PRICE_LABEL})\s*[:=]?\s*(?:{BOUND}\s*)?"
    rf"(?P<amount>{MONEY_NUMBER})(?:\s*(?P<unit>{PRICE_UNIT})(?!\w))?(?!\w|[.,]\d)"
)
STANDALONE_PRICE = re.compile(
    rf"(?<![\w.,-])(?P<amount>{MONEY_NUMBER})\s*(?P<unit>{PRICE_UNIT})(?!\w)"
)
SPEC_LABELS = {
    "ramGb": (r"ram", r"tb|gb|g"),
    "storageGb": (
        r"dung luong luu tru|bo nho trong|bo nho|luu tru|storage|ssd|hdd|rom|o cung", r"tb|gb|g",
    ),
    "batteryHealth": (r"battery health|battery|suc khoe pin|do chai pin|pin", r"%|percent|phan tram"),
    "screenInch": (r"man hinh|screen size|screen|display", r'inches|inch|["″]'),
}
GB_PER_TB = 1024
MIN_BATTERY_PERCENT = 0
MAX_BATTERY_PERCENT = 100
SATISFIED, UNKNOWN, VIOLATED = "SATISFIED", "UNKNOWN", "VIOLATED"
STATE_ORDER = (SATISFIED, UNKNOWN, VIOLATED)
OPERATOR_TEXT = {"eq": "=", "ne": "!=", "gte": ">=", "lte": "<="}


# Ranking a feed compares every listing with every past search, so the same short fields come back thousands
# of times a request.
@lru_cache(maxsize=16384)
def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", without_marks).strip()


def _constraint(name: str, operator: str, value) -> dict:
    return {"name": name, "operator": operator, "value": value}


def _number(raw: str) -> int | float:
    value = float(raw.replace(",", "."))
    return int(value) if value.is_integer() else value


def _operator(match: re.Match, default: str) -> str:
    if match["upper"]:
        return "lte"
    if match["lower"]:
        return "gte"
    return default


def _money(amount: str, unit: str | None) -> int | None:
    multiplier = PRICE_UNITS.get(unit, 1)
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", amount) and multiplier == 1:
        amount = amount.replace(".", "").replace(",", "")
    try:
        return round(_number(amount) * multiplier)
    except (ValueError, OverflowError):
        return None


def _price_constraints(text: str) -> list[dict]:
    for match in PRICE_RANGE.finditer(text):
        low_unit, high_unit = match["low_unit"], match["high_unit"]
        if low_unit or high_unit or match["label"]:
            low = _money(match["low"], low_unit or high_unit)
            high = _money(match["high"], high_unit or low_unit)
            if low is not None and high is not None and low <= high:
                return [_constraint("price", "gte", low), _constraint("price", "lte", high)]
            return []
    bounds = {}
    for match in PRICE_BOUND.finditer(text):
        value = _money(match["amount"], match["unit"])
        if value is not None:
            operator = _operator(match, "eq")
            bounds[operator] = _constraint("price", operator, value)
    if bounds:
        return list(bounds.values())
    match = LABELED_PRICE.search(text) or STANDALONE_PRICE.search(text)
    value = _money(match["amount"], match["unit"]) if match else None
    if value is None:
        return []
    if re.search(APPROXIMATE, text[:match.start("amount")]):
        return [_constraint("price", "gte", round(value * (1 - APPROXIMATE_MARGIN))),
                _constraint("price", "lte", round(value * (1 + APPROXIMATE_MARGIN)))]
    # A bare amount is a budget: asking for an exact price would rule out almost every listing.
    operator = _operator(match, "lte") if "lower" in match.re.groupindex else "lte"
    return [_constraint("price", operator, value)]


def _spec_constraints(text: str) -> list[dict]:
    candidates = []
    occupied = []
    for name, (label, unit) in SPEC_LABELS.items():
        separator = r"[\s-]*" if name == "screenInch" else r"\s*"
        amount = rf"(?P<amount>{NUMBER})(?:{separator}(?P<unit>{unit})(?!\w))?(?!\w|[.,]\d)"
        prefix = rf"\b(?:{label})\b[\s:=]*(?:{BOUND}\s*)?{amount}"
        suffix = rf"(?<![\w.,-])(?:{BOUND}\s+)?(?P<amount>{NUMBER})\s*(?P<unit>{unit})\s*(?:{label})\b"
        for pattern in (prefix, suffix):
            candidates.extend((match, name) for match in re.finditer(pattern, text))

    # Claim the earliest label/number pair before looking at adjacent pairs.
    def available(match):
        return all(match.end() <= start or match.start() >= end for start, end in occupied)

    found = {}
    for match, name in sorted(candidates, key=lambda item: (item[0].start(), -item[0].end())):
        if not available(match):
            continue
        occupied.append(match.span())
        value = _number(match["amount"])
        if match["unit"] == "tb":
            value *= GB_PER_TB
        if name == "batteryHealth" and not MIN_BATTERY_PERCENT <= value <= MAX_BATTERY_PERCENT:
            continue
        if isfinite(value):
            default = "gte" if name in {"ramGb", "storageGb", "batteryHealth"} else "eq"
            found[name] = _constraint(name, _operator(match, default), value)

    for name, unit, scale, default in (
        ("screenInch", SPEC_LABELS["screenInch"][1], 1, "eq"),
        ("storageGb", "tb", GB_PER_TB, "gte"),
    ):
        if name in found:
            continue
        separator = r"[\s-]*" if name == "screenInch" else r"\s*"
        pattern = rf"(?<![\w.,-])(?:{BOUND}\s*)?(?P<amount>{NUMBER}){separator}(?:{unit})(?!\w)"
        match = next((match for match in re.finditer(pattern, text) if available(match)), None)
        if match and isfinite(value := _number(match["amount"])):
            found[name] = _constraint(name, _operator(match, default), value * scale)
    if shorthand := RAM_STORAGE.search(text):
        found["ramGb"] = _constraint("ramGb", "gte", int(shorthand["ram"]))
        found["storageGb"] = _constraint("storageGb", "gte", int(shorthand["storage"]))
    return list(found.values())


def _unsupported(text: str) -> bool:
    """True when the thing asked for is not sold here, not merely mentioned ("laptop còn đủ bộ sạc")."""
    other = re.search(rf"\b(?:{UNSUPPORTED})\b", text)
    if not other:
        return False
    devices = [match for aliases in CATEGORIES.values() if (match := re.search(rf"\b(?:{aliases})\b", text))]
    if not devices:
        return True
    device = min(devices, key=lambda match: match.start())
    # "ốp lưng cho điện thoại" names the other thing first; "phone case" puts the device right before it.
    return other.start() < device.start() or not text[device.end():other.start()].strip()


def _color(text: str) -> str | None:
    found = [(match.start(), colour) for word, colour in COLOR_QUERY
             for match in re.finditer(rf"\bmau {word}\b", text)]
    found += [(match.start(), colour) for word, colour in ENGLISH_COLORS.items()
              for match in re.finditer(rf"\b{word}\b", text)]
    for start, colour in sorted(found, key=lambda item: item[0]):
        if not re.search(NEGATION, text[:start]):
            return colour
    return None


def _refused_colors(text: str) -> list[str]:
    """Colours the shopper does not want ("không phải màu trắng")."""
    found = [(match.start(), colour) for word, colour in COLOR_QUERY
             for match in re.finditer(rf"\bmau {word}\b", text)]
    found += [(match.start(), colour) for word, colour in ENGLISH_COLORS.items()
              for match in re.finditer(rf"\b{word}\b", text)]
    refused = [colour for start, colour in sorted(found) if re.search(NEGATION, text[:start])]
    return list(dict.fromkeys(refused))


def _expand_money(query: str) -> str:
    """Rewrite spoken amounts: "15 củ" is 15 million, "5tr5" is 5.5 million."""
    text = unicodedata.normalize("NFC", query.casefold())
    # "củ" is matched with its tone mark: without it the word reads as "cũ" (used).
    text = re.sub(r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*củ(?![^\W\d_])", r"\1tr", text)
    return re.sub(r"(?<![\w.,])(\d+)(?:tr|triệu|trieu)(\d{1,3})(?!\w|[.,]\d)", r"\1.\2tr", text)


def removed_constraints(message: str) -> frozenset[str]:
    """Names of earlier constraints the message takes back; "*" stands for all of them."""
    text = normalize(message)
    if re.search(REMOVE_ALL, text):
        return frozenset({"*"})
    return frozenset({"price"}) if re.search(REMOVE_PRICE, text) else frozenset()


def parse_constraints(query: str, indexed_brands=()) -> list[dict]:
    text = normalize(_expand_money(query))
    constraints = []
    unsupported = _unsupported(text)
    if unsupported:
        constraints.append(_constraint("category", "eq", OUT_OF_SCOPE))
    for category, aliases in {} if unsupported else CATEGORIES.items():
        if re.search(rf"\b(?:{aliases})\b", text):
            constraints.append(_constraint("category", "eq", category))
            break
    if not unsupported and not constraints:
        for line in re.finditer(rf"\b(?:{'|'.join(LINE_CATEGORIES)})\b", text):
            before = text[:line.start()]
            if not re.search(NEGATION, before) and not re.search(FITS_DEVICE, before):
                constraints.append(_constraint("category", "eq", LINE_CATEGORIES[line[0]]))
                break

    brands = {normalize(brand): brand for brand in (*indexed_brands, *BRANDS) if brand and normalize(brand)}
    brands = {**BRAND_ALIASES, **brands}
    brand_pattern = "|".join(map(re.escape, sorted(brands, key=lambda key: (-len(key), key))))
    # A refused brand ("không phải Samsung") becomes a "not equal" constraint, never the opposite one. On something
    # not sold here the product line often names the compatible device, not the maker.
    wanted, refused_brands, first_end = None, [], 0
    for brand_match in re.finditer(rf"\b(?:{brand_pattern})\b", text):
        if unsupported and brand_match[0] in BRAND_ALIASES:
            continue
        brand = brands[brand_match[0]]
        if re.search(NEGATION, text[:brand_match.start()]):
            refused_brands.append(brand)
        elif wanted is None:
            wanted = brand
            first_end = brand_match.end()
            constraints.append(_constraint("brand", "eq", brand))
        elif brand != wanted and re.fullmatch(EITHER_BRAND, text[first_end:brand_match.start()]):
            # "Dell hoặc HP": one brand cannot be required, and both stay in the words that are searched.
            constraints = [item for item in constraints if item["name"] != "brand"]
    constraints.extend(_constraint("brand", "ne", brand) for brand in dict.fromkeys(refused_brands) if brand != wanted)
    constraints.extend(_spec_constraints(text))
    if not unsupported and (colour := _color(text)):
        constraints.append(_constraint("color", "eq", colour))
    if not unsupported:
        constraints.extend(_constraint("color", "ne", refused) for refused in _refused_colors(text)
                           if refused != colour)
    connectivity = re.search(r"\b(khong day|wireless|bluetooth|co day|wired)\b", text)
    if connectivity:
        wireless = connectivity[0] in {"khong day", "wireless", "bluetooth"}
        constraints.append(_constraint("connectivity", "eq", "wireless" if wireless else "wired"))
    noise = re.search(
        r"\b(?:(khong(?: can| co)?|no|without|non[- ])\s*)?"
        r"(?:chong on|khu on|noise[ -]cancell?(?:ing|ation)|anc)\b",
        text,
    )
    if noise:
        constraints.append(_constraint("noiseCancelling", "eq", noise[1] is None))
    if not unsupported and re.search(rf"\b(?:{PERFORMANCE_NEED})\b", text):
        category = next((item["value"] for item in constraints if item["name"] == "category"), None)
        constraints.extend(expand_needs(["gaming"], category, {item["name"] for item in constraints}))
    return constraints + _price_constraints(text)


def constraint_field(name: str) -> str:
    if name == "category":
        return "categorySlug"
    return name if name in {"brand", "price"} else f"specs.{name}"


def check_constraint(post: dict, constraint: dict) -> dict:
    name, operator, value = (constraint[key] for key in ("name", "operator", "value"))
    source = constraint_field(name)
    if name == "chipTier":
        # Worked out from the CPU field or the title, not typed in by the seller.
        from recommend.interest import chip_tier
        observed = chip_tier(post)
    else:
        observed = post["specs"].get(name) if source.startswith("specs.") else post.get(source)
    basis = None
    if observed is None and source.startswith("specs."):
        # The seller did not say: what the maker publishes for this model, if the catalogue holds it.
        from search.catalog import value as catalog_value
        found = catalog_value(post, name)
        if found is not None:
            observed, basis = found[0], "catalog"

    if isinstance(value, bool):
        valid = isinstance(observed, bool)
    elif isinstance(value, str):
        valid = isinstance(observed, str) and bool(observed.strip())
    else:
        valid = type(observed) is int or (type(observed) is float and isfinite(observed))

    if not valid:
        observed, source, state = None, None, UNKNOWN
    else:
        if name == "color":
            seen = normalize(observed)
            matched = any(re.search(rf"\b{word}\b", seen) for word in COLORS[value])
            # A seller who wrote only "xanh" confirms neither blue nor green.
            if not matched and value in ("xanh lá", "xanh dương") and seen == "xanh":
                return {"name": name, "required": f"{OPERATOR_TEXT[operator]} {value}", "observed": observed, "state": UNKNOWN,
                        "source": source}
        elif operator == "gte":
            matched = observed >= value
        elif operator == "lte":
            matched = observed <= value
        elif isinstance(value, str):
            matched = normalize(observed) == normalize(value)
        else:
            matched = observed == value
        if operator == "ne":
            matched = not matched
        state = SATISFIED if matched else VIOLATED

    required_value = str(value).lower() if isinstance(value, bool) else value
    result = {
        "name": name,
        "required": f"{OPERATOR_TEXT[operator]} {required_value}",
        "observed": observed,
        "state": state,
        "source": source,
    }
    if basis and state != UNKNOWN:
        # Not written by the seller: the answer has to say where the figure comes from.
        result["basis"] = basis
    return result

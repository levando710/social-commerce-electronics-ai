import json
import re
from math import isfinite
from pathlib import Path

from search.constraints import GB_PER_TB, LABELED_PRICE, NUMBER, SPEC_LABELS, STANDALONE_PRICE, _money, normalize


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "config" / "warnings.json").read_text(encoding="utf-8"))
LABELS = {"ramGb": "RAM", "storageGb": "Bộ nhớ", "screenInch": "Kích thước màn hình", "batteryHealth": "Sức khỏe pin"}
CAPACITY = r"(?<![\w.,])(?P<amount>" + NUMBER + r")\s*(?P<unit>tb|gb)\b"
CAPACITY_LABELS = {key: SPEC_LABELS[key][0] for key in ("ramGb", "storageGb")}
SCREEN = rf'''(?<![\w.,])({NUMBER})[\s-]*(?:inches|inch|["″])(?!\w)'''
OPTIONS = re.compile(r"\d\s*[/+–-]\s*\d|\b(?:hoac|or|tuy chon|options?)\b")


def _capacity(match: re.Match) -> float:
    scale = GB_PER_TB if match["unit"] == "tb" else 1
    return float(match["amount"].replace(",", ".")) * scale


def _capacities(text: str, category: str | None) -> dict[str, set[float]]:
    matches = list(re.finditer(CAPACITY, text))
    assigned = {"ramGb": set(), "storageGb": set()}
    unassigned = []
    # Match each label once so "RAM 8GB SSD 512GB" cannot assign the RAM to SSD.
    labels = [
        (match, field) for field, pattern in CAPACITY_LABELS.items()
        for match in re.finditer(rf"\b(?:{pattern})\b", text)
    ]
    claimed = set()
    for match in matches:
        value = _capacity(match)
        for label, field in labels:
            if label.end() in claimed or label.end() > match.start():
                continue
            if re.fullmatch(r"[\s:=]*", text[label.end():match.start()]):
                assigned[field].add(value)
                claimed.add(label.end())
                break
        else:
            unassigned.append(match)

    ambiguous = []
    for match in unassigned:
        for label, field in labels:
            if label.end() not in claimed and label.start() >= match.end() and not text[match.end():label.start()].strip():
                assigned[field].add(_capacity(match))
                claimed.add(label.end())
                break
        else:
            ambiguous.append(_capacity(match))

    if ambiguous:
        if (
            assigned["storageGb"]
            or category == "dien-thoai" and not labels
            and all(value >= CONFIG["unlabeledPhoneStorageMinimumGb"] for value in ambiguous)
        ):
            assigned["storageGb"].update(ambiguous)
        else:
            # A second unlabeled capacity might be another option.
            return {}
    return assigned


def _claims(text: str, category: str | None) -> dict[str, set[float]]:
    claims = _capacities(text, category)
    claims["screenInch"] = {float(value.replace(",", ".")) for value in re.findall(SCREEN, text)}
    prices = list(STANDALONE_PRICE.finditer(text))
    if len(prices) == 1:
        match = LABELED_PRICE.search(text)
        if match and match["unit"] and match["upper"] is None and match["lower"] is None:
            value = _money(match["amount"], match["unit"])
            if value is not None:
                claims["price"] = {value}
    return claims


def listing_warnings(post: dict) -> list[dict]:
    category = post.get("categorySlug")
    bounds = CONFIG["categories"].get(category, {})
    specs = post.get("specs", {})
    claims = {}
    texts = [normalize(post.get(field) or "") for field in ("title", "model")]
    if not any(OPTIONS.search(text) for text in texts):
        for text in texts:
            for name, values in _claims(text, category).items():
                claims.setdefault(name, set()).update(values)
    warnings = []
    for name, label in LABELS.items():
        value = specs.get(name)
        if type(value) is not int and (type(value) is not float or not isfinite(value)):
            continue
        limits = CONFIG["batteryHealthPercent"] if name == "batteryHealth" else bounds.get(name)
        recorded = claims.get(name, set())
        tolerance = CONFIG["screenToleranceInch"] if name == "screenInch" else 0
        reason = None
        if limits and not limits[0] <= value <= limits[1]:
            reason = f"{label} nằm ngoài khoảng thông thường"
        elif name == "batteryHealth" and post.get("condition") == "NEW" and value < CONFIG["newBatteryMinimumPercent"]:
            reason = f"{label} thấp so với tình trạng mới"
        elif len(recorded) == 1:
            claim = next(iter(recorded))
            # Titles round screen sizes down: "15 inch" is the usual way to name a 15.6 inch laptop.
            above = 1 - tolerance if name == "screenInch" and float(claim).is_integer() else tolerance
            if isfinite(claim) and not claim - tolerance <= value <= claim + above:
                reason = f"{label} trong tiêu đề hoặc mẫu máy khác thông số đã nhập"
        if reason:
            warnings.append({"field": f"specs.{name}", "message": f"{reason}, cần kiểm tra lại."})
    price = post.get("price")
    if price is not None:
        if price < bounds.get("minimumPriceVnd", 0):
            warnings.append({"field": "price", "message": "Mức giá rất thấp so với danh mục, cần kiểm tra lại."})
        elif claims.get("price") and len(claims["price"]) == 1 and price not in claims["price"]:
            warnings.append({"field": "price", "message": "Giá trong tiêu đề hoặc mẫu máy khác giá đã nhập, cần kiểm tra lại."})
    return warnings

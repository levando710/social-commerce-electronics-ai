"""Conservative accessory/device constraints: maker differs from compatible platform."""
from __future__ import annotations

import re

from conversation_state import catalog_facts, constraint_verdict, contains, next_plan, normalize, parse_turn
from query_understanding import BRAND_ALIASES

PASSIVE = {"case", "screen_protector", "mount"}
COMPATIBLE = PASSIVE | {"charger", "cable", "headphones"}
PATTERNS = {
    "screen_protector": r"\b(?:screen protector|tempered glass|cuong luc|mieng dan)\b",
    "case": r"\b(?:case|cases|cover|pouch|holster|op lung|bao da)\b",
    "power_bank": r"\b(?:power bank|portable charger|sac du phong)\b",
    "charger": r"\b(?:charger|charging adapter|wall adapter|wireless charging|bo sac|cu sac)\b",
    "cable": r"\b(?:cable|cord|charging wire|cap sac|day sac)\b",
    "mount": r"\b(?:mount|phone holder|phone stand|gia do)\b",
    "headphones": r"\b(?:headphones|earbuds|earphones|headset|tai nghe)\b",
    "battery": r"\b(?:(?:replacement|spare) battery|battery for|pin thay the)\b",
    "storage_device": r"\b(?:flash drive|memory card|micro sd|microsd|ssd|hard drive|the nho)\b",
}


def product_types(text):
    text = normalize(text)
    text = re.sub(r"\bin case\b", "", text)
    types = [kind for kind, pattern in PATTERNS.items() if re.search(pattern, text)]
    if types:
        # "case-friendly screen protector" is not itself a phone case.
        if "screen_protector" in types and re.search(r"\bcase[ -]friendly\b", text):
            types.remove("case")
        return types
    if re.search(r"\b(?:laptop|notebook|macbook)\b", text):
        return ["laptop"]
    if re.search(r"\b(?:tablet|ipad|may tinh bang)\b", text):
        return ["tablet"]
    if re.search(r"\b(?:phone|smartphone|iphone|galaxy|pixel|nokia|dien thoai)\b", text):
        return ["phone"]
    return []


def model_names(text):
    value = normalize(text).replace("-", " ")
    patterns = (r"\biphone\s*\d{1,2}(?:\s*(?:pro\s*max|pro|mini|plus))?\b",
                r"\bgalaxy\s*(?:s\d{1,2}|a\d{1,2}|note\s*\d{1,2})(?:\s*(?:ultra|plus|fe|\+))?\b",
                r"\bpixel\s*\d{1,2}(?:\s*(?:pro|xl|a))?\b")
    result = []
    for pattern in patterns:
        for match in re.finditer(pattern, value):
            model = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", match.group(0))
            model = re.sub(r"\s+", " ", model).strip()
            model = model.replace("promax", "pro max")
            result.append(model)
    return sorted(set(result))


def brands_in(text):
    return [brand for brand, aliases in BRAND_ALIASES.items() if any(contains(text, alias) for alias in aliases)]


def connectors(text):
    text = normalize(text)
    return [key for key, pattern in {"usb_c": r"\b(?:usb[ -]?c|type[ -]?c)\b", "lightning": r"\blightning\b",
        "micro_usb": r"\bmicro[ -]?usb\b", "usb_a": r"\busb[ -]?a\b"}.items() if re.search(pattern, text)]


def connected_facts(doc):
    facts = catalog_facts(doc)
    details = doc.get("details") or {}
    title = str(doc.get("title") or "")
    kinds = product_types(title)
    maker = str(details.get("Brand") or details.get("Manufacturer") or "").strip()
    facts["brands"] = brands_in(maker) if maker else []
    facts["manufacturer_name"] = normalize(maker) if maker else None
    facts["product_types"] = kinds
    compatibility = " ".join(str(details.get(k) or "") for k in ("Compatible Phone Models", "Compatible Devices"))
    if set(kinds) & COMPATIBLE:
        # The title is an explicit product claim, not a review-derived compatibility guess.
        compatibility += " " + title
    facts["compatibility_models"] = model_names(compatibility)
    facts["compatibility_brands"] = brands_in(compatibility)
    facts["connectors"] = connectors(" ".join(str(details.get(k) or "") for k in ("Connector Type", "Connectivity Technology")) + " " + title)
    if set(kinds) & PASSIVE:
        for key in ("storage_gb", "ram_gb", "battery_mah", "network"):
            facts[key] = None  # Device names on a passive cover are not its own hardware.
    facts["source"] = "explicit product title/specs; manufacturer and compatibility separated; no review inference"
    return facts


class ProductQueryPlanner:
    def __init__(self, documents):
        self.makers = sorted({normalize((d.get("details") or {}).get("Brand") or "") for d in documents}
            - {"", "generic", "unknown", "good", "new", "case", "phone", "mobile", "smartphone", "one", "any", "just", "need", "for", "from", "with", "clear", "black", "blue"}, key=len, reverse=True)

    def __call__(self, query, previous=None):
        plan = next_plan(query, previous)
        constraints = plan["constraints"]
        old = (previous or {}).get("constraints", {}) if not plan["reset"] else {}
        types = product_types(query)
        # Device names in an accessory follow-up retain the accessory context.
        explicit_accessory = [kind for kind in types if kind in PATTERNS]
        device_word = re.search(r"\b(?:phone|smartphone|dien thoai|tablet|laptop|notebook)\b", normalize(query))
        for_word = re.search(r"\b(?:for|cho)\b", normalize(query))
        explicit_device = device_word and (for_word is None or device_word.start() < for_word.start())
        if explicit_accessory:
            constraints["product_type"] = explicit_accessory[0]
        elif types and (explicit_device or not (old.get("product_type") in COMPATIBLE and not plan["reset"])):
            constraints["product_type"] = types[0]
        if constraints.get("product_type") != old.get("product_type"):
            constraints.pop("manufacturer_names", None)
            constraints.pop("connectors", None)
        kind = constraints.get("product_type")
        updates, _ = parse_turn(query)
        models = model_names(query)
        platform = updates.get("brands", [])
        manufacturers = [m for m in self.makers if len(m) >= 3 and contains(query, m)
                         and (not brands_in(m) or kind not in COMPATIBLE or contains(query, "by " + m) or contains(query, m + " branded"))]
        if manufacturers:
            constraints["manufacturer_names"] = [manufacturers[0]]
        if kind in COMPATIBLE:
            if platform:
                if set(platform) != set(old.get("compatibility_brands", [])):
                    constraints.pop("compatibility_models", None)
                constraints["compatibility_brands"] = platform
            if models:
                constraints["compatibility_models"] = models
            constraints.pop("brands", None); constraints.pop("model_terms", None)
            if kind in PASSIVE:
                for key in ("storage_gb", "ram_gb", "battery_mah", "network"):
                    if key in constraints:
                        constraints["compatibility_" + key] = constraints.pop(key)
        else:
            for key in list(constraints):
                if key.startswith("compatibility_"):
                    constraints.pop(key)
        if connectors(query):
            constraints["connectors"] = connectors(query)
        # Preserve the user's words; append only carried explicit constraints.
        extra = [kind or ""] + constraints.get("compatibility_models", []) + constraints.get("manufacturer_names", [])
        plan.update(source="product_constraints_v1", query_rewrite=" ".join(dict.fromkeys([query] + [x for x in extra if x])),
                    constraints=constraints, filters=constraints)
        return plan


def connected_verdict(facts, constraints):
    result = constraint_verdict(facts, constraints)
    unknown, failures = result["unknown"], result["violations"]
    kind = constraints.get("product_type")
    if kind:
        if not facts["product_types"]:
            unknown.append("product_type")
        elif kind not in facts["product_types"]:
            failures.append("product_type")
    for key in ("manufacturer_names", "compatibility_models", "compatibility_brands", "connectors"):
        required = constraints.get(key)
        if not required:
            continue
        observed = [facts["manufacturer_name"]] if key == "manufacturer_names" and facts["manufacturer_name"] else facts.get(key, [])
        if not observed:
            unknown.append(key)
        else:
            matches = set(required) <= set(observed) if key == "connectors" else bool(set(required) & set(observed))
            if not matches:
                failures.append(key)
    for key in constraints:
        if key in ("compatibility_storage_gb", "compatibility_ram_gb", "compatibility_battery_mah", "compatibility_network"):
            unknown.append(key)
    return {"eligible": not failures and not unknown, "violations": failures, "unknown": unknown}

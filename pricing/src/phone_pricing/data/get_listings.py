"""Collect public laptop/headphone listings; no training and no seller payload storage.

Raw CSVs retain flagged listings. Separate balanced CSVs contain only quality-clean
rows, with a hard brand-bucket ceiling and explicit model-diversity exceptions.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import random
import re
import sqlite3
import statistics
import time
import unicodedata

import requests

from phone_pricing.common.project_paths import RAW_DATA_DIR, configure_utf8_output

API_URL = "https://gateway.chotot.com/v1/public/ad-listing"
SCHEMA_VERSION = 1
STREAM_PLAN_VERSION = 2
PAGE_SIZE = 50
OFFSET_CAP = 10000
REQUEST_TIMEOUT_SECONDS = 20
DEFAULT_DELAY_SECONDS = 1.5
DEFAULT_MAX_REQUESTS = 1000
DEFAULT_MAX_MINUTES = 60
MAX_HTTP_ATTEMPTS = 3
MAX_BACKOFF_SECONDS = 60
HTTP_OK = 200
HTTP_UNAUTHORIZED = 401
HTTP_FORBIDDEN = 403
HTTP_NOT_FOUND = 404
HTTP_RATE_LIMITED = 429
HTTP_SERVER_ERROR_START = 500
MIN_REDACT_NAME_CHARS = 4
NEGATION_CONTEXT_CHARS = 70
MIN_PRICED_PRODUCT_LINES = 3
PRICED_LINE_PREFIX_CHARS = 90
MIN_BRAND_ROWS = 300
BRAND_CAP = 0.20
MODEL_CAP = 0.10
MODEL_MEDIAN_MIN_ROWS = 5
MODEL_PRICE_FACTOR = 5
PRIVACY_RECHECK_UNAVAILABLE = "source_unavailable_for_recheck"
RANDOM_SEED = 20261128
MAX_LABEL_LOOKUPS = 40
GB_PER_TB = 1024
MILLISECONDS_PER_SECOND = 1000
SECONDS_PER_MINUTE = 60
RAW_LIMITS = {"laptop": 10000, "headphones": 5000}
CLEAN_TARGETS = {"laptop": 8000, "headphones": 4000}
MINIMUM_CLEAN_ROWS = {"laptop": 4000, "headphones": 1500}
MAX_EMPTY_PAGES = 2
MIN_LAPTOP_SCREEN_INCH = 10
MAX_LAPTOP_SCREEN_INCH = 21
RAM_SHORTHAND_GB = {2, 4, 6, 8, 12, 16, 18, 24, 32, 36, 48, 64, 96}
MIN_SHORTHAND_STORAGE_GB = 64
OVERSAMPLE_FACTOR = 1.3
HEADPHONE_CATEGORY = 5020
LAPTOP_CATEGORY = 5030
HEADPHONE_SUBTYPE = 4
ACCESSORIES_CATEGORY = 5060
PRICE_LIMITS = {"laptop": (500000, 150000000), "headphones": (30000, 30000000)}
PLACEHOLDER_PRICES = {1, 10, 100, 1000, 12345, 123456, 1234567, 12345678, 123456789}
FLAGS = ("is_accessory", "is_broken", "is_wanted", "is_suspected_fake", "price_suspicious")
COMMON_FIELDS = (
    "ad_id", "subject", "body", "price", "brand", "brand_source", "model", "condition",
    "warranty", "warranty_months", "origin", "region", "listed_at", "scraped_at", "query",
)
EXTRA_FIELDS = {
    "laptop": ("cpu", "ram_gb", "storage_gb", "storage_type", "gpu", "screen_inch", "resolution", "year", "battery_note"),
    "headphones": ("type", "connectivity", "noise_cancelling", "battery_hours", "has_box"),
}
AUDIT_FIELDS = ("source_parameters", "flag_reasons", "selected_for_training")
PARAMETER_FIELDS = ("pc_brand", "pc_model", "pc_cpu", "pc_ram", "pc_drive_capacity", "pc_drive_type", "pc_vga",
                    "laptop_screen_size", "auvi_brand", "auvi_type", "elt_condition", "elt_warranty", "elt_origin")
LAPTOP_TARGETS = {"Dell": 1400, "HP": 1000, "Lenovo": 1200, "Asus": 1000, "Acer": 800,
                  "Apple": 1400, "MSI": 500, "LG": 20, "Microsoft": 300, "other": 380}
HEADPHONE_TARGETS = {"Apple": 700, "Sony": 550, "JBL": 450, "Samsung": 350, "Bose": 350,
                     "Sennheiser": 300, "Anker": 350, "Xiaomi": 100, "Marshall": 100, "Beats": 300, "other": 450}
MODEL_QUERIES = {
    "Dell": ("Latitude", "Inspiron", "Precision", "Vostro", "XPS"),
    "HP": ("EliteBook", "ProBook", "Pavilion", "ZBook", "Victus"),
    "Lenovo": ("ThinkPad", "IdeaPad", "Legion", "LOQ"),
    "Asus": ("Vivobook", "TUF", "ROG", "ExpertBook", "Zenbook"),
    "Acer": ("Aspire", "Swift", "Nitro", "Predator"),
    "Apple": ("MacBook Air", "MacBook Pro"),
    "MSI": ("Katana", "Cyborg", "Modern", "GF"),
    "LG": ("Gram",), "Microsoft": ("Surface Pro", "Surface Laptop"),
}
HEADPHONE_QUERIES = {
    "Apple": ("AirPods", "AirPods Pro", "AirPods Max"), "Sony": ("WH", "WF", "Inzone"),
    "JBL": ("Tune", "Live", "Wave"), "Samsung": ("Galaxy Buds",),
    "Bose": ("QuietComfort", "Ultra", "SoundSport"), "Sennheiser": ("Momentum", "HD", "CX"),
    "Anker": ("Soundcore", "Liberty", "Space"), "Xiaomi": ("Redmi Buds", "Buds"),
    "Marshall": ("Major", "Monitor", "Motif", "Minor"), "Beats": ("Solo", "Studio", "Fit", "Powerbeats"),
}
# Codes were observed in the live stage-one survey, not guessed.
REGION_CODES = (None, 12000, 13000, 3017, 2011, 2013, 5027, 4019, 6040)
GENERIC_LABELS = {"", "khac", "hang khac", "unknown", "dang cap nhat", "nuoc khac"}
GENERIC_MODELS = GENERIC_LABELS | {"macbook", "macbook pro", "macbook air", "airpods", "airpod", "tai nghe", "laptop"}
ALIASES = {
    "Apple": ("apple", "macbook", "airpods", "airpod", "earpods"),
    "Dell": ("dell", "alienware"), "HP": ("hp", "hewlett packard"),
    "Lenovo": ("lenovo", "thinkpad"), "Asus": ("asus", "asustek"), "Acer": ("acer",),
    "MSI": ("msi",), "LG": ("lg",), "Microsoft": ("microsoft", "surface"),
    "Sony": ("sony",), "JBL": ("jbl",), "Samsung": ("samsung", "galaxy buds"),
    "Bose": ("bose",), "Sennheiser": ("sennheiser",), "Anker": ("anker", "soundcore"),
    "Xiaomi": ("xiaomi", "redmi"), "Marshall": ("marshall",), "Beats": ("beats", "powerbeats"),
    "Huawei": ("huawei",), "Gigabyte": ("gigabyte", "aorus"), "Toshiba": ("toshiba",),
    "Panasonic": ("panasonic",), "Razer": ("razer",), "Honor": ("honor",), "NEC": ("nec",),
    "Audio-Technica": ("audio technica", "audio-technica"), "Edifier": ("edifier",),
    "Shokz": ("shokz", "aftershokz"), "HyperX": ("hyperx",), "OPPO": ("oppo",),
    "Jabra": ("jabra",), "AKG": ("akg",), "Ugreen": ("ugreen",), "Logitech": ("logitech",),
    "FIIL": ("fiil",), "SoundPEATS": ("soundpeats",), "Havit": ("havit",),
    "Baseus": ("baseus",), "Philips": ("philips",), "FiiO": ("fiio",),
    "EarFun": ("earfun",), "Koss": ("koss",), "Remax": ("remax",), "Audeze": ("audeze",),
    "Maxell": ("maxell",), "JLab": ("jlab",), "Aukey": ("aukey",),
    # Additional literal brand names observed in the collected generic-brand titles.
    "Nothing": ("nothing",), "Shure": ("shure",), "KZ": ("kz",),
    "Bang & Olufsen": ("bang & olufsen", "b&o", "b & o"),
    "Bowers & Wilkins": ("bowers & wilkins", "b&w"), "Skullcandy": ("skullcandy",),
    "Roland": ("roland",), "Dewalt": ("dewalt",), "AVIOT": ("aviot",),
    "Denon": ("denon",), "Moondrop": ("moondrop",), "1MORE": ("1more",),
    "JVC": ("jvc", "victor"), "SoundMAX": ("soundmax",), "Dareu": ("dareu",),
    "SteelSeries": ("steelseries",), "Harman Kardon": ("harman kardon",),
    "Turtle Beach": ("turtle beach",), "Jaybird": ("jaybird",), "Letshuoer": ("letshuoer", "letshouer"),
    "Blaupunkt": ("blaupunkt",), "Cleer": ("cleer",), "WiWu": ("wiwu",), "Vention": ("vention",),
    "Hoco": ("hoco",), "Elecom": ("elecom",), "Corsair": ("corsair",),
}
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", re.I)
URL = re.compile(r"(?:https?://|www\.)\S+|(?:facebook\.com|fb\.com|fb\.me|zalo\.me|zalo\.com)/?\S*", re.I)
PHONE = re.compile(r"(?<!\w)(?:\+?84|0)(?:[\s().-]*\d){8,10}(?!\d)")
CONTACT_HANDLE = re.compile(r"\b(?:zalo|facebook|fb)\s*[:=]\s*@?[\w.-]+", re.I)
ADDRESS_LINE = re.compile(
    r"(?:\b(?:dia chi|dia diem|d/c)\b|\bdc\s*[:=]|mua hang truc tiep|(?:mua|lay|xem|giao dich) (?:may )?tai|"
    r"xem va lay truc tiep|xem tai|minh o|em o|\be o\b|\b(?:phuong|quan)\s+\d{1,2}\b|\bchung cu\s+\S|\b(?:hem|ngo)\s+\d|"
    r"\b(?:p|q|tp)\.\s*[a-z0-9]|\bso\s+\d+\s*,\s*[a-z]|\b\d+[a-z]?\s+(?:duong|pho)\b|"
    r"^\s*\d+(?:/\d+)+\s+(?!gb\b|tb\b|ram\b|ssd\b)[a-z])", re.I | re.M,
)
ADDRESS_ACCENTED = re.compile(r"\b(?:qu\u1eadn|ph\u01b0\u1eddng)\s+\S", re.I)
ACCESSORY_HEAD = re.compile(
    r"^(?:(?:ban|thanh ly|can ban)\s+)?(?:(?:combo|bo|pair)\s+)?(?:op\b|case\b|bao da\b|hop (?:sac|dung)\b|dock\b|doc sac\b|dem tai\b|"
    r"mut tai\b|nut tai\b|cap\b|cu cap\b|cu sac\b|day (?:sac|cap|tai nghe)\b|tai le\b|tai (?:trai|phai)\b|linh kien\b|"
    r"loa\b|mic\b|micro\b|dac\b|amp\b|ampli\b|gia (?:do|treo)\b|tui\b|vo\b|phu kien\b|gear\b|"
    r"ban phim\b|chuot\b|sac (?:du phong|cap)\b|de (?:sac|kep)\b|dung cu (?:ve sinh|sua chua)\b|"
    r"dau chuyen\b|adapter\b|dongle\b|chan de\b)"
)
ACCESSORY_LAPTOP = re.compile(
    r"^(?:(?:ban|thanh ly|can ban)\s+)?(?:pin\b|sac\b|adapter\b|ram\b|ssd\b|hdd\b|o cung\b|"
    r"main\b|mainboard\b|ban phim\b|man hinh roi\b|tui\b|vo\b|linh kien\b|mac mini\b|mini pc\b|"
    r"may tinh de ban\b|case\b|pc\s+bo\b)"
)
BROKEN = re.compile(r"\b(?:hong|ban xac|xac (?:may|laptop|tai nghe)|hu (?:main|pin|loa|man|mot tai|1 tai)|chet nguon|khong len nguon|liet|soc man|man soc|"
                    r"vo man|man vo|nut man|be man|mat ket noi|re mot ben|pin chet|loi)\b")
FAKE = re.compile(r"\b(?:rep|replica)(?=\b|\d)|\b(?:like\s*auth|super\s*fake|fake|hang nhai|hang gia)\b|\b1\s*:\s*1\b")
NEGATIVE_PREFIX = re.compile(r"(?:khong|ko|k|chua|khong phai|khong co|khong he|chua tung|khong bao gio)(?:\s+(?:bi|co|he|phai|la|hu|lo|mot|1)){0,3}\s*$")
HYPOTHETICAL = re.compile(r"\b(?:neu|bao test|bao hanh|loi hoan tien|loi (?:la )?doi|doi tra|kiem tra loi|hoan tien.*khi)\b")
SERVICE_CONTEXT = re.compile(r"\b(?:nhan sua|sua chua chuyen|dich vu sua|thu mua xac)\b")
NON_DEFECT_WORDS = {"l\u1ee3i": "benefit", "l\u00f5i": "core", "l\u1eddi": "speech", "l\u1ed9i": "swim",
                    "h\u1ed3ng": "pink", "h\u00f4ng": "side"}
NON_FAKE_WORDS = {"gi\u00e1": "price", "h\u00e3ng": "brand", "r\u00e9p": "reply"}
FAKE_DENIAL = re.compile(r"\b(?:noi\s+)?khong\s+(?:voi|ban(?: hang)?|chap nhan|su dung)\b")
FAKE_GUARANTEE = re.compile(r"\bneu\s+(?:phat hien|la|co hang|hang)\b")
SOFTWARE_FAKE = re.compile(r"^\s+(?:ip|gps|tai khoan|accounts?|(?:hang ngan\s+)?trinh duyet)\b")


def normalize(value):
    text = unicodedata.normalize("NFD", str(value or "").casefold().replace("\u0111", "d"))
    return "".join(char for char in text if not unicodedata.combining(char))


def compact(value):
    return " ".join(normalize(value).split())


def redact(value, ad=None):
    text = value if isinstance(value, str) else ""
    for pattern in (EMAIL, URL, PHONE, CONTACT_HANDLE):
        text = pattern.sub("[CONTACT_REMOVED]", text)
    for key in ("full_name", "account_name", "company_name", "address"):
        name = (ad or {}).get(key)
        if isinstance(name, str) and len(name.strip()) >= MIN_REDACT_NAME_CHARS:
            text = re.sub(re.escape(name.strip()), "[SELLER_INFO_REMOVED]", text, flags=re.I)
    lines = []
    for line in text.splitlines(keepends=True):
        match = ADDRESS_LINE.search(normalize(line))
        accented_match = ADDRESS_ACCENTED.search(line)
        starts = [accented_match.start()] if accented_match else []
        if match:
            # Most product lines need no per-character offset map.
            offsets = []
            for index, char in enumerate(line):
                offsets.extend([index] * len(normalize(char)))
            starts.append(offsets[match.start()])
        if starts:
            # Preserve the product prefix even when an address is appended to the title.
            line = line[:min(starts)] + "[ADDRESS_REMOVED]" + ("\n" if line.endswith("\n") else "")
        lines.append(line)
    return "".join(lines)


def quality_clean(row):
    return not any(str(row.get(flag, "")).lower() in {"true", "1"} for flag in FLAGS)


def training_eligible(row):
    return quality_clean(row) and json.loads(row["source_parameters"]).get("privacy_review") != PRIVACY_RECHECK_UNAVAILABLE


def explicit_matches(pattern, text):
    evidence = []
    # Accent folding alone conflates loi (fault/core/benefit/speech) and hong (broken/pink).
    text = unicodedata.normalize("NFC", text).casefold()
    if pattern is BROKEN:
        for word, replacement in NON_DEFECT_WORDS.items():
            text = re.sub(r"\b" + word + r"\b", replacement, text)
    if pattern is FAKE:
        for word, replacement in NON_FAKE_WORDS.items():
            text = re.sub(r"\b" + word + r"\b", replacement, text)
    for clause in re.split(r"[\n;!?]", normalize(text)):
        if pattern is BROKEN and SERVICE_CONTEXT.search(clause):
            continue
        for match in pattern.finditer(clause):
            before = clause[max(0, match.start() - NEGATION_CONTEXT_CHARS):match.start()]
            if pattern is FAKE:
                before = re.sub(r"\bhang\s*$", "", before)
                local_before = re.split(r"\b(?:nhung|tuy nhien)\b", clause[:match.start()])[-1]
                if FAKE_DENIAL.search(local_before) or FAKE_GUARANTEE.search(local_before):
                    continue
                if match.group() == "rep" and re.match(r"\s+(?:nhanh|tin nhan|ib|inbox|mess|chat|zl|zalo)\b", clause[match.end():]):
                    continue
                if match.group() == "fake" and SOFTWARE_FAKE.match(clause[match.end():]):
                    continue
                if re.fullmatch(r"1\s*:\s*1", match.group()) and re.search(r"\b(?:bao hanh|bh|doi)\b", clause):
                    continue
            if NEGATIVE_PREFIX.search(before):
                continue
            if match.group() == "loi" and HYPOTHETICAL.search(clause):
                continue
            evidence.append(match.group())
    return sorted(set(evidence))


def title_brand(title):
    text = normalize(title)
    text = re.split(r"\b(?:danh cho|tuong thich|compatible|for iphone|cho iphone|cho samsung)\b", text)[0]
    matches = [(match.start(), brand) for brand, aliases in ALIASES.items()
               for alias in aliases for match in re.finditer(r"\b" + re.escape(alias) + r"\b", text)]
    return min(matches)[1] if matches else ""


def canonical_brand(label):
    folded = compact(label)
    for brand, aliases in ALIASES.items():
        if folded == compact(brand) or folded in aliases:
            return brand
    return str(label).strip() if folded not in GENERIC_LABELS else ""


def source_identifier(value):
    text = str(value or "")
    return text if re.fullmatch(r"[1-9]\d*", text) else ""


def parse_number(label, *, units=False):
    pattern = r"(\d+(?:[.,]\d+)?)\s*(gb|tb)?" if units else r"(\d+(?:[.,]\d+)?)"
    match = re.fullmatch(pattern, normalize(label).strip())
    if not match:
        return ""
    value = float(match[1].replace(",", "."))
    if units and match[2] == "tb":
        value *= GB_PER_TB
    return int(value) if value.is_integer() else value


def unique_value(values, conflicts, field):
    values = {value for value in values if value != "" and value is not None}
    if len(values) > 1:
        conflicts[field] = sorted(values, key=str)
        return ""
    return next(iter(values), "")


def model_name(group, title, source_label=""):
    text = normalize(title)
    if group == "laptop":
        patterns = (
            r"mac\s*book\s+(?:air|pro|neo)(?:\s+(?:m[1-9](?:\s+(?:pro|max))?|20\d{2}))?",
            r"(?:latitude|precision|vostro|inspiron|elitebook|probook|zbook|thinkpad|ideapad|"
            r"vivobook|expertbook|zenbook|aspire|swift|nitro|predator|katana|cyborg|modern|"
            r"legion|loq|gram|surface\s+(?:pro|laptop))\s*[a-z0-9.-]*\d[a-z0-9.-]*"
            r"(?:\s+(?:\d{4}|pro|slim|carbon|yoga|gen\s*\d+|g\d{1,2}))?",
            r"\b(?:an\d{3}-\d{2}|[a-z]\d{4}[a-z]{0,3}|[a-z]\d{3}[a-z]{0,3})\b",
        )
    else:
        patterns = (
            r"air\s*pods?\s*(?:pro\s*[1-9]?|max|[1-9])?(?:\s+(?:anc|lightning|usb[ -]?c))?",
            r"(?:wf|wh)[ -]?(?:1000xm\d|[a-z]?\d{2,4}[a-z]?)",
            r"(?:(?:galaxy|redmi)\s*)?buds\s*(?:[1-9]\s*(?:pro|plus)?|pro|plus|live|core|fe)?",
            r"(?:quietcomfort|momentum|sound[s]?port|ultra open|major|monitor|motif|minor|"
            r"liberty|space|solo|studio|fit|powerbeats|tune|live|wave|enco|freebuds)\s*"
            r"(?:[a-z]+\s+)?[a-z0-9][a-z0-9+.-]*(?:\s+(?:pro|ultra|ii|iii|iv|v|tws))?",
            r"\b(?:ath-[a-z0-9-]+|hd\s*\d{3}|cx\s*\d{2,3}|[a-z]{1,4}-\d{2,4}[a-z]*)\b",
        )
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            value = re.sub(r"\s+", " ", match.group()).strip(" -")
            if group == "headphones":
                value = re.sub(r"^(wf|wh)[ -]?(?=\d)", r"\1-", value)
                value = re.sub(r"^air\s*pods?", "airpods", value)
                value = re.sub(r"airpods(?=pro|max)", "airpods ", value)
                value = re.sub(r"(airpods|pro)(?=\d)", r"\1 ", value)
            # Generic product families are allowed but not invented unique SKUs.
            return value
    return "" if compact(source_label) in GENERIC_LABELS | {"dong khac"} else str(source_label).strip()


def bool_feature(positive, negative, text):
    no = bool(re.search(negative, text))
    yes = bool(re.search(positive, re.sub(negative, " ", text)))
    return "" if yes == no else yes


def text_features(group, title, body, labels, conflicts):
    text = normalize(title + "\n" + body)
    if group == "headphones":
        open_fit = re.search(r"\b(?:open[ -]ear|kep vanh|dan truyen xuong|bone conduction)\b", text)
        types = [] if open_fit else [value for pattern, value in (
            (r"\b(?:chup tai|over[ -]ear|on[ -]ear)\b", "ch\u1ee5p tai"),
            (r"\b(?:nhet tai|in[ -]ear)\b", "nh\u00e9t tai"),
            (r"\b(?:deo co|vong co|neckband)\b", "\u0111eo c\u1ed5"),
        ) if re.search(pattern, text)]
        wired = bool(explicit_matches(re.compile(r"\b(?:co day|wired|jack 3[.,]5|cong lightning|earpods lightning)\b"), text))
        wireless = bool(explicit_matches(re.compile(r"\b(?:khong day|wireless|bluetooth)\b"), text))
        has_box = bool_feature(r"\b(?:full\s*box|con hop(?! sac)|du hop|nguyen hop)\b", r"\b(?:no\s*box|khong (?:con )?hop|mat hop)\b", text)
        no_anc = bool(re.search(r"\b(?:non[ -]anc|khong (?:co )?chong on|khong (?:co )?anc)\b", text))
        anc = bool(re.search(r"\b(?:anc|chong on chu dong|active noise cancel(?:l)?ing)\b", text))
        hours = []
        for match in re.finditer(r"\b(?:pin|nghe lien tuc|thoi luong pin)\s*(\d+(?:[.,]\d+)?)\s*(?:h\b|gio\b|tieng\b|hours?\b)", text):
            prefix = re.split(r"[,;\n.!]", text[:match.start()])[-1]
            if not re.search(r"\b(?:hop|case)\b", prefix):
                hours.append(float(match[1].replace(",", ".")))
        return {"type": unique_value(types, conflicts, "type"),
                "connectivity": "wired+wireless" if wired and wireless else "wired" if wired else "wireless" if wireless else "",
                "noise_cancelling": False if no_anc else True if anc else "",
                "battery_hours": unique_value(hours, conflicts, "battery_hours"), "has_box": has_box}
    ram = [parse_number(labels.get("pc_ram", ""), units=True)]
    storage = [parse_number(labels.get("pc_drive_capacity", ""), units=True)]
    for match in re.finditer(r"\bram\s*[:=-]?\s*(\d+)\s*(?:gb|g\b)", text):
        ram.append(int(match[1]))
    for match in re.finditer(r"\b(?:ssd|hdd|o cung|storage)\s*[:=-]?\s*(\d+(?:[.,]\d+)?)\s*(gb|g\b|tb)", text):
        storage.append(parse_number(match[1] + ("tb" if match[2] == "tb" else "gb"), units=True))
    shorthand = re.search(r"(?<![\d/])(\d{1,2})\s*(?:gb|g)?\s*/\s*(\d{1,4})\s*(tb|gb|g)?(?![\d/])", normalize(title))
    if shorthand:
        ram_value = int(shorthand[1])
        storage_value = int(shorthand[2]) * (GB_PER_TB if shorthand[3] == "tb" else 1)
        if ram_value in RAM_SHORTHAND_GB and storage_value >= MIN_SHORTHAND_STORAGE_GB:
            ram.append(ram_value)
            storage.append(storage_value)
    screen = [float(match[1].replace(",", ".")) for match in re.finditer(
        r"(?<![\d.-])(\d{1,2}(?:[.,]\d)?)\s*(?:inch\b|in\b|[\"'\u2019\u2032])", normalize(title))]
    if not screen:
        screen = [float(match[1].replace(",", ".")) for match in re.finditer(
            r"\b(?:man hinh|man|screen|display)\s*[:=-]?\s*(\d{1,2}(?:[.,]\d)?)\s*(?:inch\b|in\b|[\"'\u2019\u2032])", normalize(body))]
    screen = [value for value in screen if MIN_LAPTOP_SCREEN_INCH <= value <= MAX_LAPTOP_SCREEN_INCH]
    if not screen:
        value = re.fullmatch(r"(\d+(?:\.\d+)?)\s*inch", normalize(labels.get("laptop_screen_size", "")))
        if value:
            screen.append(float(value[1]))
    cpu = re.search(r"\b(?:i[3579][ -]?\d{4,5}[a-z]{0,3}|ryzen\s*[3579]\s*\d{4}[a-z]{0,3}|"
                    r"(?:core\s*)?ultra\s*[579][ -]?\d{3}[a-z]?|m[1-9](?:\s+(?:pro|max|ultra))?)\b", text)
    gpu = re.search(r"\b(?:rtx\s*\d{4}(?:\s*ti)?|gtx\s*\d{3,4}(?:\s*ti)?|mx\s*\d{3}|"
                    r"radeon\s+(?:rx\s*)?\d{3,4}[a-z]*|iris\s+xe|intel\s+uhd\s*\d*)\b", text)
    resolution = re.search(r"\b\d{3,4}\s*[x\u00d7]\s*\d{3,4}\b|\b(?:full\s*hd|fhd|qhd|uhd|4k|2k)\b", text)
    year = next((int(match[0]) for match in re.finditer(r"\b20\d{2}\b", normalize(title))
                 if not re.search(r"(?:bh|bao hanh|care)\s*$", normalize(title)[max(0, match.start() - 20):match.start()])), "")
    battery = next((line.strip() for line in body.splitlines() if re.search(r"\b(?:pin|battery)\b", normalize(line))), "")
    kinds = [kind for kind in ("SSD", "HDD", "eMMC") if re.search(r"\b" + kind.lower() + r"\b", text)]
    return {"cpu": cpu[0] if cpu else labels.get("pc_cpu", ""),
            "ram_gb": unique_value(ram, conflicts, "ram_gb"),
            "storage_gb": unique_value(storage, conflicts, "storage_gb"),
            "storage_type": "+".join(kinds) if kinds else labels.get("pc_drive_type", ""),
            "gpu": gpu[0] if gpu else labels.get("pc_vga", ""),
            "screen_inch": unique_value(screen, conflicts, "screen_inch"),
            "resolution": resolution[0] if resolution else "", "year": year, "battery_note": battery}


def extract_listing(group, ad, labels, query):
    title, body = redact(ad.get("subject"), ad), redact(ad.get("body"), ad)
    brand = canonical_brand(labels.get("pc_brand" if group == "laptop" else "auvi_brand", ""))
    brand_source = "param" if brand else "title"
    if not brand:
        brand = title_brand(title)
    if not brand:
        brand, brand_source = "unknown", "unknown"
    price = ad.get("price", "")
    if type(price) not in (int, float) or not math.isfinite(price):
        price = ""
    elif float(price).is_integer():
        price = int(price)
    text = normalize(title + "\n" + body)
    reasons, conflicts = {}, {}
    unambiguous_title = re.sub(r"\bc\u1eb7p\b", "pair", title, flags=re.I)
    product_title = re.sub(r"^[^\w]+", "", normalize(unambiguous_title)).strip()
    accessory = bool((ACCESSORY_LAPTOP if group == "laptop" else ACCESSORY_HEAD).search(product_title))
    if group == "headphones" and re.search(r"\b(?:mat (?:1|mot) (?:ben )?tai|mat hop sac|chi (?:ban |bao gom )?(?:hop sac|dock sac|tai trai|tai phai))\b", text):
        accessory = True
    headphone_subtype = str(ad.get("auvi_type")) == str(HEADPHONE_SUBTYPE) or compact(labels.get("auvi_type")) == "tai nghe"
    identity_text = normalize(title) if str(ad.get("category")) == str(ACCESSORIES_CATEGORY) else text
    if group == "headphones" and not headphone_subtype and not re.search(r"\b(?:tai\s*nghe|tainghe|headphones?|headsets?|earbuds?|earphones?|airpods?|earpods?)\b", identity_text):
        accessory = True
        reasons["is_accessory"] = ["not_identified_as_headphones"]
    if accessory:
        reasons.setdefault("is_accessory", ["accessory_or_incomplete_or_wrong_device"])
    broken, fake = explicit_matches(BROKEN, title + "\n" + body), explicit_matches(FAKE, title + "\n" + body)
    wanted = ad.get("type") == "k" or bool(re.match(r"\s*(?:can mua|thu mua|tim mua|mua xac)\b", normalize(title)))
    if broken:
        reasons["is_broken"] = broken
    if wanted:
        reasons["is_wanted"] = ["wanted_listing"]
    if fake:
        reasons["is_suspected_fake"] = fake
    low, high = PRICE_LIMITS[group]
    if price == "" or price <= 0 or price in PLACEHOLDER_PRICES or not low <= price <= high:
        reasons["price_suspicious"] = ["missing_placeholder_or_outside_absolute_range"]
    # Several explicitly priced products have no single regression target.
    priced_lines = re.findall(rf"(?m)^.{{0,{PRICED_LINE_PREFIX_CHARS}}}[:=]\s*\d+(?:[.,]\d+)?\s*(?:k|tr|trieu)\b", text)
    if len(priced_lines) >= MIN_PRICED_PRODUCT_LINES:
        reasons.setdefault("price_suspicious", []).append("multiple_priced_products")
    if group == "headphones" and (re.search(r"(?:\bva\b|\+)\s*(?:chuot|ban phim|dongle|loa|sac du phong)\b", normalize(title))
                                   or re.match(r"(?:bo|combo)\s+[2-9]\s+tai nghe\b", product_title)):
        reasons.setdefault("price_suspicious", []).append("multi_device_bundle_no_single_unit_price")
    warranty = labels.get("elt_warranty", "")
    warranty_match = re.search(r"\b(?:bao hanh|bh)\s*(\d{1,2})\s*(?:thang|th\b|t\b)", text)
    months = int(warranty_match[1]) if warranty_match else ""
    if not warranty_match and warranty:
        explicit_months = re.fullmatch(r"(?:bao hanh\s*)?(\d+)\s*thang", compact(warranty))
        months = int(explicit_months[1]) if explicit_months else ""
    if warranty_match and not warranty:
        warranty = warranty_match[0]
    if re.search(r"\b(?:het bao hanh|khong (?:con )?bao hanh)\b", text):
        warranty, months = "none", 0
    stamp = ad.get("list_time")
    try:
        listed_at = datetime.fromtimestamp(float(stamp) / MILLISECONDS_PER_SECOND, timezone.utc).isoformat() if stamp else ""
    except (TypeError, ValueError, OverflowError, OSError):
        listed_at = ""
    row = {field: "" for field in COMMON_FIELDS + EXTRA_FIELDS[group] + FLAGS + AUDIT_FIELDS}
    row.update(ad_id=source_identifier(ad.get("ad_id")) or source_identifier(ad.get("list_id")), subject=title, body=body, price=price,
               brand=brand, brand_source=brand_source, model=model_name(group, title, labels.get("pc_model", "")),
               condition=labels.get("elt_condition", ""), warranty=warranty, warranty_months=months,
               origin=labels.get("elt_origin", ""), region=ad.get("region_name") if isinstance(ad.get("region_name"), str) else "", listed_at=listed_at,
               scraped_at=datetime.now(timezone.utc).isoformat(), query=json.dumps(query, ensure_ascii=False, sort_keys=True),
               selected_for_training=False)
    row.update(text_features(group, title, body, labels, conflicts))
    for flag in FLAGS:
        row[flag] = flag in reasons
    source_codes = {field: ad[field] for field in PARAMETER_FIELDS if field in ad
                    and re.fullmatch(r"\d+", str(ad[field]))}
    row["source_parameters"] = json.dumps({"codes": source_codes, "labels": labels, "conflicts": conflicts,
        "listing_id": source_identifier(ad.get("list_id")), "category": source_identifier(ad.get("category"))}, ensure_ascii=False, sort_keys=True)
    row["flag_reasons"] = json.dumps(reasons, ensure_ascii=False, sort_keys=True)
    return row


def signature(row):
    title = " ".join(unicodedata.normalize("NFC", row["subject"]).casefold().split())
    return hashlib.sha256(json.dumps([title, row["price"], compact(row["model"])],
                                    ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


class CollectionStopped(RuntimeError):
    pass


class Client:
    def __init__(self, delay=DEFAULT_DELAY_SECONDS, max_requests=DEFAULT_MAX_REQUESTS, max_minutes=DEFAULT_MAX_MINUTES):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "DATN-Academic-Collection/1.0", "Accept": "application/json"})
        self.delay, self.max_requests = delay, max_requests
        self.deadline = time.monotonic() + max_minutes * SECONDS_PER_MINUTE
        self.last, self.requests = 0.0, 0
        self.timings = []

    def get(self, url, params=None):
        for attempt in range(MAX_HTTP_ATTEMPTS):
            if self.requests >= self.max_requests or time.monotonic() >= self.deadline:
                raise CollectionStopped("request_or_time_budget")
            time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
            self.requests += 1
            try:
                response = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
            except requests.RequestException:
                self.last = time.monotonic()
                if attempt + 1 == MAX_HTTP_ATTEMPTS:
                    raise CollectionStopped("network_error") from None
                time.sleep(min(2 ** attempt, MAX_BACKOFF_SECONDS))
                continue
            self.last = time.monotonic()
            self.timings.append(response.elapsed.total_seconds())
            if response.status_code in (HTTP_UNAUTHORIZED, HTTP_FORBIDDEN):
                raise CollectionStopped(f"http_{response.status_code}")
            if response.status_code == HTTP_RATE_LIMITED or response.status_code >= HTTP_SERVER_ERROR_START:
                wait = response.headers.get("Retry-After", "")
                wait = int(wait) if wait.isdigit() else 2 ** (attempt + 1)
                if attempt + 1 == MAX_HTTP_ATTEMPTS or wait > MAX_BACKOFF_SECONDS:
                    raise CollectionStopped(f"http_{response.status_code}")
                time.sleep(wait)
                continue
            if response.status_code != HTTP_OK:
                raise CollectionStopped(f"http_{response.status_code}")
            return response
        raise CollectionStopped("request_failed")

    def listings(self, params):
        response = self.get(API_URL, params)
        try:
            payload = response.json()
        except ValueError:
            raise CollectionStopped("invalid_listing_json") from None
        if not isinstance(payload, dict) or not isinstance(payload.get("ads"), list):
            raise CollectionStopped("unexpected_listing_schema")
        return payload

    def close(self):
        self.session.close()


class NextData(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside, self.parts = False, []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.inside = dict(attrs).get("id") == "__NEXT_DATA__"

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False

    def handle_data(self, text):
        if self.inside:
            self.parts.append(text)


def metadata_options(state):
    options = defaultdict(list)

    def visit(node, field=None, parent=None):
        if isinstance(node, dict):
            field = node.get("key", field)
            if "parent_param" in node:
                parent = (node["parent_param"], str(node["parent_option_id"]))
            if field and "id" in node and "value" in node:
                options[field].append({"id": str(node["id"]), "value": node["value"], "parent": parent})
            for key, value in node.items():
                if key in {"options", "toggles"}:
                    visit(value, field, parent)
        elif isinstance(node, list):
            for value in node:
                visit(value, field, parent)

    visit(state["dynamicFilter"]["filterConfig"]["params"])
    return dict(options)


class Codebook:
    def __init__(self, data, path=None):
        self.data, self.path = data, path
        self.lookups = 0

    @classmethod
    def load(cls, client, path):
        if path.exists():
            return cls(json.loads(path.read_text(encoding="utf-8")), path)
        data = {"schema": SCHEMA_VERSION, "options": {}, "extra": {}}
        for group, url in (("laptop", "https://www.chotot.com/mua-ban-laptop"),
                           ("headphones", "https://www.chotot.com/mua-ban-tivi-am-thanh")):
            parser = NextData()
            parser.feed(client.get(url).text)
            state = json.loads("".join(parser.parts))["props"]["initialState"]
            data["options"][group] = metadata_options(state)
        book = cls(data, path)
        book.save()
        return book

    def save(self):
        if self.path:
            atomic_json(self.path, self.data)

    def label(self, group, field, value, ad):
        if value is None:
            return ""
        for option in self.data["options"][group].get(field, []):
            parent = option.get("parent")
            if option["id"] == str(value) and (not parent or str(ad.get(parent[0])) == parent[1]):
                return "" if compact(option["value"]) in GENERIC_LABELS else option["value"]
        key = f"{group}:{field}:{value}"
        return self.data.get("extra", {}).get(key, "")

    def labels(self, group, ad, client=None):
        fields = PARAMETER_FIELDS
        # Condition filters use different codes from actual ad condition; never alias them.
        missing = [field for field in fields if field in ad and not self.label(group, field, ad[field], ad)
                   and f"{group}:{field}:{ad[field]}" not in self.data.get("extra", {})
                   and field not in self.data["options"][group]]
        if missing and client and ad.get("list_id") and self.lookups < MAX_LABEL_LOOKUPS:
            self.lookups += 1
            try:
                payload = client.get(f"{API_URL}/{ad['list_id']}").json()
            except CollectionStopped as exc:
                if str(exc) != f"http_{HTTP_NOT_FOUND}":
                    raise
                return {field: self.label(group, field, ad.get(field), ad) for field in fields if field in ad}
            self.data.setdefault("extra", {})
            for item in payload.get("parameters", []):
                field = item.get("id")
                if field in fields and field in ad:
                    label = str(item.get("value") or "")
                    self.data["extra"][f"{group}:{field}:{ad[field]}"] = "" if compact(label) in GENERIC_LABELS else label
            for field in missing:
                self.data["extra"].setdefault(f"{group}:{field}:{ad[field]}", "")
            self.save()
        return {field: self.label(group, field, ad.get(field), ad) for field in fields if field in ad}


def atomic_json(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def targets(group):
    return LAPTOP_TARGETS if group == "laptop" else HEADPHONE_TARGETS


def brand_bucket(group, brand):
    return brand if brand in targets(group) else "other"


def brand_codes(book, group):
    field = "pc_brand" if group == "laptop" else "auvi_brand"
    found = defaultdict(list)
    for option in book.data["options"][group].get(field, []):
        parent = option.get("parent")
        if parent and parent != ["auvi_type", str(HEADPHONE_SUBTYPE)] and parent != ("auvi_type", str(HEADPHONE_SUBTYPE)):
            continue
        brand = canonical_brand(option["value"])
        found[brand_bucket(group, brand)].append(option["id"])
    generic_codes = {option["id"] for option in book.data["options"][group].get(field, [])
                     if compact(option["value"]) in GENERIC_LABELS}
    if "other" in found:
        found["other"].sort(key=lambda value: value not in generic_codes)
    return found


def make_streams(book, group, brand):
    base = {"cg": LAPTOP_CATEGORY if group == "laptop" else HEADPHONE_CATEGORY,
            "limit": PAGE_SIZE, "st": "s,k"}
    if group == "headphones":
        base["auvi_type"] = HEADPHONE_SUBTYPE
    field = "pc_brand" if group == "laptop" else "auvi_brand"
    streams = []
    codes = brand_codes(book, group).get(brand, [])
    for region in REGION_CODES:
        for code in codes:
            params = dict(base, **{field: code})
            if region:
                params["region_v2"] = region
            streams.append(params)
    if group == "headphones" and brand == "other":
        # Observed auxiliary category: 146 keyword matches, including wrongly filed headphones.
        streams.append({"cg": ACCESSORIES_CATEGORY, "q": "tai nghe", "limit": PAGE_SIZE, "st": "s,k"})
    queries = MODEL_QUERIES if group == "laptop" else HEADPHONE_QUERIES
    if brand != "other":
        # Unfiltered title queries recover generic/mistagged brand parameters.
        for query in (brand,) + queries.get(brand, ()):
            params = dict(base, q=query if group == "laptop" else "tai nghe " + query)
            streams.append(params)
        if group == "headphones":
            # Search the parent audio category for headphones filed under another subtype.
            streams.append({key: value for key, value in dict(base, q="tai nghe " + brand).items()
                            if key != "auvi_type"})
    return streams


class Store:
    """Only allowlisted, contact-redacted product records enter persistent state."""

    def __init__(self, path):
        self.connection = sqlite3.connect(path)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS listings (
                category TEXT NOT NULL, ad_id TEXT NOT NULL, signature TEXT NOT NULL,
                payload TEXT NOT NULL, PRIMARY KEY(category, ad_id), UNIQUE(category, signature));
            CREATE TABLE IF NOT EXISTS streams (
                key TEXT PRIMARY KEY, offset INTEGER NOT NULL, empty_pages INTEGER NOT NULL,
                done INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, payload TEXT NOT NULL);
        """)

    def rows(self, group):
        return [json.loads(item[0]) for item in self.connection.execute(
            "SELECT payload FROM listings WHERE category=? ORDER BY rowid", (group,))]

    def metadata(self, key, default=None):
        found = self.connection.execute("SELECT payload FROM metadata WHERE key=?", (key,)).fetchone()
        return json.loads(found[0]) if found else default

    def set_metadata(self, key, value):
        self.connection.execute("INSERT OR REPLACE INTO metadata VALUES (?,?)", (key, json.dumps(value)))

    def stream(self, key):
        found = self.connection.execute("SELECT offset,empty_pages,done FROM streams WHERE key=?", (key,)).fetchone()
        return tuple(found) if found else (0, 0, False)

    def save_page(self, group, key, rows, offset, page_size, max_new=None, exhaust_on_duplicates=True):
        inserted = []
        partial = False
        with self.connection:
            for row in rows:
                if max_new is not None and len(inserted) >= max_new:
                    partial = True
                    break
                if not row["ad_id"]:
                    continue
                result = self.connection.execute("INSERT OR IGNORE INTO listings VALUES (?,?,?,?)", (
                    group, row["ad_id"], signature(row), json.dumps(row, ensure_ascii=False)))
                if result.rowcount:
                    inserted.append(row)
            previous_empty = self.stream(key)[1]
            empty = 0 if inserted or partial else previous_empty + 1
            next_offset = offset if partial else offset + page_size
            done = not partial and (page_size < PAGE_SIZE or next_offset >= OFFSET_CAP
                                    or (exhaust_on_duplicates and empty >= MAX_EMPTY_PAGES))
            self.connection.execute("INSERT OR REPLACE INTO streams VALUES (?,?,?,?)", (key, next_offset, empty, done))
        return inserted

    def update_rows(self, group, rows):
        with self.connection:
            self.connection.executemany("UPDATE listings SET payload=? WHERE category=? AND ad_id=?", (
                (json.dumps(row, ensure_ascii=False), group, row["ad_id"]) for row in rows))

    def reindex_rows(self, group, rows):
        # Parser changes can merge former model spellings; rebuild dedup keys atomically.
        with self.connection:
            self.connection.execute("DELETE FROM listings WHERE category=?", (group,))
            self.connection.executemany("INSERT OR IGNORE INTO listings VALUES (?,?,?,?)", (
                (group, row["ad_id"], signature(row), json.dumps(row, ensure_ascii=False)) for row in rows))

    def migrate_stream_plan(self):
        if self.metadata("stream_plan_version") == STREAM_PLAN_VERSION:
            return
        with self.connection:
            for key, offset, empty, done in self.connection.execute("SELECT key,offset,empty_pages,done FROM streams").fetchall():
                params = json.loads(key.split(":", 1)[1])
                if done and empty >= MAX_EMPTY_PAGES and offset < OFFSET_CAP and "q" not in params and "region_v2" not in params:
                    self.connection.execute("UPDATE streams SET done=0,empty_pages=0 WHERE key=?", (key,))
            self.set_metadata("stream_plan_version", STREAM_PLAN_VERSION)

    def close(self):
        self.connection.close()


def csv_path(directory, group, balanced=False):
    return directory / ("dataset_" + group + ("_balanced" if balanced else "") + ".csv")


def write_csv(path, group, rows, *, append=False):
    fields = COMMON_FIELDS + EXTRA_FIELDS[group] + FLAGS + AUDIT_FIELDS
    existed = path.exists() and path.stat().st_size > 0
    # Append plain UTF-8, otherwise each batch would insert another BOM.
    encoding = "utf-8" if append and existed else "utf-8-sig"
    with path.open("a" if append else "w", encoding=encoding, newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="raise")
        if not append or not existed:
            writer.writeheader()
        writer.writerows(rows)
        handle.flush()
        os.fsync(handle.fileno())


def mark_relative_prices(rows):
    prices = defaultdict(list)
    for row in rows:
        reasons = json.loads(row["flag_reasons"])
        prior_price_reasons = reasons.get("price_suspicious", [])
        previously_relative_only = bool(prior_price_reasons) and all(reason.startswith("model_median") for reason in prior_price_reasons)
        if compact(row["model"]) not in GENERIC_MODELS and (quality_clean(row) or (previously_relative_only and not any(row[flag] for flag in FLAGS if flag != "price_suspicious"))):
            prices[(row["brand"], compact(row["model"]))].append(row["price"])
    medians = {key: statistics.median(values) for key, values in prices.items() if len(values) >= MODEL_MEDIAN_MIN_ROWS}
    for row in rows:
        reasons = json.loads(row["flag_reasons"])
        price_reasons = [reason for reason in reasons.get("price_suspicious", []) if not reason.startswith("model_median")]
        median = medians.get((row["brand"], compact(row["model"])))
        if median and row["price"] != "" and (row["price"] > median * MODEL_PRICE_FACTOR or row["price"] < median / MODEL_PRICE_FACTOR):
            price_reasons.append(f"model_median_factor_{MODEL_PRICE_FACTOR}")
        if price_reasons:
            reasons["price_suspicious"] = price_reasons
        else:
            reasons.pop("price_suspicious", None)
        row["price_suspicious"] = bool(price_reasons)
        row["flag_reasons"] = json.dumps(reasons, ensure_ascii=False, sort_keys=True)


def balanced_allocation(stock, desired, maximum):
    """Largest feasible sample under a ceiling measured against the FINAL size."""
    size = min(maximum, sum(stock.values()))
    while size and sum(min(count, math.floor(size * BRAND_CAP)) for count in stock.values()) < size:
        size -= 1
    cap = math.floor(size * BRAND_CAP)
    allocation = {brand: min(count, cap, MIN_BRAND_ROWS) for brand, count in stock.items()}
    while sum(allocation.values()) > size:
        brand = max(allocation, key=allocation.get)
        allocation[brand] -= 1
    while sum(allocation.values()) < size:
        eligible = [brand for brand in stock if allocation[brand] < min(stock[brand], cap)]
        brand = min(eligible, key=lambda item: allocation[item] / max(1, desired.get(item, MIN_BRAND_ROWS)))
        allocation[brand] += 1
    return allocation


def select_balanced(group, rows, maximum=None):
    pools = defaultdict(list)
    for row in rows:
        row["selected_for_training"] = False
        if training_eligible(row):
            pools[brand_bucket(group, row["brand"])].append(row)
    allocation = balanced_allocation({brand: len(pool) for brand, pool in pools.items()}, targets(group),
                                     maximum if maximum is not None else CLEAN_TARGETS[group])
    selected = []
    for brand, count in allocation.items():
        by_model = defaultdict(list)
        for row in pools[brand]:
            by_model[compact(row["model"]) or "unknown"].append(row)
        rng = random.Random(RANDOM_SEED)
        queues = []
        for model in sorted(by_model):
            rng.shuffle(by_model[model])
            queues.append(deque(by_model[model]))
        # Breadth-first across models; real scarce-model exceptions are reported.
        taken = 0
        while taken < count:
            for queue in queues:
                if queue and taken < count:
                    row = queue.popleft()
                    row["selected_for_training"] = True
                    selected.append(row)
                    taken += 1
    return selected


def refresh_rows(group, rows):
    """Reapply local extraction improvements to owned, already redacted source text."""
    refreshed = []
    for previous in rows:
        source = json.loads(previous["source_parameters"])
        labels = source.get("labels", {})
        ad = {"ad_id": previous["ad_id"], "list_id": source.get("listing_id", ""), "category": source.get("category", ""),
              "subject": previous["subject"], "body": previous["body"],
              "price": previous["price"], "region_name": previous["region"],
              "type": "k" if previous["is_wanted"] else "s"}
        ad.update(source.get("codes", {}))
        row = extract_listing(group, ad, labels, json.loads(previous["query"]))
        row.update(scraped_at=previous["scraped_at"], listed_at=previous["listed_at"])
        if "repair" in source:
            parameters = json.loads(row["source_parameters"])
            parameters["repair"] = source["repair"]
            row["source_parameters"] = json.dumps(parameters, ensure_ascii=False, sort_keys=True)
        if "privacy_review" in source:
            parameters = json.loads(row["source_parameters"])
            parameters["privacy_review"] = source["privacy_review"]
            row["source_parameters"] = json.dumps(parameters, ensure_ascii=False, sort_keys=True)
        refreshed.append(row)
    return refreshed


@contextmanager
def collection_lock(path):
    # OS locks are released on crash; PID probes via os.kill are unsafe on Windows.
    handle = path.open("a+b")
    if path.stat().st_size == 0:
        handle.write(b"\0")
        handle.flush()
    handle.seek(0)
    if os.name == "nt":
        import msvcrt
        acquire = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        release = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        acquire = lambda: fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        release = lambda: fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    try:
        acquire()
    except OSError:
        handle.close()
        raise CollectionStopped("another_collector_is_running") from None
    try:
        yield
    finally:
        release()
        handle.close()


def next_stream(store, book, group, brand):
    plans = make_streams(book, group, brand)
    field = "pc_brand" if group == "laptop" else "auvi_brand"
    def covered(params):
        if field not in params:
            return False
        if store.metadata(f"covered:{group}:{field}:{params[field]}", False):
            return True
        national = {key: value for key, value in params.items() if key != "region_v2"}
        offset, empty, done = store.stream(group + ":" + json.dumps(national, sort_keys=True))
        return done and offset < OFFSET_CAP and empty < MAX_EMPTY_PAGES
    plans = [params for params in plans if not covered(params)]
    plans = [params for params in plans if not store.stream(group + ":" + json.dumps(params, sort_keys=True))[2]]
    if brand == "other":
        national = [params for params in plans if "region_v2" not in params and "q" not in params]
        if national:
            plans = national
    cursor_key = f"cursor:v{STREAM_PLAN_VERSION}:{group}:{brand}"
    cursor = store.metadata(cursor_key, 0)
    for step in range(len(plans)):
        index = (cursor + step) % len(plans)
        params = plans[index]
        key = group + ":" + json.dumps(params, sort_keys=True)
        offset, _, done = store.stream(key)
        if not done:
            return key, dict(params, o=offset), (index + 1) % len(plans)
    return None


def collect(store, book, client, directory, groups, limit):
    initial = {group: len(store.rows(group)) for group in groups}
    round_number = 0
    while True:
        worked = False
        round_number += 1
        for group in groups:
            rows = store.rows(group)
            cap = min(RAW_LIMITS[group], initial[group] + limit) if limit else RAW_LIMITS[group]
            clean_counts = Counter(brand_bucket(group, row["brand"]) for row in rows if quality_clean(row))
            for brand in targets(group):
                if len(rows) >= cap:
                    break
                collection_goal = max(MIN_BRAND_ROWS, targets(group)[brand])
                if group == "laptop" and clean_counts[brand] >= math.ceil(collection_goal * OVERSAMPLE_FACTOR):
                    continue
                plan = next_stream(store, book, group, brand)
                if plan is None:
                    continue
                key, params, cursor = plan
                payload = client.listings(params)
                extracted = [extract_listing(group, ad, book.labels(group, ad, client), params)
                             for ad in payload["ads"] if isinstance(ad, dict)]
                remaining = cap - len(rows)
                # Do not checkpoint a partially consumed page: resume it; dedup handles the prefix.
                inserted = store.save_page(group, key, extracted, params["o"], len(payload["ads"]), max_new=remaining,
                                           exhaust_on_duplicates="region_v2" in params or "q" in params)
                with store.connection:
                    store.set_metadata(f"cursor:v{STREAM_PLAN_VERSION}:{group}:{brand}", cursor)
                    field = "pc_brand" if group == "laptop" else "auvi_brand"
                    if (field in params and "region_v2" not in params and "q" not in params
                            and len(payload["ads"]) < PAGE_SIZE and not (remaining < len(extracted))):
                        store.set_metadata(f"covered:{group}:{field}:{params[field]}", True)
                write_csv(csv_path(directory, group), group, inserted, append=True)
                rows.extend(inserted)
                for row in inserted:
                    if quality_clean(row):
                        clean_counts[brand_bucket(group, row["brand"])] += 1
                worked = True
                print(f"round={round_number} category={group} brand={brand} new={len(inserted)} "
                      f"raw={len(rows)} clean={sum(clean_counts.values())} requests={client.requests}", flush=True)
        if not worked:
            return "streams_exhausted_or_targets_reached"


def markdown_table(headers, values):
    def cell(value):
        return str(value).replace("|", "/").replace("\n", " ")
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines.extend("| " + " | ".join(map(cell, row)) + " |" for row in values)
    return "\n".join(lines)


def region_bucket(value):
    region = compact(value)
    if not region:
        return "unknown"
    if "ha noi" in region:
        return "Ha Noi"
    if "ho chi minh" in region or region in {"hcm", "tphcm", "tp hcm"}:
        return "TP.HCM"
    return "Da Nang" if "da nang" in region else "Tinh khac"


def render_report(directory, data, run, history=()):
    lines = ["# Báo cáo thu thập laptop và tai nghe", "",
             f"Cập nhật (UTC): {datetime.now(timezone.utc).isoformat()}", "",
             "## Phạm vi và phương pháp", "",
             "Nguồn: https://gateway.chotot.com/v1/public/ad-listing. Laptop cg=5030; tai nghe chủ yếu cg=5020, auvi_type=4. "
             "Bổ sung truy vấn tai nghe trên danh mục phụ kiện cg=5060 đã xác minh; nguồn này yêu cầu tiêu đề nêu rõ tai nghe và vẫn đánh dấu phụ kiện/bán lẻ linh kiện. "
             "Mã hãng được đọc từ cấu hình thực tế của Chợ Tốt. Xoay vòng từng trang giữa các hãng, khu vực và truy vấn dòng máy. "
             "Thông tin danh sách đã có nội dung mô tả; chỉ tra chi tiết có giới hạn để giải mã tham số chưa biết.", "",
             "Hãng ưu tiên trường tham số. Nhãn Khác/trống được đối chiếu tiêu đề; không dùng truy vấn để tự gán hãng. "
             "Chỉ lưu thông tin sản phẩm được cho phép, không lưu payload người bán. Tiêu đề/mô tả đã xóa thông tin liên lạc và địa chỉ.", "",
             "CSV thô giữ mọi tin duy nhất, kể cả tin bị đánh dấu. Tin sạch không có bất kỳ cờ chất lượng nào. "
             "CSV *_balanced.csv là tập con sạch, trần 20% cho từng nhóm hãng trên chính kích thước cuối cùng; "
             "không chọn các bản ghi chưa đối chiếu lại được văn bản sau điều chỉnh quy tắc che liên lạc. "
             "Nhóm other gộp các hãng ngoài danh sách chính. Dữ liệu sạch dư vẫn được giữ trong CSV thô. "
             "Sàn 300 tin/hãng là mục tiêu khi nguồn cho phép, không tạo dữ liệu giả để đủ sàn.", "",
             "Đa dạng dòng máy được ưu tiên bằng lấy xoay vòng từng model. Khi quá ít model thật, ngưỡng 10% không thể đồng thời "
             "thỏa với giữ hãng đó; các trường hợp vượt được công khai ở bảng dưới, không được coi là đã đạt ngưỡng này. "
             "Model chưa xác định được gom chung unknown, không tạo tên model từ mã tin.", "",
             "Giá được đánh dấu nếu thiếu/không dương/giữ chỗ, ngoài 500.000–150.000.000 đồng (laptop), "
             "30.000–30.000.000 đồng (tai nghe), hoặc lệch hơn 5 lần trung vị cùng hãng-model (ít nhất 5 tin sạch sơ bộ). "
             "Tin rao nhiều sản phẩm kèm nhiều mức giá hoặc bộ nhiều thiết bị không tách giá từng món cũng được đánh dấu vì không có nhãn giá đơn nhất. "
             "Đây là giá rao bán, không phải giá giao dịch thực tế. Không suy diễn thông số từ tên dòng máy.", "",
             "## Lần chạy gần nhất", "", markdown_table(["Thông tin", "Giá trị"], run.items()), ""]
    if history:
        lines.extend(["## Lịch sử các phiên đã ghi nhận", "", markdown_table(
            ["Phiên", "Lý do dừng", "Request", "Giây", "Thời gian ước lượng"], [
                (index, item.get("stop_reason", ""), item.get("requests_this_run", ""),
                 item.get("seconds_this_run", ""), item.get("timing_is_estimated", False))
                for index, item in enumerate(history, start=1)]), "",
            "Tổng thời gian gồm các phiên thu/kiểm tra dữ liệu đã ghi nhận, không gồm thời gian viết mã hoặc mọi khoảng gián đoạn. "
            "Phiên bị ngắt được ước lượng từ thời điểm tạo và cập nhật cuối của log. Hoạt động khôi phục tiêu đề được ghi riêng ở bảng phiên gần nhất.", ""])
    for group, rows in data.items():
        clean = [row for row in rows if quality_clean(row)]
        selected = [row for row in rows if row["selected_for_training"]]
        lines.extend([f"## {group}", "", markdown_table(["Chỉ tiêu", "Số lượng"], [
            ("Thô duy nhất", len(rows)), ("Sạch chất lượng", len(clean)), ("Sạch cân bằng", len(selected)),
            ("Tin sạch chưa đối chiếu lại được văn bản (không chọn huấn luyện)", sum(not training_eligible(r) and quality_clean(r) for r in rows)),
            ("Tối thiểu yêu cầu", MINIMUM_CLEAN_ROWS[group]), ("Mục tiêu", CLEAN_TARGETS[group]),
            ("Đạt tối thiểu về lượng tin sạch", len(clean) >= MINIMUM_CLEAN_ROWS[group]),
            ("Đạt tối thiểu trên tập cân bằng", len(selected) >= MINIMUM_CLEAN_ROWS[group])]), ""])
        brands = sorted({row["brand"] for row in rows})
        def brand_stats(brand):
            raw = [r for r in rows if r["brand"] == brand]
            good = [r for r in raw if quality_clean(r)]
            chosen = [r for r in good if r["selected_for_training"]]
            prices = [r["price"] for r in good if r["price"] != ""]
            return [brand, len(raw), len(good), len(chosen), f"{len(chosen) / len(selected):.2%}" if selected else "0%",
                    round(statistics.median(prices)) if prices else "", min(prices) if prices else "", max(prices) if prices else ""]
        lines.extend(["### Theo hãng", "", markdown_table(["Hãng", "Thô", "Sạch", "Chọn", "% tập chọn", "Trung vị giá sạch", "Min", "Max"],
                                                          [brand_stats(brand) for brand in brands]), ""])
        bucket_counts = Counter(brand_bucket(group, r["brand"]) for r in selected)
        clean_buckets = Counter(brand_bucket(group, r["brand"]) for r in clean)
        eligible_buckets = Counter(brand_bucket(group, r["brand"]) for r in rows if training_eligible(r))
        def quota_stats(brand, target):
            shortage = max(0, MIN_BRAND_ROWS - bucket_counts[brand])
            explanation = ""
            if shortage:
                if clean_buckets[brand] < MIN_BRAND_ROWS:
                    explanation = "Nguồn sạch không đủ sàn"
                elif eligible_buckets[brand] < MIN_BRAND_ROWS:
                    explanation = "Văn bản chưa đối chiếu lại đủ"
                else:
                    explanation = "Trần 20%/phân bổ tập cuối"
            return (brand, target, clean_buckets[brand], eligible_buckets[brand], bucket_counts[brand], shortage, explanation)
        lines.extend(["### Hạn mức và thiếu hụt", "", markdown_table(
            ["Nhóm hãng", "Mục tiêu", "Sạch có sẵn", "Đủ điều kiện chọn", "Được chọn", "Thiếu sàn 300", "Lý do thiếu"],
            [quota_stats(brand, target) for brand, target in targets(group).items()]), ""])
        regions = sorted({r["region"] or "unknown" for r in rows})
        lines.extend(["### Theo khu vực", "", markdown_table(["Khu vực", "Thô", "Sạch", "Được chọn"], [
            (region, sum((r["region"] or "unknown") == region for r in rows),
             sum((r["region"] or "unknown") == region for r in clean),
             sum((r["region"] or "unknown") == region for r in selected)) for region in regions]), ""])
        regional_groups = ("Ha Noi", "TP.HCM", "Da Nang", "Tinh khac", "unknown")
        def regional_cell(brand, region):
            matches = [r for r in rows if brand_bucket(group, r["brand"]) == brand and region_bucket(r["region"]) == region]
            return f"{len(matches)}/{sum(quality_clean(r) for r in matches)}/{sum(r['selected_for_training'] for r in matches)}"
        lines.extend(["### Khu vực trong từng nhóm hãng", "", "Mỗi ô: thô / sạch / được chọn.", "",
            markdown_table(["Nhóm hãng", *regional_groups], [
                [brand, *(regional_cell(brand, region) for region in regional_groups)] for brand in targets(group)]), ""])
        lines.extend(["### Cờ chất lượng (có thể chồng lấp)", "", markdown_table(["Cờ", "Số tin"],
            [(flag, sum(bool(r[flag]) for r in rows)) for flag in FLAGS]), "",
            "### Tỷ lệ trống", "", markdown_table(["Trường", "Số trống (thô)", "% trống (thô)", "% trống (tập chọn)"], [
                (field, sum(r[field] == "" for r in rows), f"{sum(r[field] == '' for r in rows) / max(1, len(rows)):.2%}",
                 f"{sum(r[field] == '' for r in selected) / len(selected):.2%}" if selected else "N/A")
                for field in COMMON_FIELDS + EXTRA_FIELDS[group]]), ""])
        exceptions = []
        for brand, count in sorted(bucket_counts.items()):
            models = Counter(compact(r["model"]) or "unknown" for r in selected if brand_bucket(group, r["brand"]) == brand)
            for model, number in models.most_common():
                if number > count * MODEL_CAP:
                    exceptions.append((brand, model, number, f"{number/count:.2%}"))
        lines.extend(["### Ngoại lệ độ đa dạng model (>10% trong nhóm hãng)", "",
                      markdown_table(["Nhóm hãng", "Model", "Số tin", "Tỷ lệ"], exceptions) if exceptions else "Không có.", ""])
    lines.extend(["## Giới hạn", "",
                  "Nguồn tin thay đổi trong khi phân trang nên không thể coi tổng API là snapshot bất biến hay chứng minh đã thu hết toàn bộ thị trường. "
                  "Luồng hết tin được nhận diện bằng trang ngắn/hết offset công khai hoặc hai trang liên tiếp không thêm tin mới. "
                  "Ngân sách thời gian/request được ghi rõ; chạy lại cùng lệnh để tiếp tục từ SQLite. "
                  "Bộ lọc dựa trên thông tin nguồn, cần thẩm định mẫu thủ công trước huấn luyện, đặc biệt hàng giả, model mơ hồ và tin nhiều cấu hình. "
                  "Đánh giá bộ lọc ở khảo sát ban đầu nằm trong survey_laptop_headphones_v1; không xem đó là kiểm định độc lập trên dữ liệu mới. "
                  "Không huấn luyện, không sửa web, không commit hoặc push.", ""])
    (directory / "collection_report.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv=None):
    configure_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--category", choices=("both", "laptop", "headphones"), default="both")
    parser.add_argument("--dry-run", action="store_true", help="Print plan; no network or output writes")
    parser.add_argument("--finalize-only", action="store_true", help="Recheck owned records and export locally; no network")
    parser.add_argument("--limit", type=int, default=0, help="Maximum NEW unique rows per category per invocation; 0=raw budget")
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    parser.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES)
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY_SECONDS)
    parser.add_argument("--output-dir", type=Path, default=RAW_DATA_DIR)
    args = parser.parse_args(argv)
    if (args.limit < 0 or not math.isfinite(args.delay) or args.delay < DEFAULT_DELAY_SECONDS
            or args.max_requests <= 0 or not math.isfinite(args.max_minutes) or args.max_minutes <= 0):
        parser.error("limit >=0, delay >=1.5 seconds, max-requests/max-minutes >0 required")
    groups = ("laptop", "headphones") if args.category == "both" else (args.category,)
    if args.dry_run:
        print(json.dumps({"network": False, "groups": groups, "quotas": {g: targets(g) for g in groups},
                          "new_unique_limit_per_category": args.limit, "output": str(args.output_dir),
                          "brand_cap": BRAND_CAP, "model_diversity_target": MODEL_CAP}, indent=2))
        return 0
    directory = args.output_dir.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    state_dir = directory / "listing_collection_state"
    state_dir.mkdir(exist_ok=True)
    report = directory / "collection_report.md"
    if report.exists() and not (state_dir / "previous_report.md").exists():
        (state_dir / "previous_report.md").write_bytes(report.read_bytes())
    start = time.monotonic()
    reason = "initialization_failed"
    client = Client(args.delay, args.max_requests, args.max_minutes)
    with collection_lock(state_dir / "collector.lock"):
        store = Store(state_dir / "listings.sqlite3")
        for group in groups:
            path = csv_path(directory, group)
            if path.exists() and store.metadata("initialized:" + group) is None and path.stat().st_size:
                client.close()
                store.close()
                raise CollectionStopped("existing_csv_not_owned_by_collector:" + group)
        try:
            store.migrate_stream_plan()
            # SQLite is authoritative: repair any CSV interrupted after a DB commit.
            for group in groups:
                path = csv_path(directory, group)
                refreshed = refresh_rows(group, store.rows(group))
                unverified = set(store.metadata("description_recheck", {}).get("unavailable_ad_ids", []))
                for row in refreshed:
                    if row["ad_id"] in unverified:
                        source = json.loads(row["source_parameters"])
                        source["privacy_review"] = PRIVACY_RECHECK_UNAVAILABLE
                        row["source_parameters"] = json.dumps(source, ensure_ascii=False, sort_keys=True)
                store.reindex_rows(group, refreshed)
                with store.connection:
                    store.set_metadata("initialized:" + group, True)
                write_csv(path, group, store.rows(group))
            if args.finalize_only:
                reason = "local_finalization"
            else:
                book = Codebook.load(client, state_dir / "codebook.json")
                reason = collect(store, book, client, directory, groups, args.limit)
        except CollectionStopped as exc:
            reason = str(exc)
        except KeyboardInterrupt:
            reason = "interrupted"
        finally:
            data = {}
            elapsed = round(time.monotonic() - start, 2)
            previous_seconds = store.metadata("elapsed_seconds", 0)
            report_groups = tuple(group for group in EXTRA_FIELDS if group in groups or store.metadata("initialized:" + group))
            for group in report_groups:
                rows = store.rows(group)
                mark_relative_prices(rows)
                selected = select_balanced(group, rows)
                store.update_rows(group, rows)
                write_csv(csv_path(directory, group), group, rows)
                write_csv(csv_path(directory, group, True), group, selected)
                data[group] = rows
            with store.connection:
                store.set_metadata("elapsed_seconds", previous_seconds + elapsed)
            run = {"stop_reason": reason, "requests_this_run": client.requests, "seconds_this_run": elapsed,
                   "seconds_total": round(previous_seconds + elapsed, 2), "max_requests": args.max_requests,
                   "max_minutes": args.max_minutes, "delay_seconds": args.delay, "limit_per_category": args.limit,
                   "state": str(state_dir.relative_to(directory))}
            recovered = store.metadata("interrupted_run_log_estimate")
            if recovered:
                run["seconds_total_includes_estimated_interrupted_run"] = recovered["seconds_estimated"]
            title_repair = store.metadata("title_repair")
            if title_repair:
                run["title_repair"] = title_repair
            text_recheck = store.metadata("description_recheck")
            if text_recheck:
                run["description_recheck"] = {key: value for key, value in text_recheck.items() if key != "unavailable_ad_ids"}
            history = store.metadata("run_history", [])
            history.append(run)
            with store.connection:
                store.set_metadata("run_history", history)
            atomic_json(state_dir / "run_history.json", history)
            render_report(directory, data, run, history)
            print(json.dumps({"run": run, "rows": {g: {"raw": len(rows), "clean": sum(quality_clean(r) for r in rows),
                             "balanced": sum(r["selected_for_training"] for r in rows)} for g, rows in data.items()}}, ensure_ascii=False, indent=2))
            client.close()
            store.close()
    return 0 if reason in {"streams_exhausted_or_targets_reached", "request_or_time_budget", "interrupted", "local_finalization"} else 1


if __name__ == "__main__":
    raise SystemExit(main())

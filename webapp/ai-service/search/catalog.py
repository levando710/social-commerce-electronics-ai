"""A catalogue of popular models and their published specs, for listings that do not say what the model is.

Sellers and shoppers often do not know the specs of a device ("iPhone 14" says nothing about the panel or the battery).
`config/catalog/*.json` holds, per model, what the maker publishes, each file with the pages it came from. A listing is
matched to a model by brand, model and title; a spec the seller did not state is then read from the model. The seller's own
value always wins, and an answer built from the catalogue says so (basis "catalog").

A value that no source states is left out, never filled in from memory: the check then stays UNKNOWN.
"""
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from search.constraints import normalize


CATALOG_DIR = Path(__file__).resolve().parents[1] / "config" / "catalog"
FILES = {"dien-thoai": "phones.json", "laptop": "laptops.json", "tai-nghe": "headphones.json"}

# Spec name -> label shown to the shopper. These are also the names a need can use in its criteria.
FIELD_LABELS = {
    "panelType": "Loại màn hình", "refreshHz": "Tần số quét (Hz)", "peakBrightnessNits": "Độ sáng tối đa (nit)",
    "batteryMah": "Dung lượng pin (mAh)", "wiredChargeW": "Công suất sạc (W)", "wirelessCharging": "Sạc không dây",
    "mainCameraMp": "Camera chính (MP)", "ois": "Chống rung quang học", "telephotoZoomX": "Zoom quang học (lần)",
    "ultrawide": "Camera góc siêu rộng", "selfieMp": "Camera selfie (MP)", "stereoSpeakers": "Loa stereo",
    "headphoneJack": "Giắc tai nghe 3,5 mm", "waterproofLevel": "Cấp chống nước (IPx)", "fiveG": "Hỗ trợ 5G",
    "nfc": "NFC", "microSd": "Khe thẻ nhớ", "weightG": "Cân nặng (g)", "releaseYear": "Năm ra mắt",
    "securityUpdateYears": "Năm cập nhật bảo mật",
    "gpuDiscrete": "Card đồ họa rời", "gpuVramGb": "VRAM card đồ họa (GB)", "srgbPercent": "Độ phủ sRGB (%)",
    "weightKg": "Cân nặng (kg)", "batteryWh": "Dung lượng pin (Wh)", "touchscreen": "Màn hình cảm ứng",
    "convertible": "Xoay gập 2 trong 1", "hdmi": "Cổng HDMI", "thunderbolt": "Cổng Thunderbolt", "usbC": "Cổng USB-C",
    "sdCardSlot": "Khe thẻ SD", "ethernet": "Cổng mạng", "backlitKeyboard": "Bàn phím có đèn nền",
    "numpad": "Bàn phím số", "upgradableRam": "RAM nâng cấp được", "upgradableSsd": "SSD nâng cấp được",
    "webcamP": "Độ phân giải webcam (p)", "fingerprint": "Cảm biến vân tay", "fanless": "Không quạt",
    "militaryGrade": "Chuẩn bền quân sự", "thicknessMm": "Độ dày (mm)",
    "headphoneType": "Kiểu đeo", "transparencyMode": "Chế độ xuyên âm", "hiResCodec": "Âm thanh chất lượng cao",
    "bluetoothVersion": "Phiên bản Bluetooth", "lowLatencyMode": "Chế độ độ trễ thấp", "micCount": "Số mic",
    "batteryHours": "Giờ nghe mỗi lần sạc", "fastCharge": "Sạc nhanh", "multipoint": "Kết nối nhiều thiết bị",
    "wirelessChargingCase": "Hộp sạc không dây", "spatialAudio": "Âm thanh không gian", "foldable": "Gập gọn",
}
# Words after a model name that make it a different model ("iPhone 14" is not "iPhone 14 Pro").
VARIANT_WORDS = frozenset({"pro", "max", "plus", "ultra", "mini", "fe", "lite", "se", "neo", "edge", "air", "turbo"})


@dataclass(frozen=True)
class Entry:
    id: str
    category: str
    brand: str
    aliases: tuple[str, ...]
    specs: dict
    sources: tuple[str, ...]


@lru_cache(maxsize=1)
def load(directory: Path = CATALOG_DIR) -> tuple[Entry, ...]:
    from recommend.interest import chip_tier

    entries = []
    for category, name in FILES.items():
        path = directory / name
        if not path.exists():
            continue
        for raw in json.loads(path.read_text(encoding="utf-8")):
            specs = dict(raw.get("specs", {}))
            if "cpu" in specs:
                # The bar used for CPU text elsewhere, so a need for a strong chip works on catalogue models too.
                tier = chip_tier({"categorySlug": category, "specs": {"cpu": specs["cpu"]}, "title": ""})
                if tier is not None:
                    specs["chipTier"] = tier
            entries.append(Entry(raw["id"], category, raw["brand"], tuple(normalize(a) for a in raw["aliases"]),
                                 specs, tuple(raw.get("sources", ()))))
    return tuple(entries)


def _after(text: str, end: int) -> str:
    rest = text[end:].split()
    return rest[0] if rest else ""


@lru_cache(maxsize=4096)
def _match(category: str, brand: str, model: str, title: str) -> Entry | None:
    text = normalize(f"{brand} {model} {title}")
    # "Khác" or no brand means the seller did not say; then the model name alone has to be enough.
    brand_named = normalize(brand) not in ("", "khac", "none")
    best, length = None, 0
    for entry in load():
        if entry.category != category or (brand_named and normalize(entry.brand) not in text):
            continue
        for alias in entry.aliases:
            found = re.search(rf"\b{re.escape(alias)}\b", text)
            if not found or len(alias) <= length:
                continue
            following = _after(text, found.end())
            if following in VARIANT_WORDS and following not in alias.split():
                continue
            best, length = entry, len(alias)
    return best


def match(post: dict) -> Entry | None:
    """The catalogue model this listing is, or None when it names none (or names a variant we do not hold)."""
    return _match(post.get("categorySlug") or "", str(post.get("brand") or ""), str(post.get("model") or ""),
                  str(post.get("title") or ""))


def value(post: dict, name: str):
    """(value, entry id) from the catalogue for a spec the seller did not state, else None."""
    entry = match(post)
    if entry is None or name not in entry.specs:
        return None
    return entry.specs[name], entry.id

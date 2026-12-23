import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Protocol

from search.catalog import FIELD_LABELS as CATALOG_LABELS
from search.constraints import OUT_OF_SCOPE, SATISFIED, UNKNOWN, VIOLATED, constraint_field, parse_constraints


DISPLAY_FIELDS = ("title", "price")


# How each field is named in a sentence, and the unit written after its value.
SPOKEN_FIELDS = {
    "title": ("tiêu đề", ""),
    "price": ("giá", ""),
    "categorySlug": ("loại hàng", ""),
    "brand": ("hãng", ""),
    "specs.ramGb": ("RAM", "GB"),
    "specs.storageGb": ("bộ nhớ", "GB"),
    "specs.batteryHealth": ("pin", "%"),
    "specs.screenInch": ("màn hình", "inch"),
    "specs.connectivity": ("kết nối", ""),
    "specs.noiseCancelling": ("chống ồn", ""),
    "specs.color": ("màu", ""),
    "specs.chipTier": ("chip", ""),
}
for _name, _label in CATALOG_LABELS.items():
    # "Tần số quét (Hz)" is said "tần số quét 120 Hz".
    _match = re.fullmatch(r"(.*?)(?: \((.*)\))?", _label)
    SPOKEN_FIELDS[f"specs.{_name}"] = (_match[1][0].lower() + _match[1][1:], _match[2] or "")
CATEGORY_WORDS = {"dien-thoai": "điện thoại", "laptop": "laptop", "tai-nghe": "tai nghe"}
CHIP_WORDS = {1: "yếu", 2: "phổ thông", 3: "tầm trung", 4: "mạnh", 5: "rất mạnh"}


@dataclass
class AnswerResult:
    post_id: int
    evidence: list[dict]
    checks: list[dict]
    warnings: list[dict] = field(default_factory=list)


class AnswerGenerator(Protocol):
    def generate(self, message: str, results: list[AnswerResult]) -> Iterator[str]: ...


def answer_results(posts: dict[int, dict], results: list[dict]) -> list[AnswerResult]:
    items = []
    for result in results:
        post_id = result["postId"]
        fields = {field: posts[post_id].get(field) for field in DISPLAY_FIELDS}
        basis = {}
        for check in result["checks"]:
            field = constraint_field(check["name"])
            fields[field] = check["observed"]
            if check.get("basis"):
                basis[field] = check["basis"]
        evidence = [{"postId": post_id, "field": field, "value": value, **({"basis": basis[field]} if field in basis else {})}
                    for field, value in fields.items()]
        items.append(AnswerResult(post_id, evidence, result["checks"], result.get("warnings", [])))
    return items


ANSWER_LIMIT = 3  # the cards show every result; the text only introduces the best ones
REQUIRED_WORDS = {">=": "ít nhất ", "<=": "tối đa ", "=": "", "!=": "không phải "}


def _price(value) -> str:
    """13700000 is said "13,7 triệu"; a price that does not round to a tenth of a million is written in full."""
    amount = int(float(value))
    if amount >= 1_000_000 and amount % 100_000 == 0:
        return f"{amount / 1_000_000:g}".replace(".", ",") + " triệu"
    return f"{amount:,}".replace(",", ".") + " đ"


def _spoken(field: str, value) -> str:
    """A field and its value as they are said, e.g. "RAM 8 GB", "giá 13,7 triệu", "chip mạnh"."""
    name, unit = SPOKEN_FIELDS.get(field, (field.removeprefix("specs."), ""))
    if isinstance(value, bool) or value in ("true", "false"):
        return name if value in (True, "true") else f"không có {name}"
    if field == "price":
        return f"giá {_price(value)}"
    if field == "specs.chipTier":
        tier = int(float(value))
        return f"chip {CHIP_WORDS.get(tier, f'mức {tier}')}"
    if field == "categorySlug":
        return CATEGORY_WORDS.get(str(value), str(value))
    if isinstance(value, float) or isinstance(value, str) and re.fullmatch(r"\d+\.\d+", value):
        value = f"{float(value):g}".replace(".", ",")
    if unit == "IPx":
        return f"{name} IP{value}"
    if unit == "%":
        return f"{name} {value}%"
    if unit == "p":
        return f"{name} {value}p"
    return f"{name} {value} {unit}".rstrip()


def _failed(check: dict) -> str:
    """A requirement the listing misses, e.g. "RAM 8 GB, bạn cần ít nhất 12 GB"."""
    field = constraint_field(check["name"])
    operator, required = check["required"].split(" ", 1)
    if required in ("true", "false"):
        return _spoken(field, check["observed"])
    wanted = _spoken(field, required)
    name = SPOKEN_FIELDS.get(field, ("",))[0]
    if field not in ("categorySlug", "specs.chipTier") and wanted.startswith(f"{name} "):
        # "RAM 12 GB" after "RAM 8 GB" is said "12 GB".
        wanted = wanted[len(name) + 1:]
    elif field == "specs.chipTier":
        wanted = "chip " + wanted.removeprefix("chip ")
    return f"{_spoken(field, check['observed'])}, bạn cần {REQUIRED_WORDS[operator]}{wanted}"


def _joined(words: list[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " và " + words[-1]


class TemplateAnswerGenerator:
    """States only what is in the evidence, and says plainly what fails or cannot be checked."""

    def generate(self, message: str, results: list[AnswerResult]) -> Iterator[str]:
        if not results:
            if any(item["value"] == OUT_OF_SCOPE for item in parse_constraints(message)):
                yield "Sàn mình hiện chỉ mua bán điện thoại, laptop và tai nghe thôi bạn nhé."
                return
            yield ("Hiện chưa có bài đăng nào đúng loại bạn đang tìm. "
                   "Bạn thử nới bớt điều kiện hoặc quay lại sau nhé.")
            return
        full = [result for result in results if all(check["state"] == SATISFIED for check in result.checks)]
        shown = (full or results)[:ANSWER_LIMIT]
        if not results[0].checks:
            yield "Mình tìm được vài bài bạn có thể quan tâm:\n"
        elif full:
            yield (f"Mình tìm được {len(full)} bài đáp ứng đủ yêu cầu của bạn"
                   + (f", đây là {len(shown)} bài đáng xem nhất:\n" if len(full) > len(shown) else ":\n"))
        else:
            yield "Chưa có bài nào khớp hết yêu cầu của bạn. Đây là mấy bài gần nhất:\n"
        for result in shown:
            facts = {entry["field"]: entry["value"] for entry in result.evidence}
            # Quotes keep free-form listing text distinct from the template's claims.
            title = json.dumps(facts["title"], ensure_ascii=False)
            price = "chưa rõ giá" if facts["price"] is None else _spoken("price", facts["price"])
            yield f"- {title}, {price}.\n"
            violated = [_failed(check) for check in result.checks if check["state"] == VIOLATED]
            unknown = [SPOKEN_FIELDS.get(field, (field,))[0] for check in result.checks
                       if check["state"] == UNKNOWN and (field := constraint_field(check["name"]))]
            if violated:
                yield f"  Chưa đạt: {'; '.join(violated)}.\n"
            if unknown:
                yield f"  Tin đăng chưa ghi rõ {_joined(unknown)}.\n"
            if result.warnings:
                labels = [SPOKEN_FIELDS.get(warning["field"], (warning["field"],))[0] for warning in result.warnings]
                yield f"  Thông tin {_joined(labels)} có vẻ chưa khớp, bạn nên hỏi lại người bán.\n"

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Protocol

from search.catalog import FIELD_LABELS as CATALOG_LABELS
from search.constraints import OUT_OF_SCOPE, SATISFIED, UNKNOWN, VIOLATED, constraint_field, parse_constraints


DISPLAY_FIELDS = ("title", "price")


FIELD_LABELS = {
    "title": "Tiêu đề",
    "price": "Giá",
    "categorySlug": "Danh mục",
    "brand": "Thương hiệu",
    "specs.ramGb": "RAM (GB)",
    "specs.storageGb": "Bộ nhớ (GB)",
    "specs.batteryHealth": "Sức khỏe pin (%)",
    "specs.screenInch": "Màn hình (inch)",
    "specs.connectivity": "Kết nối",
    "specs.noiseCancelling": "Chống ồn",
    "specs.color": "Màu",
    "specs.chipTier": "Bậc chip (1 đến 5)",
}
FIELD_LABELS.update({f"specs.{name}": label for name, label in CATALOG_LABELS.items()})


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


def _shown(field: str, value) -> str:
    if isinstance(value, bool) or value in ("true", "false"):
        return "có" if value in (True, "true") else "không"
    if field == "price":
        return f"{int(value):,}".replace(",", ".") + " đ"
    return str(value)


def _failed(check: dict) -> str:
    field = constraint_field(check["name"])
    operator, required = check["required"].split(" ", 1)
    return (f"{FIELD_LABELS[field]} là {_shown(field, check['observed'])} "
            f"(bạn cần {REQUIRED_WORDS[operator]}{_shown(field, required)})")


class TemplateAnswerGenerator:
    """States only what is in the evidence, and says plainly what fails or cannot be checked."""

    def generate(self, message: str, results: list[AnswerResult]) -> Iterator[str]:
        if not results:
            if any(item["value"] == OUT_OF_SCOPE for item in parse_constraints(message)):
                yield "Sàn chỉ mua bán điện thoại, laptop và tai nghe."
                return
            yield "Hiện chưa có bài đăng nào thuộc loại bạn đang tìm."
            return
        full = [result for result in results if all(check["state"] == SATISFIED for check in result.checks)]
        if not results[0].checks:
            yield "Một số bài liên quan:\n"
        elif full:
            yield f"Trong {len(results)} bài phù hợp nhất, có {len(full)} bài đáp ứng đủ yêu cầu"
            yield f", dưới đây là {min(len(full), ANSWER_LIMIT)} bài đầu:\n" if len(full) > ANSWER_LIMIT else ":\n"
        else:
            yield "Chưa có bài nào được xác nhận đáp ứng đủ yêu cầu. "
            yield "Gần nhất là:\n"
        for result in (full or results)[:ANSWER_LIMIT]:
            facts = {entry["field"]: entry["value"] for entry in result.evidence}
            # Quotes keep free-form listing text distinct from the template's claims.
            title = json.dumps(facts["title"], ensure_ascii=False)
            price = "chưa xác định" if facts["price"] is None else _shown("price", facts["price"])
            yield f"- Bài #{result.post_id} {title}, giá {price}.\n"
            violated = [_failed(check) for check in result.checks if check["state"] == VIOLATED]
            unknown = [FIELD_LABELS[constraint_field(check["name"])] for check in result.checks
                       if check["state"] == UNKNOWN]
            if violated:
                yield f"  Không đạt: {'; '.join(violated)}.\n"
            if unknown:
                yield f"  Chưa xác định: {', '.join(unknown)}.\n"
            if result.warnings:
                labels = [FIELD_LABELS[warning["field"]] for warning in result.warnings]
                yield f"  Thông tin cần kiểm tra lại ({', '.join(labels)}).\n"

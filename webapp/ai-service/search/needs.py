"""Common shopper needs ("chơi game", "pin trâu") and what each one means in the data the site actually has.

`config/needs.json` is the table. A need becomes ordinary constraints on fields the listings carry (RAM, storage, chip
tier, screen, battery, noise cancelling, connectivity), so the same checker and scorer judge it. The thresholds are set
by hand from the guide documents and have not been evaluated.
"""
import json
from functools import lru_cache
from pathlib import Path


NEEDS_PATH = Path(__file__).resolve().parents[1] / "config" / "needs.json"
DEFAULT = "default"


@lru_cache(maxsize=1)
def load_needs(path: Path = NEEDS_PATH) -> dict[str, dict]:
    document = json.loads(path.read_text(encoding="utf-8"))
    return {item["id"]: item for item in document["needs"]}


def need_ids() -> list[str]:
    return list(load_needs())


def prompt_lines() -> str:
    """The table as text for a language model that picks need ids from it."""
    return "\n".join(f'- {need["id"]}: {need["name"]} ({need["means"]})' for need in load_needs().values())


def criteria_for(need_id: str, category: str | None) -> list[list]:
    criteria = (load_needs().get(need_id) or {}).get("criteria", {})
    # With no category named, only a need that says what it means for any category applies.
    return criteria.get(category or DEFAULT, [])


def expand(need_ids_: list[str], category: str | None, explicit: set[str]) -> list[dict]:
    """Constraints for the needs. A field the shopper stated outright is theirs to decide, so it is not added again."""
    constraints, seen = [], set(explicit)
    for need_id in dict.fromkeys(need_ids_):
        for name, operator, value in criteria_for(need_id, category):
            if name not in seen:
                seen.add(name)
                constraints.append({"name": name, "operator": operator, "value": value, "need": need_id,
                                    "needName": load_needs()[need_id]["name"]})
    return constraints

"""Keeps what the shopper described, so that a short follow-up ("dưới 15 triệu thôi") does not lose it.

Turn 1: "điện thoại màu tím chụp đẹp". Turn 2: "dưới 15 triệu thôi". The constraints were already remembered, but the
search text was only turn 2, so "chụp đẹp" was lost. A short message that only adds or removes a constraint, in the
same product category, is searched together with the earlier description.

The words are kept in memory only (bounded, gone on restart), because the database keeps only what the parser
understood, never the words typed.
"""
from collections import OrderedDict
from threading import Lock

from search.constraints import normalize


MAX_FOLLOW_UP_WORDS = 6
MAX_TEXT_LENGTH = 300
MAX_SESSIONS = 1000


def _category(constraints: list[dict]):
    return next((item["value"] for item in constraints if item["name"] == "category"), None)


class SessionText:
    def __init__(self, size: int = MAX_SESSIONS):
        self._size = size
        self._items: OrderedDict[tuple[int, str], tuple[str, object]] = OrderedDict()
        self._lock = Lock()

    def query(self, user_id: int, session_id: str, message: str, new: list[dict],
              removed: frozenset[str], merged: list[dict]) -> str:
        """The text to search for. `merged` is the session's constraints after this turn."""
        if not message.strip():
            return message
        key = (user_id, session_id)
        category = _category(merged)
        short = len(normalize(message).split()) <= MAX_FOLLOW_UP_WORDS
        with self._lock:
            earlier = self._items.get(key)
            if earlier and "*" not in removed and short and (new or removed) and earlier[1] == category:
                self._items.move_to_end(key)
                return f"{earlier[0]} {message}"
            self._items[key] = (message[:MAX_TEXT_LENGTH], category)
            self._items.move_to_end(key)
            while len(self._items) > self._size:
                self._items.popitem(last=False)
        return message

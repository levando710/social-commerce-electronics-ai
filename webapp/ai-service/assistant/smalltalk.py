"""Greetings, thanks and "what can you do": answered with a fixed reply instead of a search over listings.

Only a message that is small talk from start to end counts, so "chào shop, tìm laptop" stays a search.
"""
import re

from search.constraints import normalize


# Words that only address or soften, e.g. "chào bạn nhé", "cảm ơn shop nhiều ạ".
FILLER = r"(?: (?:ban|shop|ad|admin|bot|em|anh|chi|minh|a|nhe|nha|nhieu|oi|nhen|there|you))*"
GREETING = r"(?:xin chao|chao buoi (?:sang|trua|chieu|toi)|chao|hello|helo|hi|hey|alo|good (?:morning|afternoon|evening))"
ASK = (
    r"(?:(?:cho (?:minh|toi|em|anh) hoi )?(?:ban|shop|bot|em|tro ly) (?:la ai|ten (?:la )?gi|la gi)|"
    r"(?:ban|shop|bot|em|tro ly) (?:co the )?(?:giup|ho tro|lam) (?:duoc )?(?:(?:cho )?(?:toi|minh|em|anh) )?"
    r"(?:duoc )?(?:nhung )?(?:gi|viec gi)(?: (?:cho|giup) (?:toi|minh|em|anh))?(?: duoc)?|"
    r"(?:toi|minh|em|anh) (?:co the )?hoi (?:ban )?(?:duoc )?(?:nhung )?gi|"
    r"(?:giup|ho tro) (?:toi|minh|em|anh)(?: voi)?|cho (?:toi|minh|em|anh) hoi(?: chut| ti)?|"
    r"who are you|what can you do|help)"
)
HELP = (
    "Mình có thể giúp bạn:\n"
    "• Tìm điện thoại, laptop, tai nghe đang bán theo nhu cầu và ngân sách, "
    "ví dụ \"Laptop RAM 16 GB dưới 15 triệu\".\n"
    "• Giải đáp cách mua bán đồ cũ, ví dụ \"Mua máy cũ cần lưu ý gì\".\n\n"
    "Bạn cần mình giúp gì?"
)
INTRO = "Xin chào! Mình là trợ lý AI của TechSwap, sàn mua bán đồ công nghệ cũ.\n\n" + HELP

REPLIES = (
    (re.compile(rf"{GREETING}{FILLER}(?: {ASK}{FILLER})?|{ASK}{FILLER}"), INTRO),
    (re.compile(rf"(?:(?:ok|oke|okay|vang|da) )?(?:cam on|thank you|thanks|thank|tks){FILLER}"),
     "Không có gì ạ! Bạn cần tìm thêm sản phẩm hay hỏi gì nữa cứ nhắn mình nhé."),
    (re.compile(rf"(?:(?:ok|oke|okay) )?(?:tam biet|bye bye|goodbye|bye|hen gap lai){FILLER}"),
     "Tạm biệt bạn, hẹn gặp lại!"),
)


def small_talk(message: str) -> str | None:
    """The reply to a message that is only small talk, otherwise None."""
    words = " ".join(re.findall(r"[^\W_]+", normalize(message)))
    return next((reply for pattern, reply in REPLIES if pattern.fullmatch(words)), None)

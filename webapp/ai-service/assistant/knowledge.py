"""Guide documents the admin adds for the assistant: cut into passages and found by their words.

A message is answered from a document only when it reads as a how-to question and a passage shares enough of its
words; everything else stays a search over listings. The word lists and thresholds are set by hand and have not been
evaluated.
"""
import re

from search.constraints import normalize
from search.retrieval import BM25Retriever


MAX_PASSAGE_CHARS = 900
PASSAGE_LIMIT = 3
# Keep the normalization for guide passages separate from the tuned listing search.
GUIDE_BM25_LENGTH_NORMALIZATION = 0.75
# Accents are removed on both sides, so "ban" (bán) stays a content word and "the" (thế) does not.
# Phrases that ask how or what something is, even about a named product.
HOW_TO = re.compile(
    r"\b(?:lam sao|lam the nao|bang cach nao|cach(?! am)|huong dan|kiem tra|luu y|lua dao|tranh (?:bi|lua)|la gi|"
    r"khac nhau|(?<!khong can )chon|xu ly|can lam gi|phai lam gi|how to)\b"
)
# These also end searches such as "iphone 13 giá thế nào", so they count only when no product is named.
VAGUE_QUESTION = re.compile(
    r"\b(?:the nao|nhu nao|ra sao|chu y|can than|de tranh|co nen|tai sao|vi sao|duoc khong|o dau|lam gi|an toan|"
    r"how|what|why|should)\b"
)
SHOPPING = re.compile(r"^(?:(?:ban|minh|toi|em|anh|shop)\s+)?(?:tim|can tim|goi y|find|show)\b")
STOPWORDS = frozenset("""
a ai anh bang bao bi biet cac cach cai can cho chu co con cua cung da dan dang de den di do duoc em gi giup hay hoi
huong khi khong la lai lam len luu minh moi mot muon nao nay nen neu nhe nhu nhung o oi ra rang rat roi sao se shop
the thi toi tu va vao vay ve vi voi xin y
how what why should the is are do does i to a an of in for my
""".split())


def _words(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", normalize(text))


def _plain(text: str) -> str:
    """The assistant shows plain text, so Markdown marks are dropped."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(\*\*|__|`)", "", text)
    return re.sub(r"^\s*>\s?", "", text, flags=re.MULTILINE).strip()


def _pieces(paragraph: str) -> list[str]:
    """A paragraph longer than one passage, cut at line or sentence ends."""
    pieces, current = [], ""
    for part in re.split(r"(?<=\n)|(?<=[.!?] )", paragraph):
        while len(part) > MAX_PASSAGE_CHARS:
            pieces.extend(filter(None, [current, part[:MAX_PASSAGE_CHARS]]))
            current, part = "", part[MAX_PASSAGE_CHARS:]
        if len(current) + len(part) > MAX_PASSAGE_CHARS:
            pieces.append(current)
            current = ""
        current += part
    return pieces + [current]


def split_passages(content: str) -> list[tuple[str, str]]:
    """(heading, text) pairs. A heading starts a new passage; short paragraphs under it stay together."""
    passages, heading, current = [], "", ""

    def flush():
        nonlocal current
        if text := _plain(current):
            passages.append((heading, text))
        current = ""

    for block in re.split(r"\n\s*\n|\n(?=#{1,6} )|(?m:(?<=\n))(?=#{1,6} )", content.replace("\r\n", "\n")):
        lines = block.strip().split("\n")
        if match := re.match(r"#{1,6}\s+(.*)", lines[0]):
            flush()
            heading = _plain(match[1])
            lines = lines[1:]
        paragraph = "\n".join(lines).strip()
        if not paragraph:
            continue
        for piece in _pieces(paragraph):
            if current and len(current) + len(piece) + 2 > MAX_PASSAGE_CHARS:
                flush()
            current = f"{current}\n\n{piece.strip()}" if current else piece.strip()
    flush()
    return passages


def is_question(message: str, constraints: list[dict]) -> bool:
    """A how-to question rather than a search. A budget means the shopper wants listings."""
    text = normalize(message)
    if SHOPPING.search(text) or any(item["name"] == "price" for item in constraints):
        return False
    return bool(HOW_TO.search(text) or not constraints and VAGUE_QUESTION.search(text))


def find_passages(passages: list[dict], message: str, limit: int = PASSAGE_LIMIT) -> list[dict]:
    """Passages sharing at least two content words and half of them with the message, best first."""
    terms = {word for word in _words(message) if word not in STOPWORDS}
    if not terms or not passages:
        return []
    needed = max(2, (len(terms) + 1) // 2)
    indexed, matching, in_heading = {}, set(), {}
    for number, passage in enumerate(passages):
        heading = f"{passage['title']} {passage['heading']}"
        # The heading counts twice: it says what the passage is about.
        indexed[number] = {"title": heading, "description": f"{heading} {passage['text']}"}
        shared = terms & set(_words(indexed[number]["description"]))
        # share of the message's words that the section's own heading names
        in_heading[number] = len(terms & set(_words(passage["heading"]))) / len(terms)
        if len(shared) >= needed or len(terms) == 1 and terms <= set(_words(heading)):
            matching.add(number)
    ranked = BM25Retriever(indexed).search(
        " ".join(sorted(terms)), len(indexed), length_normalization=GUIDE_BM25_LENGTH_NORMALIZATION,
    )
    ranked = sorted(ranked, key=lambda match: match[1] * (1 + in_heading[match[0]]), reverse=True)
    return [passages[number] for number, _ in ranked if number in matching][:limit]


def quoted_answer(passages: list[dict]) -> str:
    """Without a language model the best passage is quoted as it is."""
    best = passages[0]
    return (f"Mình tìm thấy hướng dẫn này trong mục \"{best['heading'] or best['title']}\":\n\n{best['text']}"
            f"\n\n{source_line(passages[:1])}")


def source_line(passages: list[dict]) -> str:
    return "Nguồn: " + "; ".join(dict.fromkeys(passage["title"] for passage in passages))

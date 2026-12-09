"""Keep manually authored equation tags contiguous after additions to each chapter."""
from collections import defaultdict
import re

from phone_assistant.recommendation.recsys_data import ROOT

CHAPTER = ROOT / "docs/CHUONG_1_2.md"
TAG = re.compile(r"\\tag\{(?P<chapter>[12])\.[^}]+\}")


def main():
    text = CHAPTER.read_text(encoding="utf-8")
    counts = defaultdict(int)
    def replace(match):
        chapter = match.group("chapter")
        counts[chapter] += 1
        return "\\tag{" + chapter + "." + str(counts[chapter]) + "}"
    updated = TAG.sub(replace, text)
    if updated != text:
        CHAPTER.write_text(updated, encoding="utf-8")
    print(dict(counts))


if __name__ == "__main__":
    main()

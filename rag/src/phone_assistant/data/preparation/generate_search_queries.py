"""Write the synthetic queries of retrieval_study_v1 with a language model run through the Codex command line.

Targets and fact cards are fixed by a seed before the model is called.  The model sees only the card (never the title,
model number, identifier or description), and a query that copies the listing is rejected.  Every raw answer is kept,
accepted queries are appended as they arrive, so an interrupted run continues where it stopped.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import re
import subprocess
import tempfile

from phone_assistant.common.project_layout import PROJECT_ROOT, source_path
from phone_assistant.data.preparation.prepare_search_catalog import GROUPS, OUTPUT as CATALOG
from phone_assistant.recommendation.recsys_data import read_jsonl, sha256

PROTOCOL = PROJECT_ROOT / "config/experiments/retrieval_study_v1.json"
OUTPUT = CATALOG / "queries"
SEED = 20261127
TYPES = ("specification", "appearance", "brand", "need")
PARTS = {"train": 40, "validation": 25, "test": 65}  # per group and type
NUMERIC = ("storage_gb", "ram_gb", "screen_inch", "price")
SPECIFICATION = ("storage_gb", "ram_gb", "screen_inch", "connectivity", "noise_cancelling")
APPEARANCE = ("color", "form_factor")
NEED = ("connectivity", "noise_cancelling", "form_factor")
OVERLAP_WORDS = 5
ATTEMPTS = 3  # the first answer and at most two regenerations
UNIT_TOKEN = re.compile(r"\d+(\.\d+)?(gb|tb|mb|ghz|mhz|hz|inch|in|mm|mah|mp|hr|hrs|h|g|k|p|th|nd|rd|st)|[2345]g|wifi\d|usb\d")
INSTRUCTIONS = """You write search queries that shoppers would type or say to a shop assistant for electronics.
For every card below write exactly one query in English.
Rules:
- Use only what the card states. Express every item of "must_mention" naturally; invent no other requirement.
- query_type "specification": state the numbers with units or the capabilities. "appearance": state the colour or the
  visible form. "brand": name the brand. "need": describe a use or a need, with no brand and no numbers.
- "hints" only describe what the product is for. Do not copy their wording; never use five words in a row from them.
- Never write a model number or product code. One or two sentences, varied style, no greetings needed.
Do not run any command and do not read any file. Answer with only a JSON array: [{"id": "...", "query": "..."}, ...]
Cards:
"""


def words(text):
    return re.findall(r"[a-z0-9]+", text.casefold())


def listing_texts(record):
    return [record["title"], record["features"], record["description"], *record["details"].values()]


def looks_like_model_number(token):
    return (len(token) >= 4 and bool(re.search(r"[a-z]", token)) and bool(re.search(r"\d", token))
            and not UNIT_TOKEN.fullmatch(token))


def leakage(query, record):
    """Why the query gives its target away, or None."""
    tokens = words(query)
    if not tokens:
        return "empty"
    if record["item_id"].casefold() in query.casefold():
        return "identifier"
    if any(looks_like_model_number(token) for token in tokens):
        return "model_number"
    spans = {tuple(tokens[i:i + OVERLAP_WORDS]) for i in range(len(tokens) - OVERLAP_WORDS + 1)}
    for text in listing_texts(record):
        listed = words(text)
        if any(tuple(listed[i:i + OVERLAP_WORDS]) in spans for i in range(len(listed) - OVERLAP_WORDS + 1)):
            return "copied_words"
    return None


def candidates_for(kind, attributes):
    pool = {"specification": SPECIFICATION, "appearance": APPEARANCE, "brand": ("brand",), "need": NEED}[kind]
    return [name for name in pool if name in attributes]


def eligible(record, kind):
    attributes = record["attributes"]
    if not record["image_url"] or len(attributes) < 2:
        return False
    # A need query has to say what the product is for, so it needs at least one usable feature phrase.
    return bool(hint_phrases(record)) if kind == "need" else bool(candidates_for(kind, attributes))


def requirements(record, kind, rng):
    """0-3 attributes of the target the query has to express (diagnostic record of what was asked for)."""
    attributes = record["attributes"]
    main = candidates_for(kind, attributes)
    if kind == "need":
        chosen = rng.sample(main, min(len(main), rng.randint(0, 2)))
    else:
        chosen = rng.sample(main, min(len(main), 1 if kind == "brand" else rng.randint(1, 2)))
        others = [name for name in (*SPECIFICATION, *APPEARANCE, "price") if name in attributes and name not in chosen]
        chosen += rng.sample(others, min(len(others), rng.randint(0, 1)))
    return {name: attributes[name] for name in chosen}


def stated(name, value):
    if name == "price":
        limit = math.ceil(value * 1.15 / 10) * 10
        return f"price at most {limit} US dollars"
    if name == "storage_gb":
        return f"storage {value // 1024} TB" if value >= 1024 and value % 1024 == 0 else f"storage {value} GB"
    if name == "ram_gb":
        return f"RAM {value} GB"
    if name == "screen_inch":
        return f"screen {value:g} inches"
    if name == "connectivity":
        return "connection: " + " and ".join(value)
    if name == "noise_cancelling":
        return "has noise cancelling"
    return f"{name.replace('_', ' ')}: {value}"


def hint_phrases(record):
    """Short feature phrases without the brand; phrases with digits are dropped, as numbers would add requirements."""
    brand = set(words(record["brand"]))
    phrases = []
    for sentence in re.split(r"(?<=[.!?;])\s+|\s[-–|]\s", record["features"]):
        kept = [token for token in sentence.split() if not any(word in brand for word in words(token))][:12]
        if 4 <= len(kept) and not any(character.isdigit() for token in kept for character in token):
            phrases.append(" ".join(kept))
    return phrases


def card(slot, record):
    """The target of one slot and what the model is told about it: at most three hints, never the listing."""
    rng = random.Random(f"{SEED}:{slot['query_id']}:{record['item_id']}")
    required = requirements(record, slot["type"], rng)
    return {**slot, "item_id": record["item_id"], "requirements": required,
            "card": {"id": slot["query_id"], "product_group": slot["group"], "query_type": slot["type"],
                     "must_mention": [stated(name, value) for name, value in required.items()],
                     "hints": rng.sample(hint_phrases(record), min(len(hint_phrases(record)), 3))}}


class Targets:
    """One target per family, in an order fixed by the seed; a replacement takes the next unused family."""

    def __init__(self, records, used=()):
        self.records = {record["item_id"]: record for record in records}
        self.used = {self.records[item]["family"] for item in used}
        self.order = {}
        for group in GROUPS:
            rows = [record for record in records if record["group"] == group]
            random.Random(f"{SEED}:{group}").shuffle(rows)
            self.order[group] = rows

    def take(self, group, kind):
        for record in self.order[group]:
            if record["family"] not in self.used and eligible(record, kind):
                self.used.add(record["family"])
                return record
        raise ValueError(f"No eligible {group} family left for {kind} queries")


def plan(records, parts=PARTS):
    """Every query slot with its target. Test targets are drawn first so smaller parts cannot exhaust them."""
    targets = Targets(records)
    slots = []
    for part in sorted(parts, key=lambda name: name != "test"):
        for group in GROUPS:
            for number in range(parts[part]):
                for kind in TYPES:
                    slot = {"query_id": f"{part}-{group}-{kind}-{number:03d}", "part": part, "group": group,
                            "type": kind}
                    slots.append(card(slot, targets.take(group, kind)))
    return slots


def parse_answer(text):
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end < start:
        return {}
    try:
        rows = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return {}
    return {row["id"]: row["query"].strip() for row in rows
            if isinstance(row, dict) and isinstance(row.get("id"), str) and isinstance(row.get("query"), str)}


def codex_asker(binary, model, effort, raw):
    """Run one prompt in an empty directory with a read-only sandbox and keep the answer."""
    def ask(prompt):
        name = hashlib.sha256(prompt.encode()).hexdigest()[:16]
        raw.mkdir(parents=True, exist_ok=True)
        (raw / f"{name}.prompt.txt").write_text(prompt, encoding="utf-8")
        with tempfile.TemporaryDirectory() as empty:
            answer = Path(empty) / "answer.txt"
            subprocess.run([binary, "exec", "-m", model, "-c", f'model_reasoning_effort="{effort}"', "--sandbox",
                            "read-only", "--skip-git-repo-check", "-C", empty, "-o", str(answer), "-"],
                           input=prompt.encode("utf-8"), check=True, capture_output=True, timeout=900)
            text = answer.read_text(encoding="utf-8")
        (raw / f"{name}.answer.txt").write_text(text, encoding="utf-8")
        return text

    return ask


def append(path, rows):
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.writelines(json.dumps(row) + "\n" for row in rows)


def load(path):
    return read_jsonl(path) if path.exists() else []


def generate(records, ask, output, batch=20, parts=PARTS, limit=None):
    """Fill every slot; returns the number of slots still open (non-zero only when ``limit`` stopped the run)."""
    output.mkdir(parents=True, exist_ok=True)
    accepted_path, rejected_path = output / "queries.jsonl", output / "rejected.jsonl"
    accepted = {row["query_id"]: row for row in load(accepted_path)}
    rejected = load(rejected_path)
    by_id = {record["item_id"]: record for record in records}
    slots = {slot["query_id"]: slot for slot in plan(records, parts)}
    # Replay earlier replacements so that a resumed run asks for the same targets as an uninterrupted one.
    targets = Targets(records, [slot["item_id"] for slot in slots.values()])
    failures = Counter()
    for row in rejected:
        key = (row["query_id"], row["item_id"])
        failures[key] += 1
        if failures[key] == ATTEMPTS:
            slot = slots[row["query_id"]]
            slots[row["query_id"]] = card(slot, targets.take(slot["group"], slot["type"]))
    batches = 0
    while True:
        pending = [slot for query_id, slot in slots.items() if query_id not in accepted]
        if not pending or (limit is not None and batches >= limit):
            return len(pending)
        chunk = pending[:batch]
        prompt = INSTRUCTIONS + json.dumps([slot["card"] for slot in chunk], ensure_ascii=False, indent=1)
        # A retried batch must not reuse the file of the first try.
        attempt = sum(failures[(slot["query_id"], slot["item_id"])] for slot in chunk)
        answers = parse_answer(ask(prompt + (f"\n(retry {attempt})" if attempt else "")))
        batches += 1
        if not any(slot["query_id"] in answers for slot in chunk):
            raise ValueError("The model returned no usable answer; see the raw folder")
        for slot in chunk:
            query_id, record = slot["query_id"], by_id[slot["item_id"]]
            query = answers.get(query_id, "")
            reason = leakage(query, record) if query else "missing"
            if reason is None:
                row = {key: slot[key] for key in ("query_id", "part", "group", "type", "item_id", "requirements")}
                accepted[query_id] = {**row, "query": query}
                append(accepted_path, [accepted[query_id]])
                continue
            append(rejected_path, [{"query_id": query_id, "item_id": slot["item_id"], "type": slot["type"],
                                    "reason": reason, "query": query}])
            failures[(query_id, slot["item_id"])] += 1
            if failures[(query_id, slot["item_id"])] >= ATTEMPTS:
                slots[query_id] = card(slot, targets.take(slot["group"], slot["type"]))
        print(f"batch {batches}: {len(accepted)}/{len(slots)} accepted", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", required=True, help="path of the codex executable")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--effort", default="low")
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--batch", type=int, default=20)
    parser.add_argument("--limit", type=int, help="stop after this many model calls")
    args = parser.parse_args()
    contract = {"protocol_sha256": sha256(PROTOCOL), "catalog_sha256": sha256(args.catalog / "catalog.jsonl"),
                "source_sha256": sha256(source_path("generate_search_queries.py")), "model": args.model,
                "reasoning_effort": args.effort, "seed": SEED, "batch": args.batch,
                "provenance": "synthetic queries written by a language model, not queries from real users"}
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "contract.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != contract:
        raise ValueError("These queries were started with another setup; use a new output")
    path.write_text(json.dumps(contract, indent=2), encoding="utf-8")
    remaining = generate(read_jsonl(args.catalog / "catalog.jsonl"),
                         codex_asker(args.codex, args.model, args.effort, args.output / "raw"),
                         args.output, batch=args.batch, limit=args.limit)
    print(f"{remaining} queries still to write")


if __name__ == "__main__":
    main()

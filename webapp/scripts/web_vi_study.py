"""web_vi_study_v1 (config/experiments/web_vi_study_v1.json): channel weights on Vietnamese queries over the web's posts.

Stages, in order:
  export  copy every post the AI service indexes to catalog.json (needs the stack running) and print its SHA-256
  cards   draw the query targets, split them by target post and write one fact card per query (no query is written)

Run:  python -X utf8 webapp/scripts/web_vi_study.py export
      python -X utf8 webapp/scripts/web_vi_study.py cards
"""
import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = json.loads((ROOT / "config" / "experiments" / "web_vi_study_v1.json").read_text(encoding="utf-8"))
OUT = ROOT / "webapp" / "docs" / "ket_qua" / "web_vi_study_v1"
CONTAINER = "backend-ai-service-1"
SEED = PROTOCOL["split"]["seed"]
GROUPS = ("dien-thoai", "laptop", "tai-nghe")
TYPES = tuple(PROTOCOL["queries"]["types"])
SEEDING_NOTICE = "Bài đăng minh hoạ tạo từ dữ liệu công khai Amazon Reviews 2023"
FIELDS = ("title", "description", "categorySlug", "brand", "model", "price", "condition", "conditionPercent",
          "specs", "imageUrls")
# Specs that say something a shopper could ask for by number or capability.
SPEC_FIELDS = {"ramGb", "storageGb", "screenInch", "batteryHealth", "batteryMah", "refreshHz", "mainCameraMp",
               "wiredChargeW", "batteryWh", "weightKg", "cpu", "gpu", "connectivity", "noiseCancelling", "panelType"}

DUMP = """
import json, sys
sys.path.insert(0, "/app")
from store import Store
print(json.dumps(Store("/app/data/ai.sqlite3").posts(), ensure_ascii=False))
"""


def export(_):
    raw = subprocess.run(["docker", "exec", CONTAINER, "python", "-X", "utf8", "-c", DUMP], check=True,
                         capture_output=True, text=True, encoding="utf-8").stdout
    posts = {int(post_id): post for post_id, post in json.loads(raw).items()}
    catalog = []
    for post_id in sorted(posts):
        post = posts[post_id]
        row = {"id": post_id, **{field: post.get(field) for field in FIELDS}}
        row["origin"] = "en" if (post.get("description") or "").startswith(SEEDING_NOTICE) else "vi"
        row["family"] = family(row)
        catalog.append(row)
    expected = PROTOCOL["catalog"]["expected_counts"]
    counts = Counter(row["categorySlug"] for row in catalog)
    if {group: counts[group] for group in GROUPS} != {group: expected[group] for group in GROUPS}:
        sys.exit(f"catalog counts {dict(counts)} differ from the protocol {expected}: update the protocol first")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "catalog.json"
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(catalog)} posts {dict(counts)} origin {dict(Counter(r['origin'] for r in catalog))}")
    print(f"sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


def family(row):
    if row.get("model"):
        return "|".join(part.strip().lower() for part in (row["categorySlug"], row["brand"] or "", row["model"]))
    return f"post:{row['id']}"


def banned_words(row):
    words = set()
    for value in (row.get("brand"), row.get("model")):
        words.update(word.lower() for word in re.findall(r"\w+", value or "") if len(word) > 1)
    if row["origin"] == "en":
        # Amazon titles start with the maker's name, also when the post's brand field is "Khác".
        first = re.findall(r"\w+", row["title"] or "")
        if first:
            words.add(first[0].lower())
    return words


def phrases(row):
    banned = banned_words(row)
    if row["origin"] == "vi":
        pieces = re.split(r"[.\n;!?]+|, ", row["description"] or "")
        limit = 10
    else:
        pieces = re.split(r"[,()\[\]|/–-]+", row["title"] or "")
        limit = 4
    kept = []
    for piece in pieces:
        words = [word for word in piece.split() if word.strip()]
        if not words or any(re.search(r"\d", word) for word in words):
            continue
        if any(re.sub(r"\W", "", word).lower() in banned for word in words):
            continue
        if row["origin"] == "en":
            words = words[:limit]
        elif len(words) > limit:
            continue
        text = " ".join(words).strip(" :")
        if len(text) > 3 and text.lower() not in (k.lower() for k in kept):
            kept.append(text)
    return kept[:3]


def base_card(row):
    return {"group": row["categorySlug"], "specs": dict(row["specs"] or {}), "price": row["price"],
            "condition": row["condition"], "phrases": phrases(row)}


def supported_types(row, card):
    types = []
    if any(field in SPEC_FIELDS for field in card["specs"]):
        types.append("specification")
    if card["specs"].get("color"):
        types.append("appearance")
    if row.get("brand") and row["brand"] != "Khác":
        types.append("brand")
    if card["phrases"] or card["specs"]:
        types.append("need")
    return types


def cards(_):
    catalog = json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))
    rng = random.Random(SEED)
    by_group = defaultdict(list)
    for row in catalog:
        by_group[row["categorySlug"]].append(row)

    # Split by target post, within each group: half the posts to validation, half to test.
    split_of = {}
    for group in GROUPS:
        ids = sorted(row["id"] for row in by_group[group])
        rng.shuffle(ids)
        for index, post_id in enumerate(ids):
            split_of[post_id] = "validation" if index < len(ids) / 2 else "test"

    queries = []
    for group in GROUPS:
        need = PROTOCOL["queries"]["per_group_text"][group]
        rows = {}
        for row in by_group[group]:
            if supported_types(row, base_card(row)):
                rows[row["id"]] = row
            else:
                print(f"post {row['id']} stays in the catalog but cannot be a target: its card supports no query type")
        order = []
        while len(order) < need:  # every post once before any post twice
            ids = sorted(rows)
            rng.shuffle(ids)
            order.extend(ids)
        type_count = Counter()
        used = defaultdict(set)
        for post_id in order[:need]:
            row = rows[post_id]
            card = base_card(row)
            options = [t for t in supported_types(row, card) if t not in used[post_id]] or supported_types(row, card)
            chosen = min(options, key=lambda t: (type_count[t], TYPES.index(t)))
            type_count[chosen] += 1
            used[post_id].add(chosen)
            if chosen == "brand":
                card["brand"] = row["brand"]
            queries.append({"qid": f"q{len(queries) + 1:03d}", "target": post_id, "family": row["family"],
                            "origin": row["origin"], "split": split_of[post_id], "type": chosen, "card": card})

    path = OUT / "cards.json"
    path.write_text(json.dumps(queries, ensure_ascii=False, indent=1), encoding="utf-8")
    table = Counter((q["card"]["group"], q["split"], q["type"]) for q in queries)
    for group in GROUPS:
        for split in ("validation", "test"):
            print(group, split, {t: table[(group, split, t)] for t in TYPES})
    print("origin", dict(Counter((q["split"], q["origin"]) for q in queries)))
    print(f"{len(queries)} cards, sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    stages = {"export": export, "cards": cards}
    parser.add_argument("stage", choices=stages)
    args = parser.parse_args()
    stages[args.stage](args)

"""How many demo posts the catalogue of models recognises, and which specs it fills in.

Run inside the ai-service container (it reads the live index read-only):
    docker exec -i backend-ai-service-1 python - < webapp/scripts/measure_catalog_coverage.py
"""
import json
import sqlite3
import sys
from collections import Counter

sys.path.insert(0, "/app")
from search import catalog  # noqa: E402

FIELDS = ("panelType", "refreshHz", "batteryMah", "wiredChargeW", "mainCameraMp", "weightKg", "batteryWh")
db = sqlite3.connect("file:/app/data/ai.sqlite3?mode=ro", uri=True)
posts = [json.loads(payload) for (payload,) in db.execute("SELECT payload FROM posts")]
total, hit = Counter(), Counter()
before, after = Counter(), Counter()
for post in posts:
    category = post.get("categorySlug")
    total[category] += 1
    hit[category] += catalog.match(post) is not None
    for field in FIELDS:
        before[field] += (post.get("specs") or {}).get(field) not in (None, "")
        after[field] += catalog.value(post, field) is not None
result = {"posts": len(posts), "by_category": {c: {"matched": hit[c], "total": total[c]} for c in total},
          "matched": sum(hit.values()), "specs_before": dict(before), "specs_after": dict(after),
          "catalogue_models": len(catalog.load())}
print(json.dumps(result, ensure_ascii=False, indent=1))

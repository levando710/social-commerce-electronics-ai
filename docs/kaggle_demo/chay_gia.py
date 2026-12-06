"""Chạy price.py của web trên vài bài mẫu và lưu kết quả (mô hình giá không rời khỏi máy).

Chạy bằng .venvs/pricing: python -X utf8 -B docs/kaggle_demo/chay_gia.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "webapp" / "ai-service"))

from listing.price import PriceEstimator  # noqa: E402

POSTS = {item["id"]: item for item in json.loads((HERE / "bai_dang.json").read_text(encoding="utf-8"))}
estimator = PriceEstimator.load()
rows = []
for post_id in (1, 3, 8, 9, 13, 15):
    post = POSTS[post_id]
    result = estimator.estimate(post)
    if not result.get("enough"):
        rows.append({"bài": post["title"], "giá gợi ý": "chưa đủ thông tin"})
        continue
    rows.append({
        "bài": post["title"], "ngành": post["categorySlug"], "giá gợi ý": f"{result['price']:,}",
        "khoảng": f"{result['low']:,} – {result['high']:,}", "sai số trung vị": f"{result['medianError']:.0%}",
        "tin tương tự": result["similarCount"], "cảnh báo": ", ".join(result["warnings"]),
    })
note = (f"Ngành có mô hình giá: {', '.join(estimator.categories())}. Khoảng giá được dựng để chứa khoảng 57-65% "
        "tin trong tập kiểm tra, nên giá thật vẫn có thể nằm ngoài.")
(HERE / "gia_da_chay.json").write_text(json.dumps({"ket_qua": rows, "ghi_chu": note}, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
print(json.dumps(rows, ensure_ascii=False, indent=1))

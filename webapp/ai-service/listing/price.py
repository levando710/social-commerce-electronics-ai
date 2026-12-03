"""Asking-price estimate for a post being written.

The models come from the pricing module (`train_listing_prices --export`) and are mounted, not
committed. A category without a model that passed its test gate answers "not available".
"""

import json
import logging
import math
import os
from pathlib import Path

from listing import listing_features as lf

CATEGORY_BY_SLUG = {"laptop": "laptop", "dien-thoai": "phone", "tai-nghe": "headphones"}
DEFAULT_DIR = Path(__file__).resolve().parents[1] / "price_model"
FEW_SIMILAR = 20
# Above this median error on test rows the author is told the figure is only a rough guide.
ROUGH_ERROR = 0.25
# Specs the estimate depends on most; the form is asked for them when neither field nor text states them.
WANTED = {
    "laptop": {"cpuFamily": "cpu_family", "ramGb": "ram_gb", "storageGb": "storage_gb"},
    "phone": {"storageGb": "storage_gb"},
    "headphones": {"style": "kind", "connectivity": "wireless"},
}


def _round(value: float) -> int:
    """Three significant figures: more would suggest a precision the estimate does not have."""
    step = 10 ** max(int(math.floor(math.log10(value))) - 2, 0)
    return int(round(value / step) * step)


class PriceEstimator:
    def __init__(self, models: dict):
        self.models = models

    @classmethod
    def load(cls, directory=None) -> "PriceEstimator":
        directory = Path(directory or os.environ.get("AI_PRICE_MODEL_DIR") or DEFAULT_DIR)
        models = {}
        for category in lf.CATEGORIES:
            folder = directory / category
            try:
                meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
                model = None
                if meta["baseline"] is None:
                    from catboost import CatBoostRegressor

                    model = CatBoostRegressor()
                    model.load_model(str(folder / "model.cbm"))
                models[category] = (meta, model)
            except FileNotFoundError:
                continue
            except Exception:  # a broken model must not stop search or chat
                logging.getLogger(__name__).warning("Price model for %s could not be loaded", category)
        return cls(models)

    def categories(self) -> list[str]:
        return sorted(self.models)

    def estimate(self, post: dict) -> dict:
        category = CATEGORY_BY_SLUG.get(post.get("categorySlug"))
        if category not in self.models:
            return {"available": False}
        meta, model = self.models[category]
        condition = post.get("condition")
        listing = {
            "category": category,
            "title": post.get("title") or "",
            "description": post.get("description") or "",
            "brand": post.get("brand") or "",
            "model": post.get("model") or "",
            "condition": "new" if condition == "NEW" else "used",
            "conditionPercent": post.get("conditionPercent"),
            "specs": {key: value for key, value in (post.get("specs") or {}).items() if value not in (None, "")},
        }
        row = lf.build_row(listing, meta)
        missing = [form for form, name in WANTED[category].items() if row[name] == "unknown" or row[name] != row[name]]
        known_line = row["line"] != "unknown"
        # Without a recognised line, a brand and most of the main specs, a figure would be a guess about nothing.
        if not known_line and (row["brand"] == "unknown" or 2 * len(missing) >= len(WANTED[category])):
            return {"available": True, "enough": False, "missingSpecs": missing,
                    "unknownBrand": row["brand"] == "unknown"}
        if model is None:
            log_price = next(meta["baseline"][key][0] for key in lf.baseline_keys(category, row)
                             if key in meta["baseline"])
        else:
            from catboost import Pool

            names = meta["features"]
            data = Pool([[row[name] for name in names]], feature_names=names,
                        cat_features=[names.index(name) for name in meta["categorical"]])
            log_price = float(model.predict(data)[0])
        low, high = meta["range_log"]
        similar = meta["support"].get(f"{row['brand']}|{row['line']}" if known_line else row["brand"], 0)
        warnings = []
        if meta["median_ape"] > ROUGH_ERROR:
            warnings.append("rough_category")
        if row["brand"] not in meta["brands"]:
            warnings.append("unknown_brand")
        if not known_line:
            warnings.append("unknown_model")
        elif similar < FEW_SIMILAR:
            warnings.append("few_similar")
        if condition == "POOR":
            warnings.append("poor_condition")
        return {
            "available": True,
            "enough": True,
            "price": _round(math.exp(log_price)),
            "low": _round(math.exp(log_price + low)),
            "high": _round(math.exp(log_price + high)),
            "rangeCoverage": round(meta["range_coverage"], 2),
            "medianError": round(meta["median_ape"], 3),
            "similarCount": similar if known_line else 0,
            "trainedRows": meta["trained_rows"],
            "missingSpecs": missing,
            "warnings": warnings,
            "modelVersion": meta["protocol"],
        }

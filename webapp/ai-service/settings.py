from pathlib import Path

from pydantic import BaseModel, Field, FiniteFloat, model_validator


class RecommendationConfig(BaseModel):
    # text_weight is the value the untrained baseline content_profile_cold chose on validation in group_study_v1.
    # Everything else was set by hand and has not been evaluated: event weights, history length, and how much the
    # same kind of device, like specs and price, and recent searches add to the content similarity.
    text_weight: FiniteFloat = Field(default=0.5, ge=0, le=1)
    view_weight: FiniteFloat = Field(default=1.0, gt=0)
    save_weight: FiniteFloat = Field(default=3.0, gt=0)
    like_weight: FiniteFloat = Field(default=2.0, gt=0)
    history_limit: int = Field(default=50, ge=1)
    message_weight: FiniteFloat = Field(default=4.0, gt=0)
    category_weight: FiniteFloat = Field(default=0.3, ge=0)
    spec_weight: FiniteFloat = Field(default=0.4, ge=0)
    search_weight: FiniteFloat = Field(default=0.3, ge=0)
    search_limit: int = Field(default=5, ge=0)
    # Hand-set like the rest. An event counts half as much for every history_half_life newer events (0 turns it off);
    # diversity is the MMR share given to closeness to the profile, the rest penalises likeness to listings already
    # picked (1 turns it off).
    history_half_life: FiniteFloat = Field(default=20.0, ge=0)
    diversity: FiniteFloat = Field(default=0.7, ge=0, le=1)


class RankingConfig(BaseModel):
    version: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    a: FiniteFloat
    b: FiniteFloat
    c: FiniteFloat
    k0: FiniteFloat = Field(ge=0)
    weights: dict[str, FiniteFloat]
    channel_depth: int = Field(default=100, ge=1)
    recommendation: RecommendationConfig = Field(default_factory=RecommendationConfig)

    @model_validator(mode="after")
    def validate_ranking(self):
        if not 0 <= self.b < self.c:
            raise ValueError("Ranking coefficients must satisfy 0 <= b < c")
        if "bm25" not in self.weights or any(weight < 0 for weight in self.weights.values()):
            raise ValueError("Ranking requires nonnegative channel weights including bm25")
        return self

    @classmethod
    def load(cls):
        path = Path(__file__).parent / "config" / "ranking.json"
        return cls.model_validate_json(path.read_text(encoding="utf-8"))

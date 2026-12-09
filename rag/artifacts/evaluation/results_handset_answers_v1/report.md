# Handset answer diagnostic

Small same-provider generation/judge development diagnostic; not human labels, official Ragas or test accuracy.

```json
{
  "query_ids": [
    "samsung128_vi_0",
    "apple128_vi_0",
    "battery4000_vi_0"
  ],
  "max_api_calls": 6,
  "generator_retries": 0,
  "judge_retries": 0,
  "contexts_source_sha256": "9f51839c27c99bbc451642fe4f69ca331a2b3ba5d123d25c3b57019116d59de8",
  "source_sha256": "276e0f95f3368bc1830bfa3174620dc944464a0cc780bd01cb61089f51a2d0fb",
  "scope": "Small same-provider generation/judge development diagnostic; not human labels, official Ragas or test accuracy.",
  "api_calls_attempted": 4,
  "requested_answers": 3,
  "generated": 1,
  "judged": 0,
  "statuses": {
    "samsung128_vi_0": "generation_failed",
    "apple128_vi_0": "judge_failed",
    "battery4000_vi_0": "generation_failed"
  },
  "claim_metrics": {
    "claims": 0,
    "supported": 0,
    "unsupported": 0,
    "unknown": 0,
    "judge_coverage": null,
    "faithfulness": null,
    "context_unsupported_rate": null
  },
  "records_sha256": "c700cbb0b3b72d46597924aa3cfe4b9a9c12ab3a55b2adb1012911a1d26e6847",
  "limitations": [
    "Three development examples only; same-provider judge may be biased.",
    "Exact quote validation does not replace human semantic checking.",
    "Errors/unknown claims are retained; no zero-hallucination claim if generation/judgment is missing.",
    "No multi-turn generation, user satisfaction or robustness rate is measured."
  ],
  "answer_relevance_reverse_question_cosine": null,
  "judge_coverage": null
}
```

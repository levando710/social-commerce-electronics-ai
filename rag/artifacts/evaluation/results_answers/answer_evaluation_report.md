# Answer evaluation diagnostic

custom same-provider LLM judge; small diagnostic, not official Ragas or human labels

Hallucination proxy: context_unsupported_rate among judged claims; unknown labels excluded with coverage reported

```json
{
  "decoupled": {
    "generated": 3,
    "requested": 3,
    "judged": 3,
    "faithfulness": 1.0,
    "faithfulness_denominator": 3,
    "context_unsupported_rate": 0.0,
    "context_unsupported_rate_denominator": 3,
    "answer_relevance_reverse_question_cosine": 0.7583462397257487,
    "answer_relevance_reverse_question_cosine_denominator": 3,
    "judge_coverage": 1.0,
    "judge_coverage_denominator": 3
  },
  "coupled": {
    "generated": 3,
    "requested": 3,
    "judged": 1,
    "faithfulness": 1.0,
    "faithfulness_denominator": 1,
    "context_unsupported_rate": 0.0,
    "context_unsupported_rate_denominator": 1,
    "answer_relevance_reverse_question_cosine": 0.8514899611473083,
    "answer_relevance_reverse_question_cosine_denominator": 1,
    "judge_coverage": 1.0,
    "judge_coverage_denominator": 1
  }
}
```

Generation/judge errors remain failures, never converted to zero hallucination. Manual claim labels are blank.

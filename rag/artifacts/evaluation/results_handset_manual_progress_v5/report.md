# Tiến độ đánh giá thủ công

Trạng thái: awaiting_human_labels
Đã chấm 0/137 cặp; 0 câu đủ nhãn để so sánh công bằng.

Nhãn trống/uncertain không được tính là sai. Khi chưa có nhãn, các metric là null.

```json
{
  "bm25": {
    "fully_rated_top5_queries": 0,
    "common_queries": 0,
    "metrics_on_common_queries": {
      "precision_strict@5": null,
      "precision_including_partial@5": null,
      "pooled_ndcg@5": null
    }
  },
  "rewrite_guard": {
    "fully_rated_top5_queries": 0,
    "common_queries": 0,
    "metrics_on_common_queries": {
      "precision_strict@5": null,
      "precision_including_partial@5": null,
      "pooled_ndcg@5": null
    }
  }
}
```

Provided manual labels, not independently verified reviewer identities.
Only common fully reviewed top5 queries enter method comparisons; coverage is reported.
NDCG ideal is the judged two-method candidate pool, not the full catalog. No full-catalog recall claim.
Metrics macro-average over available intent groups. Unreviewed/uncertain labels are not negative votes.
No quality scores for missing generated answers; offline catalog summaries are not evaluated as LLM outputs.

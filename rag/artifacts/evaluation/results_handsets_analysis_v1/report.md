# Kết quả gợi ý riêng cho điện thoại

Catalog 1002; train 11403; validation/test 152/152.

| Model | HR@10 | NDCG@10 |
|---|---:|---:|
| pop | 0.18421 | 0.09307 |
| lightgcn | 0.11623 | 0.06039 |
| vbpr | 0.23026 | 0.13000 |
| bm3 | 0.25439 | 0.13708 |
| graph_text_only | 0.11842 | 0.06128 |
| graph_multimodal | 0.12719 | 0.06615 |
| graph_multimodal_gcl | 0.15789 | 0.08328 |

## Paired-user bootstrap

| Comparison | Metric | Delta | 95% interval |
|---|---|---:|---|
| lightgcn_minus_pop | hr@10 | -0.06798 | [-0.13816, -0.00439] |
| lightgcn_minus_pop | ndcg@10 | -0.03268 | [-0.06886, -0.00028] |
| vbpr_minus_pop | hr@10 | 0.04605 | [-0.02193, 0.11623] |
| vbpr_minus_pop | ndcg@10 | 0.03693 | [-0.01107, 0.08352] |
| bm3_minus_pop | hr@10 | 0.07018 | [0.00658, 0.13377] |
| bm3_minus_pop | ndcg@10 | 0.04402 | [0.00614, 0.08078] |
| graph_multimodal_minus_graph_text_only | hr@10 | 0.00877 | [-0.00877, 0.02851] |
| graph_multimodal_minus_graph_text_only | ndcg@10 | 0.00486 | [-0.00276, 0.01292] |
| graph_multimodal_gcl_minus_graph_multimodal | hr@10 | 0.03070 | [-0.00000, 0.06140] |
| graph_multimodal_gcl_minus_graph_multimodal | ndcg@10 | 0.01713 | [-0.00164, 0.03554] |

- Automatically screened handset candidates; not a human-verified full catalog.
- Review-based chronological user holdouts, static catalog and activity-conditioned evaluation users.
- All test targets warm in v2; does not establish cold-item performance.
- Intervals resample paired users after averaging the existing seeds; do not capture training-data uncertainty.
- No dialogue, answer grounding or human preference-study claim; all methods kept even when worse than Pop.

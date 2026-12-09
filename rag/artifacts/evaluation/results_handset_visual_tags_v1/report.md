# BM25 + coarse visual tags: handset baseline

Coarse Pillow brightness/color/aspect tags appended to metadata BM25. A weak baseline only, not semantic vision or phone-condition evidence.

| Cohort | P@10 | Recall@10 | NDCG@10 | MRR@10 |
|---|---:|---:|---:|---:|
| development | 0.4250 | 0.1465 | 0.4266 | 0.5914 |
| test | 0.4281 | 0.1526 | 0.4375 | 0.6112 |

Criteria benchmark already inspected; added baseline is exploratory, not an independent new test.
Questions mainly express brand/specs, not visual colors or condition. Automatic qrels are not human relevance.
Main multimodal model still uses real CLIP; no replacement by these coarse tags.

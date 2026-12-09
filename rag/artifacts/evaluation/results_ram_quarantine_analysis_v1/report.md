# Ablation: bỏ trường RAM cấu trúc nghi vấn

| Model | Metric | Raw | Quarantine | Delta | Paired-user 95% interval |
|---|---|---:|---:|---:|---|
| graph_multimodal | hr@10 | 0.12719 | 0.12061 | -0.00658 | [-0.02412, 0.01096] |
| graph_multimodal | ndcg@10 | 0.06615 | 0.06597 | -0.00017 | [-0.00756, 0.00725] |
| graph_multimodal_gcl | hr@10 | 0.15789 | 0.15132 | -0.00658 | [-0.02851, 0.01754] |
| graph_multimodal_gcl | ndcg@10 | 0.08328 | 0.07412 | -0.00916 | [-0.02289, 0.00354] |

Exploratory after observing raw benchmark and suspicious metadata, not an unseen confirmatory test.
Quarantine is a conservative heuristic, not human-confirmed corrected RAM. Free-text descriptions remain unchanged.
Same nominal seeds/config; changed spec-node count can alter random initialization/augmentation streams.
Paired-user intervals conditional on existing seeds; no training-data uncertainty or multiple-testing correction.
No automatic production model replacement based on test results; no API calls or LLM-quality inference.

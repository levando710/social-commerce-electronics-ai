# Phân tích ablation và nhóm người dùng

Chênh lệch = mô hình thứ hai trừ mô hình thứ nhất. CI bootstrap theo user, sau khi trung bình qua seed; không dùng để chọn model theo test.

| So sánh | Δ HR@10 [CI 95%] | Δ NDCG@10 [CI 95%] |
|---|---:|---:|
| vbpr_minus_lightgcn | -0.0185 [-0.0276, -0.0100] | -0.0066 [-0.0108, -0.0025] |
| graph_multimodal_minus_graph_text_only | -0.0023 [-0.0057, +0.0011] | -0.0012 [-0.0028, +0.0002] |
| graph_multimodal_gcl_minus_graph_multimodal | -0.0072 [-0.0159, +0.0008] | +0.0015 [-0.0028, +0.0056] |

## Nhóm có hội thoại mô phỏng

| Mô hình | User | HR@10 mean | NDCG@10 mean |
|---|---:|---:|---:|
| lightgcn | 38 | 0.0088 | 0.0028 |
| vbpr | 38 | 0.0000 | 0.0000 |
| bm3 | 38 | 0.0000 | 0.0000 |
| graph_text_only | 38 | 0.0000 | 0.0000 |
| graph_multimodal | 38 | 0.0000 | 0.0000 |
| graph_multimodal_gcl | 38 | 0.0088 | 0.0034 |

## Giới hạn

- Exploratory paired-user bootstrap conditional on the trained seeds, not a new model-selection criterion.
- Does not model uncertainty from resampling training data or source-dataset selection.
- Conversational targets are simulated; offline first-query ranking is not a user study.
- IR qrels contain one target, not complete relevance judgments.

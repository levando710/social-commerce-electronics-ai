# Phân tích ablation và nhóm người dùng

Chênh lệch = mô hình thứ hai trừ mô hình thứ nhất. CI bootstrap theo user, sau khi trung bình qua seed; không dùng để chọn model theo test.

| So sánh | Δ HR@10 [CI 95%] | Δ NDCG@10 [CI 95%] |
|---|---:|---:|
| vbpr_minus_lightgcn | -0.0293 [-0.0412, -0.0176] | -0.0279 [-0.0357, -0.0196] |
| graph_multimodal_minus_graph_text_only | +0.0090 [+0.0046, +0.0138] | +0.0049 [+0.0030, +0.0071] |
| graph_multimodal_gcl_minus_graph_multimodal | -0.0222 [-0.0344, -0.0111] | -0.0124 [-0.0200, -0.0052] |

## Nhóm có hội thoại mô phỏng

| Mô hình | User | HR@10 mean | NDCG@10 mean |
|---|---:|---:|---:|
| lightgcn | 36 | 0.0000 | 0.0000 |
| vbpr | 36 | 0.0000 | 0.0000 |
| bm3 | 36 | 0.0000 | 0.0000 |
| graph_text_only | 36 | 0.0000 | 0.0000 |
| graph_multimodal | 36 | 0.0000 | 0.0000 |
| graph_multimodal_gcl | 36 | 0.0000 | 0.0000 |

## Giới hạn

- Exploratory paired-user bootstrap conditional on the trained seeds, not a new model-selection criterion.
- Does not model uncertainty from resampling training data or source-dataset selection.
- Conversational targets are simulated; offline first-query ranking is not a user study.
- IR qrels contain one target, not complete relevance judgments.

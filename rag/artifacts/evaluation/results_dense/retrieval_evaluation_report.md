# Báo cáo đánh giá retrieval

Báo cáo này so sánh BM25 baseline với hybrid retriever hiện tại.
Nhãn liên quan được xác định theo bộ tiêu chí trong `evaluation/queries.json`.
Bước đánh giá này không gọi LLM; mục tiêu là đo chất lượng truy xuất evidence.

## Dữ liệu đánh giá

- Số document: 1136
- Số truy vấn đánh giá: 50
- Số document liên quan lớn nhất trên một truy vấn: 1020
- Số document liên quan nhỏ nhất trên một truy vấn: 1

## Metric trung bình

| Phương án | P@1 | R@1 | NDCG@1 | MRR@1 | Cov@1 | P@3 | R@3 | NDCG@3 | MRR@3 | Cov@3 | P@5 | R@5 | NDCG@5 | MRR@5 | Cov@5 | P@10 | R@10 | NDCG@10 | MRR@10 | Cov@10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bm25_text_only | 0.800 | 0.016 | 0.800 | 0.800 | 0.800 | 0.747 | 0.037 | 0.759 | 0.830 | 0.860 | 0.724 | 0.057 | 0.739 | 0.839 | 0.900 | 0.702 | 0.118 | 0.727 | 0.842 | 0.920 |
| bm25 | 0.820 | 0.016 | 0.820 | 0.820 | 0.820 | 0.767 | 0.037 | 0.780 | 0.840 | 0.860 | 0.768 | 0.058 | 0.778 | 0.845 | 0.880 | 0.734 | 0.119 | 0.760 | 0.851 | 0.920 |
| semantic_tfidf | 0.620 | 0.012 | 0.620 | 0.620 | 0.620 | 0.647 | 0.031 | 0.642 | 0.677 | 0.740 | 0.660 | 0.064 | 0.658 | 0.700 | 0.840 | 0.682 | 0.106 | 0.681 | 0.719 | 0.980 |
| hybrid | 0.880 | 0.017 | 0.880 | 0.880 | 0.880 | 0.887 | 0.042 | 0.885 | 0.920 | 0.960 | 0.864 | 0.063 | 0.869 | 0.920 | 0.960 | 0.824 | 0.104 | 0.843 | 0.920 | 0.960 |
| intent_hybrid | 0.920 | 0.017 | 0.920 | 0.920 | 0.920 | 0.880 | 0.044 | 0.891 | 0.940 | 0.960 | 0.852 | 0.064 | 0.868 | 0.940 | 0.960 | 0.800 | 0.105 | 0.830 | 0.940 | 0.960 |
| dense_text | 0.580 | 0.005 | 0.580 | 0.580 | 0.580 | 0.587 | 0.013 | 0.586 | 0.650 | 0.740 | 0.564 | 0.018 | 0.570 | 0.665 | 0.800 | 0.546 | 0.035 | 0.555 | 0.678 | 0.920 |
| sparse_dense_text | 0.680 | 0.007 | 0.680 | 0.680 | 0.680 | 0.707 | 0.026 | 0.701 | 0.750 | 0.840 | 0.704 | 0.039 | 0.701 | 0.771 | 0.940 | 0.702 | 0.074 | 0.702 | 0.777 | 0.980 |
| dense_clip | 0.560 | 0.004 | 0.560 | 0.560 | 0.560 | 0.513 | 0.015 | 0.527 | 0.633 | 0.720 | 0.492 | 0.023 | 0.509 | 0.641 | 0.760 | 0.466 | 0.043 | 0.485 | 0.654 | 0.860 |
| sparse_dense_clip | 0.700 | 0.008 | 0.700 | 0.700 | 0.700 | 0.747 | 0.027 | 0.735 | 0.780 | 0.880 | 0.736 | 0.042 | 0.731 | 0.796 | 0.960 | 0.720 | 0.080 | 0.724 | 0.799 | 0.980 |
| intent_sparse_dense_clip | 0.740 | 0.008 | 0.740 | 0.740 | 0.740 | 0.707 | 0.023 | 0.718 | 0.790 | 0.840 | 0.688 | 0.040 | 0.702 | 0.814 | 0.940 | 0.666 | 0.076 | 0.683 | 0.817 | 0.960 |

## Mức cải thiện của Hybrid so với BM25

| Metric | Mức cải thiện |
|---|---:|
| precision@1 | 7.32% |
| recall@1 | 0.72% |
| ndcg@1 | 7.32% |
| mrr@1 | 7.32% |
| coverage@1 | 7.32% |
| precision@3 | 15.65% |
| recall@3 | 14.22% |
| ndcg@3 | 13.42% |
| mrr@3 | 9.52% |
| coverage@3 | 11.63% |
| precision@5 | 12.50% |
| recall@5 | 9.03% |
| ndcg@5 | 11.79% |
| mrr@5 | 8.88% |
| coverage@5 | 9.09% |
| precision@10 | 12.26% |
| recall@10 | -11.86% |
| ndcg@10 | 10.82% |
| mrr@10 | 8.13% |
| coverage@10 | 4.35% |

## Mức cải thiện của Intent Hybrid so với Hybrid

| Metric | Mức cải thiện |
|---|---:|
| precision@1 | 4.55% |
| recall@1 | -0.21% |
| ndcg@1 | 4.55% |
| mrr@1 | 4.55% |
| coverage@1 | 4.55% |
| precision@3 | -0.75% |
| recall@3 | 3.89% |
| ndcg@3 | 0.67% |
| mrr@3 | 2.17% |
| coverage@3 | 0.00% |
| precision@5 | -1.39% |
| recall@5 | 1.77% |
| ndcg@5 | -0.15% |
| mrr@5 | 2.17% |
| coverage@5 | 0.00% |
| precision@10 | -2.91% |
| recall@10 | 0.40% |
| ndcg@10 | -1.46% |
| mrr@10 | 2.17% |
| coverage@10 | 0.00% |

## Diễn giải dùng trong báo cáo

- Precision@K đo tỷ lệ sản phẩm liên quan trong K kết quả đầu.
- Recall@K đo tỷ lệ tài liệu liên quan được tìm thấy trong K kết quả đầu.
- NDCG@K đánh giá chất lượng xếp hạng, ưu tiên kết quả liên quan ở vị trí cao.
- MRR đo vị trí xuất hiện của kết quả liên quan đầu tiên.
- Coverage@K đo tỷ lệ truy vấn có ít nhất một kết quả liên quan trong K kết quả đầu.
- Đây là đánh giá retrieval, không phải đánh giá chất lượng sinh câu trả lời của LLM.
- Intent Hybrid bổ sung bước hiểu truy vấn/query rewriting trước khi truy xuất evidence.

## Cấu hình neural retrieval

- Fusion: weighted RRF(k=60), BM25=1, text=1, CLIP=0.5; candidates=80/channel
- Sparse input: text-only BM25, excludes Pillow visual tags for image ablation
- Labels: Criterion-based relevance, not human judgments; no claims about answer faithfulness
- Language: CLIP query encoder is English-centric; no claim of multilingual visual alignment

### Ablation trên cùng bộ truy vấn

| So sánh | Δ P@5 | Δ NDCG@5 | Δ MRR@5 |
|---|---:|---:|---:|
| sparse_dense_clip − sparse_dense_text | +0.0320 | +0.0302 | +0.0250 |
| intent_sparse_dense_clip − sparse_dense_clip | -0.0480 | -0.0284 | +0.0180 |

### Độ trễ retrieval

- CPU wall clock, encoders warm, query cache cleared per method; excludes generation
- Warm-up encoders: 13.61 s.

| Phương án | Mean ms/query |
|---|---:|
| dense_text | 51.57 |
| sparse_dense_text | 47.33 |
| dense_clip | 40.05 |
| sparse_dense_clip | 81.88 |
| intent_sparse_dense_clip | 130.60 |

Các chênh lệch trên là kết quả mô tả của tập thử hiện tại, chưa chứng minh ý nghĩa thống kê.

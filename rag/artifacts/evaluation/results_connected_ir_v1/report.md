# IR trên câu hỏi mô phỏng gắn đúng người dùng và mục tiêu

Test có một nhãn đích/query; các item khác chưa được đánh giá đầy đủ. Không diễn giải P@K như precision được con người xác minh.

| Phương án | User | Query | P@5 theo qrel | Recall@10 | NDCG@10 | MRR@10 | Coverage@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| bm25 | 36 | 72 | 0.0222 | 0.1389 | 0.0889 | 0.0733 | 0.0446 |
| bm25_visual_tags | 36 | 72 | 0.0222 | 0.1389 | 0.0889 | 0.0733 | 0.0442 |
| dense_text | 36 | 72 | 0.0167 | 0.1111 | 0.0605 | 0.0452 | 0.0634 |
| dense_clip | 36 | 72 | 0.0111 | 0.0556 | 0.0486 | 0.0463 | 0.0807 |
| hybrid | 36 | 72 | 0.0333 | 0.2083 | 0.1129 | 0.0836 | 0.0663 |

## Giới hạn

- First user message from LLM simulation, not observed human conversation.
- Precision/recall/NDCG/MRR use incomplete single-target qrels; not human-judged overall relevance.
- Coverage is unique top-K item share of the whole catalog.
- Raw Pillow tags are only a baseline; learned CLIP vectors supply the proposed visual representation.
- No query understanding/fact-rerank or response generation evaluation in this isolated IR experiment.
- English queries; no Vietnamese cross-modal result claimed.

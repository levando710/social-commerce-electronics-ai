# IR trên câu hỏi mô phỏng gắn đúng người dùng và mục tiêu

Test có một nhãn đích/query; các item khác chưa được đánh giá đầy đủ. Không diễn giải P@K như precision được con người xác minh.

| Phương án | User | Query | P@5 theo qrel | Recall@10 | NDCG@10 | MRR@10 | Coverage@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| bm25 | 38 | 76 | 0.0526 | 0.2763 | 0.2401 | 0.2289 | 0.0697 |
| bm25_visual_tags | 38 | 76 | 0.0526 | 0.2763 | 0.2401 | 0.2289 | 0.0703 |
| dense_text | 38 | 76 | 0.0447 | 0.2763 | 0.1776 | 0.1474 | 0.0841 |
| dense_clip | 38 | 76 | 0.0158 | 0.1316 | 0.0675 | 0.0483 | 0.1025 |
| hybrid | 38 | 76 | 0.0658 | 0.3553 | 0.2659 | 0.2367 | 0.0899 |

## Giới hạn

- First user message from LLM simulation, not observed human conversation.
- Precision/recall/NDCG/MRR use incomplete single-target qrels; not human-judged overall relevance.
- Coverage is unique top-K item share of the whole catalog.
- Raw Pillow tags are only a baseline; learned CLIP vectors supply the proposed visual representation.
- No query understanding/fact-rerank or response generation evaluation in this isolated IR experiment.
- English queries; no Vietnamese cross-modal result claimed.

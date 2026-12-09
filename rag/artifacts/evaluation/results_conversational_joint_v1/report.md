# Joint training với câu hỏi mô phỏng gắn đúng user và target

LLM-simulated first-query supervision grounded in review histories; no human dialogue claim; generator/encoders frozen

Control vẫn train query head; item vectors detach khỏi query loss. Hai nhánh joint cho query loss cập nhật graph, thêm JS ở nhánh bidirectional.

| Variant | RecSys HR@10 | RecSys NDCG@10 | Query HR@10 | Query NDCG@10 |
|---|---:|---:|---:|---:|
| gradient_decoupled | 0.0822 | 0.0557 | 0.0000 | 0.0000 |
| joint_retrieval | 0.0610 | 0.0426 | 0.0000 | 0.0000 |
| joint_bidirectional | 0.0602 | 0.0422 | 0.0000 | 0.0000 |

0.5 RecSys validation NDCG@10 + 0.5 query validation user-macro NDCG@10; then query, then RecSys; earliest ties

- One target per query, incomplete relevance labels.
- User-goal cohorts are disjoint but all prior user histories are transductive training context.
- Query metrics are retrieval-only, not answer faithfulness or interactive user benefit.
- Joint objective is prototype local architecture, not an official benchmark reproduction.

# Co-Guiding inference ablation

mechanistic inference ablation with one fixed real offline profile; query assignment is not observed user behavior

| Mode | P@5 | NDCG@5 | MRR@5 | Mean ms |
|---|---:|---:|---:|---:|
| decoupled | 0.8400 | 0.8551 | 0.9333 | 54.08 |
| rag_to_rec | 0.8400 | 0.8551 | 0.9333 | 53.79 |
| rec_to_rag | 0.8240 | 0.8344 | 0.9067 | 54.72 |
| coupled | 0.8240 | 0.8344 | 0.9067 | 56.91 |

No observed user-query-item triples; do not fabricate HR/NDCG for conversational recommendation.
All modes use the same conversational query plan and conservative catalog constraints. Unknown required facts abstain.
Differences demonstrate ranking mechanics on this query set, not a causal personalization improvement or learned joint objective.

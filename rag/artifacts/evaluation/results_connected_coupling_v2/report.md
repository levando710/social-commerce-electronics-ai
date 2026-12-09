# Co-Guiding inference ablation

Original first user utterance in every arm; query rewrite disabled to reuse identical frozen query vectors.

| Arm | Target recall@10 in retrieval | NDCG@10 | Target HR@10 in feed | Feed NDCG@10 | Abstention |
|---|---:|---:|---:|---:|---:|
| unguarded/decoupled | 0.2083 | 0.1129 | 0.0000 | 0.0000 | 0.0000 |
| unguarded/rag_to_rec | 0.2083 | 0.1129 | 0.0972 | 0.0684 | 0.0000 |
| unguarded/rec_to_rag | 0.2083 | 0.1078 | 0.0000 | 0.0000 | 0.0000 |
| unguarded/coupled | 0.2083 | 0.1078 | 0.0972 | 0.0632 | 0.0000 |
| guarded/decoupled | 0.2083 | 0.1269 | 0.0000 | 0.0000 | 0.0000 |
| guarded/rag_to_rec | 0.2083 | 0.1269 | 0.1667 | 0.1126 | 0.0000 |
| guarded/rec_to_rag | 0.2083 | 0.1269 | 0.0000 | 0.0000 | 0.0000 |
| guarded/coupled | 0.2083 | 0.1269 | 0.1667 | 0.1123 | 0.0000 |

Parser corrections followed inspection of v1 test failures (existing-phone references and comma-separated battery ranges). This is an exploratory re-evaluation on the same test cohort, not a new unseen test. No coupling weights or model parameters changed.

LLM-simulated first queries, one goal per user and two personas; no human study.
Unjudged products are not verified irrelevant. P@K is single-target judged precision only.
Feed quality measures query-conditioned target recovery, not long-term independent recommendation quality.
Hard constraints use heuristic title/spec parsing; rejection can be parser error or incomplete catalog evidence.
No multi-turn or generated-answer quality is measured.

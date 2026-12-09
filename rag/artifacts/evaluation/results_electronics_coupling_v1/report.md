# Co-Guiding inference ablation

Original first user utterance in every arm; query rewrite disabled to reuse identical frozen query vectors.

| Arm | Target recall@10 in retrieval | NDCG@10 | Target HR@10 in feed | Feed NDCG@10 | Abstention |
|---|---:|---:|---:|---:|---:|
| unguarded/decoupled | 0.3553 | 0.2659 | 0.0000 | 0.0000 | 0.0000 |
| unguarded/rag_to_rec | 0.3553 | 0.2659 | 0.2895 | 0.2388 | 0.0000 |
| unguarded/rec_to_rag | 0.3553 | 0.2498 | 0.0000 | 0.0000 | 0.0000 |
| unguarded/coupled | 0.3553 | 0.2498 | 0.2763 | 0.2155 | 0.0000 |
| guarded/decoupled | 0.2763 | 0.2133 | 0.0000 | 0.0000 | 0.0263 |
| guarded/rag_to_rec | 0.2763 | 0.2133 | 0.2368 | 0.1976 | 0.0263 |
| guarded/rec_to_rag | 0.2763 | 0.1999 | 0.0000 | 0.0000 | 0.0263 |
| guarded/coupled | 0.2763 | 0.1999 | 0.2368 | 0.1826 | 0.0263 |

Electronics extension of the fixed phone parser/feedback engine; no weights tuned on this cohort. Published first-query cohort previously used by a lexical baseline; not a wholly untouched benchmark. Generic Electronics parsing remains heuristic and unknown/violations are reported.

LLM-simulated first queries, one goal per user and two personas; no human study.
Unjudged products are not verified irrelevant. P@K is single-target judged precision only.
Feed quality measures query-conditioned target recovery, not long-term independent recommendation quality.
Hard constraints use heuristic title/spec parsing; rejection can be parser error or incomplete catalog evidence.
No multi-turn or generated-answer quality is measured.

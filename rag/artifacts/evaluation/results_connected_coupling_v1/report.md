# Co-Guiding inference ablation

Original first user utterance in every arm; query rewrite disabled to reuse identical frozen query vectors.

| Arm | Target recall@10 in retrieval | NDCG@10 | Target HR@10 in feed | Feed NDCG@10 | Abstention |
|---|---:|---:|---:|---:|---:|
| unguarded/decoupled | 0.2083 | 0.1129 | 0.0000 | 0.0000 | 0.0000 |
| unguarded/rag_to_rec | 0.2083 | 0.1129 | 0.0972 | 0.0684 | 0.0000 |
| unguarded/rec_to_rag | 0.2083 | 0.1078 | 0.0000 | 0.0000 | 0.0000 |
| unguarded/coupled | 0.2083 | 0.1078 | 0.0972 | 0.0632 | 0.0000 |
| guarded/decoupled | 0.1944 | 0.1199 | 0.0000 | 0.0000 | 0.0139 |
| guarded/rag_to_rec | 0.1944 | 0.1199 | 0.1528 | 0.1067 | 0.0139 |
| guarded/rec_to_rag | 0.1944 | 0.1199 | 0.0000 | 0.0000 | 0.0139 |
| guarded/coupled | 0.1944 | 0.1199 | 0.1528 | 0.1063 | 0.0139 |

LLM-simulated first queries, one goal per user and two personas; no human study.
Unjudged products are not verified irrelevant. P@K is single-target judged precision only.
Feed quality measures query-conditioned target recovery, not long-term independent recommendation quality.
Hard constraints use heuristic title/spec parsing; rejection can be parser error or incomplete catalog evidence.
No multi-turn or generated-answer quality is measured.

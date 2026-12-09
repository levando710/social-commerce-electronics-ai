# Handset metadata-criteria retrieval diagnostic

Cohort: test

| Method | P@10 | Recall@10 | NDCG@10 | MRR@10 | Coverage@10 |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.4281 | 0.1526 | 0.4375 | 0.6112 | 0.1377 |
| dense_text | 0.3125 | 0.0920 | 0.3487 | 0.6279 | 0.1188 |
| clip | 0.3875 | 0.1008 | 0.4188 | 0.6066 | 0.1417 |
| hybrid | 0.5688 | 0.1762 | 0.6000 | 0.8409 | 0.1367 |
| hybrid_guard | 0.9031 | 0.3171 | 0.9209 | 1.0000 | 0.1317 |
| rewrite_guard | 0.9281 | 0.3338 | 0.9317 | 0.9635 | 0.1188 |

Researcher-authored catalog-template diagnostic, not user dialogs, joint-training examples or an external untouched benchmark.
Independent raw structured metadata criteria, binary relevant/irrelevant and unjudged for missing fields; not human relevance labels.
Macro average over criteria, not independent paraphrase users.
Unjudged products count as nonrelevant in conventional P/R/NDCG; unjudged fractions are reported.
No query-user alignment or Co-Guiding personalization benefit is inferred from these catalog tasks.
Development queries may guide fixes; test criteria are evaluated separately after implementation is frozen.

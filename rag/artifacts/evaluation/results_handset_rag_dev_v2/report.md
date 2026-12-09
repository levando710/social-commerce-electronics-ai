# Handset metadata-criteria retrieval diagnostic

Cohort: development

| Method | P@10 | Recall@10 | NDCG@10 | MRR@10 | Coverage@10 |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.4219 | 0.1461 | 0.4250 | 0.5914 | 0.1188 |
| dense_text | 0.3406 | 0.0774 | 0.3565 | 0.4974 | 0.1118 |
| clip | 0.2437 | 0.0499 | 0.2329 | 0.3382 | 0.1307 |
| hybrid | 0.4781 | 0.1221 | 0.5098 | 0.7182 | 0.1287 |
| hybrid_guard | 0.8281 | 0.2749 | 0.8403 | 0.9167 | 0.1267 |
| rewrite_guard | 0.8500 | 0.2827 | 0.8530 | 0.9118 | 0.1208 |

Researcher-authored catalog-template diagnostic, not user dialogs, joint-training examples or an external untouched benchmark.
Independent raw structured metadata criteria, binary relevant/irrelevant and unjudged for missing fields; not human relevance labels.
Macro average over criteria, not independent paraphrase users.
Unjudged products count as nonrelevant in conventional P/R/NDCG; unjudged fractions are reported.
No query-user alignment or Co-Guiding personalization benefit is inferred from these catalog tasks.
Development queries may guide fixes; test criteria are evaluated separately after implementation is frozen.

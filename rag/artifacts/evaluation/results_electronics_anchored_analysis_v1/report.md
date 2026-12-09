# Semantic-anchored joint: validation-selected evaluation

Selected alpha: 0.1; reconstructed 18 checkpoints, test scored only nine selected runs.

| Arm | Rec HR@10 | Rec NDCG@10 | Query HR@10 | Query NDCG@10 |
|---|---:|---:|---:|---:|
| residual_detached | 0.043507 | 0.023997 | 0.254386 | 0.160551 |
| residual_joint | 0.045469 | 0.024986 | 0.197368 | 0.134504 |
| residual_bidirectional | 0.046614 | 0.025268 | 0.192982 | 0.133490 |

Frozen text query HR@10=0.276316, NDCG@10=0.177600

Follow-up development on a previously inspected test cohort; not an untouched confirmatory benchmark.
Alpha/checkpoints selected by validation before any test scoring in this new suite.
Three seeds and 38 simulated query-test users; paired-user intervals conditional on these seeds, no multiplicity correction.
Frozen text score is preserved additively but a nonzero residual can still worsen ranking.
Query retrieval and RecSys ranking do not measure generated-answer quality or user satisfaction.
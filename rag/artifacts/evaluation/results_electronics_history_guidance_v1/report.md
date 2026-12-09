# Train-history content guidance

Validation-selected common beta=0.0; alpha=0.1 remains frozen.

| Ranker | No history HR@10 | Guided HR@10 | No history NDCG@10 | Guided NDCG@10 |
|---|---:|---:|---:|---:|
| frozen_text | 0.276316 | 0.276316 | 0.177600 | 0.177600 |
| residual_detached | 0.254386 | 0.254386 | 0.160551 | 0.160551 |
| residual_joint | 0.197368 | 0.197368 | 0.134504 | 0.134504 |
| residual_bidirectional | 0.192982 | 0.192982 | 0.133490 | 0.133490 |

Train-positive-review content profiles are proxies, not live visitors' interaction histories.
Common beta chosen by validation; four ranker types weighted equally, seeds averaged within type.
Test cohort previously inspected; exploratory follow-up, no multiple-testing correction.
A positive history prior may hurt explicit current intentions; no adaptive gate tuned using test.
User bootstrap conditional on existing model seeds; no user study or generated-answer metric.
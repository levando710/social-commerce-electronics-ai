# Joint query training: checkpoint audit and paired analysis

Reconstructed 9 checkpoints from frozen inputs; reproduced query test ranks.

| Comparison | Task | Metric | Mean delta | Paired-user 95% interval |
|---|---|---|---:|---|
| joint_retrieval_minus_gradient_decoupled | recsys | hr@10 | -0.00589 | [-0.01129, -0.00082] |
| joint_retrieval_minus_gradient_decoupled | recsys | ndcg@10 | -0.00301 | [-0.00578, -0.00031] |
| joint_retrieval_minus_gradient_decoupled | query | hr@10 | -0.00439 | [-0.01316, 0.00000] |
| joint_retrieval_minus_gradient_decoupled | query | ndcg@10 | -0.00146 | [-0.00439, 0.00000] |
| joint_bidirectional_minus_joint_retrieval | recsys | hr@10 | -0.00049 | [-0.00196, 0.00098] |
| joint_bidirectional_minus_joint_retrieval | recsys | ndcg@10 | -0.00030 | [-0.00093, 0.00032] |
| joint_bidirectional_minus_joint_retrieval | query | hr@10 | 0.00000 | [0.00000, 0.00000] |
| joint_bidirectional_minus_joint_retrieval | query | ndcg@10 | 0.00000 | [0.00000, 0.00000] |
| joint_bidirectional_minus_gradient_decoupled | recsys | hr@10 | -0.00638 | [-0.01161, -0.00147] |
| joint_bidirectional_minus_gradient_decoupled | recsys | ndcg@10 | -0.00332 | [-0.00598, -0.00060] |
| joint_bidirectional_minus_gradient_decoupled | query | hr@10 | -0.00439 | [-0.01316, 0.00000] |
| joint_bidirectional_minus_gradient_decoupled | query | ndcg@10 | -0.00146 | [-0.00439, 0.00000] |

Paired-user percentile intervals conditional on the existing seeds; not training-data uncertainty.
38 simulated test-user goals, two query personas per goal. Results are not human judgments.
Composite validation checkpoint selection differs from earlier RecSys-only experiments.
Text-overlap audit uses casefold and whitespace normalization; it does not rule out semantic or pretraining overlap.
Exploratory comparisons, no multiple-testing correction; no parameter selection using this analysis.

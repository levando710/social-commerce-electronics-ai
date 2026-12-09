# Joint query training: checkpoint audit and paired analysis

Reconstructed 9 checkpoints from frozen inputs; reproduced query test ranks.

| Comparison | Task | Metric | Mean delta | Paired-user 95% interval |
|---|---|---|---:|---|
| joint_retrieval_minus_gradient_decoupled | recsys | hr@10 | -0.02116 | [-0.02983, -0.01302] |
| joint_retrieval_minus_gradient_decoupled | recsys | ndcg@10 | -0.01313 | [-0.01851, -0.00816] |
| joint_retrieval_minus_gradient_decoupled | query | hr@10 | 0.00000 | [0.00000, 0.00000] |
| joint_retrieval_minus_gradient_decoupled | query | ndcg@10 | 0.00000 | [0.00000, 0.00000] |
| joint_bidirectional_minus_joint_retrieval | recsys | hr@10 | -0.00081 | [-0.00271, 0.00081] |
| joint_bidirectional_minus_joint_retrieval | recsys | ndcg@10 | -0.00041 | [-0.00104, 0.00020] |
| joint_bidirectional_minus_joint_retrieval | query | hr@10 | 0.00000 | [0.00000, 0.00000] |
| joint_bidirectional_minus_joint_retrieval | query | ndcg@10 | 0.00000 | [0.00000, 0.00000] |
| joint_bidirectional_minus_gradient_decoupled | recsys | hr@10 | -0.02197 | [-0.03092, -0.01383] |
| joint_bidirectional_minus_gradient_decoupled | recsys | ndcg@10 | -0.01355 | [-0.01897, -0.00861] |
| joint_bidirectional_minus_gradient_decoupled | query | hr@10 | 0.00000 | [0.00000, 0.00000] |
| joint_bidirectional_minus_gradient_decoupled | query | ndcg@10 | 0.00000 | [0.00000, 0.00000] |

Paired-user percentile intervals conditional on the existing seeds; not training-data uncertainty.
36 independent simulated test users, two query personas per goal. Results are not human judgments.
Composite validation checkpoint selection differs from earlier RecSys-only experiments.
Exploratory comparisons, no multiple-testing correction; no parameter selection using this analysis.

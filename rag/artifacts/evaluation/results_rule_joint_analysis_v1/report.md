# Joint query training: checkpoint audit and paired analysis

Reconstructed 9 checkpoints from frozen inputs; reproduced query test ranks.

| Comparison | Task | Metric | Mean delta | Paired-user 95% interval |
|---|---|---|---:|---|
| joint_retrieval_minus_gradient_decoupled | recsys | hr@10 | -0.00439 | [-0.05263, 0.04605] |
| joint_retrieval_minus_gradient_decoupled | recsys | ndcg@10 | -0.00881 | [-0.03538, 0.01914] |
| joint_retrieval_minus_gradient_decoupled | query | hr@10 | 0.40789 | [0.30482, 0.51535] |
| joint_retrieval_minus_gradient_decoupled | query | ndcg@10 | 0.31064 | [0.23508, 0.39333] |
| joint_bidirectional_minus_joint_retrieval | recsys | hr@10 | 0.00439 | [0.00000, 0.01096] |
| joint_bidirectional_minus_joint_retrieval | recsys | ndcg@10 | 0.00167 | [0.00005, 0.00386] |
| joint_bidirectional_minus_joint_retrieval | query | hr@10 | 0.00000 | [0.00000, 0.00000] |
| joint_bidirectional_minus_joint_retrieval | query | ndcg@10 | -0.00012 | [-0.00199, 0.00118] |
| joint_bidirectional_minus_gradient_decoupled | recsys | hr@10 | 0.00000 | [-0.04825, 0.05263] |
| joint_bidirectional_minus_gradient_decoupled | recsys | ndcg@10 | -0.00714 | [-0.03361, 0.02076] |
| joint_bidirectional_minus_gradient_decoupled | query | hr@10 | 0.40789 | [0.30482, 0.51535] |
| joint_bidirectional_minus_gradient_decoupled | query | ndcg@10 | 0.31051 | [0.23529, 0.39227] |

Paired-user percentile intervals conditional on the existing seeds; not training-data uncertainty.
76 rule-generated test-user goals, two correlated language variants per goal; 294/304 validation+test texts also occur in train. Not human relevance, observed dialogue, or evidence of real preference understanding.
Composite validation checkpoint selection differs from earlier RecSys-only experiments.
Exploratory comparisons, no multiple-testing correction; no parameter selection using this analysis.

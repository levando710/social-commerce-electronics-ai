# Phân tích mô tả theo lịch sử và độ phổ biến

| Stratum | Users | Model | HR@10 | NDCG@10 |
|---|---:|---|---:|---:|
| history/one_train_item | 119 | bm3 | 0.24650 | 0.13196 |
| history/one_train_item | 119 | graph_multimodal | 0.12045 | 0.06071 |
| history/one_train_item | 119 | graph_multimodal_gcl | 0.14006 | 0.07169 |
| history/one_train_item | 119 | pop | 0.17647 | 0.08238 |
| history/two_or_more_train_items | 33 | bm3 | 0.28283 | 0.15556 |
| history/two_or_more_train_items | 33 | graph_multimodal | 0.15152 | 0.08575 |
| history/two_or_more_train_items | 33 | graph_multimodal_gcl | 0.22222 | 0.12507 |
| history/two_or_more_train_items | 33 | pop | 0.21212 | 0.13162 |
| target_popularity/train_degree_above_10 | 143 | bm3 | 0.27040 | 0.14571 |
| target_popularity/train_degree_above_10 | 143 | graph_multimodal | 0.13520 | 0.07031 |
| target_popularity/train_degree_above_10 | 143 | graph_multimodal_gcl | 0.16783 | 0.08852 |
| target_popularity/train_degree_above_10 | 143 | pop | 0.19580 | 0.09892 |
| target_popularity/train_degree_at_most_10 | 9 | bm3 | 0.00000 | 0.00000 |
| target_popularity/train_degree_at_most_10 | 9 | graph_multimodal | 0.00000 | 0.00000 |
| target_popularity/train_degree_at_most_10 | 9 | graph_multimodal_gcl | 0.00000 | 0.00000 |
| target_popularity/train_degree_at_most_10 | 9 | pop | 0.00000 | 0.00000 |

Exploratory descriptive strata on the observed test cohort, not an independent validation or causal explanation.
Groups have different users/target distributions; scores cannot isolate the effect of adding history.
No threshold/config/model changes are selected from these groups. Warm targets only; no cold-start conclusion.

# Shared ranking joint-loss prototype

shared graph/retrieval training prototype; not conversational joint supervision; generator frozen

positive TRAIN item metadata as proxy query; no held-out target features supplied as queries

| Variant | HR@10 mean | Std | NDCG@10 mean | Std |
|---|---:|---:|---:|---:|
| joint_control | 0.0230 | 0.0263 | 0.0125 | 0.0166 |
| joint_retrieval | 0.0402 | 0.0434 | 0.0247 | 0.0260 |
| joint_bidirectional | 0.0402 | 0.0434 | 0.0247 | 0.0260 |

Only 5 validation users / 58 test users. No claims of conversational recommendation improvement.
No test items/reviews are used as query supervision. Metadata inputs are catalog-alignment proxies, not observed conversations.

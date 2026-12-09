# Controlled missing-feedback comparisons

Actual train retention: 57.6687%; per-user ceiling, minimum one event.

| Comparison | Metric | Mean delta | Paired-user 95% interval |
|---|---|---:|---|
| full:GCL_minus_MM | hr@10 | -0.007197 | [-0.015865, +0.000818] |
| full:GCL_minus_MM | ndcg@10 | +0.001501 | [-0.002845, +0.005618] |
| sparse:GCL_minus_MM | hr@10 | +0.006052 | [-0.001145, +0.012594] |
| sparse:GCL_minus_MM | ndcg@10 | +0.005912 | [+0.002301, +0.009559] |
| graph_multimodal:sparse_minus_full | hr@10 | -0.014884 | [-0.023389, -0.006706] |
| graph_multimodal:sparse_minus_full | ndcg@10 | -0.006072 | [-0.009757, -0.002342] |
| graph_multimodal_gcl:sparse_minus_full | hr@10 | -0.001636 | [-0.008014, +0.004420] |
| graph_multimodal_gcl:sparse_minus_full | ndcg@10 | -0.001662 | [-0.005255, +0.001817] |

Fixed mask and dataset, conditional on existing training seeds; no mask/source-data uncertainty.
Only one missing-feedback regime; not a study of all sparsity/noise conditions.
Ceiling per-user retained counts explains why actual retention exceeds 50%; the minimum-one constraint also guarantees user presence.
No model or parameter selection based on these test comparisons.

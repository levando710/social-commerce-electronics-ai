# Electronics robustness: all planned fractions and masks

| Nominal keep | Mask | Actual keep | MM HR@10 | GCL HR@10 | MM NDCG@10 | GCL NDCG@10 |
|---|---|---:|---:|---:|---:|---:|
| 25% | 20261108 | 31.35% | 0.023553 | 0.032058 | 0.012014 | 0.015776 |
| 25% | 20261109 | 31.35% | 0.026660 | 0.030422 | 0.013471 | 0.014404 |
| 50% | 20261108 | 57.67% | 0.038927 | 0.044979 | 0.017236 | 0.023147 |
| 50% | 20261109 | 57.67% | 0.039254 | 0.039091 | 0.019345 | 0.018606 |
| 75% | 20261108 | 85.89% | 0.051685 | 0.043180 | 0.022804 | 0.021641 |
| 75% | 20261109 | 85.89% | 0.048741 | 0.041708 | 0.021681 | 0.021675 |

## Mean over both masks and all three model seeds

| Nominal keep | Metric | GCL minus MM | Paired-user 95% interval |
|---|---|---:|---|
| 25% | hr@10 | +0.006133 | [+0.002451, +0.009977] |
| 25% | ndcg@10 | +0.002347 | [+0.000483, +0.004268] |
| 50% | hr@10 | +0.002944 | [-0.002781, +0.008346] |
| 50% | ndcg@10 | +0.002586 | [-0.000532, +0.005616] |
| 75% | hr@10 | -0.007769 | [-0.015702, -0.000652] |
| 75% | ndcg@10 | -0.000584 | [-0.004694, +0.003221] |

Two fixed masks and three fixed training seeds; user bootstrap does not resample masks or training data.
All fractions share the same catalog, users and heldout events; not independent test populations.
Per-user ceiling changes actual retention; report actual values, not just nominal percentages.
Masks at different retain fractions are not required to be nested subsets of each other.
Follow-up exploratory robustness after the first sparse result was inspected; no multiple-testing correction.
Missing-feedback sensitivity does not establish denoising of real social relations or arbitrary robustness.
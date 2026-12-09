# Rule-generated phone joint integration pilot

Rule-generated target-metadata-conditioned proxy; not public observed dialogue, not human labels or evidence of real preference understanding.

30 epochs, three seeds; not real conversational benefit or directly comparable to 100-epoch RecSys-only results.

| Variant | RecSys HR@10 | Query target HR@10 |
|---|---:|---:|
| gradient_decoupled | 0.15789 | 0.46491 |
| joint_retrieval | 0.15351 | 0.87281 |
| joint_bidirectional | 0.15789 | 0.87281 |

Two language variants per goal are correlated; user-goal cohorts are disjoint but all train histories are transductive graph context.
Train query targets are already train-positive edges; query profiles exclude their goal, but graph training legitimately sees the train edge.
One held-out goal per query is incomplete relevance: many catalog phones satisfy the same brand/storage template.
Identical generic query texts may occur across cohorts with different target items; no unseen-language-generalization claim.
No query ASIN/model title, target review, future assistant answer or held-out interaction is inserted into model inputs.

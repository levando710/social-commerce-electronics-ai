# Invalidated: shared feature aliasing in BM3

Do not use this experiment for method comparisons. BM3 used trainable embeddings
sharing storage with the NumPy input arrays. Training modified the shared in-memory
features for later seeds/methods. Disk feature files were unchanged.

LightGCN/VBPR before BM3 and the independent IR experiment were not affected by
this ordering bug, but the combined experiment is superseded as a whole.

Detected by reconstructing selected graph checkpoints from the frozen disk inputs.
Fixed by cloning BM3 embedding inputs and checking the memory feature fingerprint.
Replacement: `results_connected_multimodal_v2`, with a fresh frozen-feature run.

# Historical experiment: shared-feature mutation discovered on 28/10/2026

BM3's trainable Embedding.from_pretrained inputs aliased the shared NumPy arrays.
Later BM3 seeds and graph methods therefore consumed in-memory features modified
by earlier BM3 training. The frozen disk feature files did not change.

LightGCN/VBPR and the first BM3 seed ran before contamination. The multi-seed BM3
and downstream graph comparisons in this historical report must not support
final method-effect claims. Source snapshots/reports are retained as audit history.

The exported graph vectors still permit prototype inference, but downstream
Co-Guiding experiments referring to them require a clean provenance rerun before
being presented as controlled metadata/CLIP-only results. Conditional answer
grounding judgments and standalone retrieval data are not invalidated by this bug.

Fixed by cloning the trainable BM3 inputs and a shared-feature fingerprint guard.
Current replacement: `results_connected_multimodal_v2` on the newer frozen split.

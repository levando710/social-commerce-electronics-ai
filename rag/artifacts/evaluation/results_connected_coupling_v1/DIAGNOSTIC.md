# Diagnostic run; superseded parser

This run retains its exact source snapshot and measured results. Inspection of its test errors identified two implementation defects:

- `10,000 mAh` could become an exact `0 mAh` constraint; ranges/minimums were treated as exact values.
- A reference to an already owned phone, e.g. “something to protect my phone”, was treated as a request to buy a phone, excluding accessories.

The parser was corrected with regression tests. Follow-up results in `results_connected_coupling_v2` reuse the same test cohort, so they are exploratory after test inspection, not a fresh confirmatory test. Coupling weights, recommender parameters and the frozen data/features were unchanged. Keep v1 for provenance; do not present the old guarded numbers as current application performance.

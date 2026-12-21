# Benchmarks and evidence

Run `python -B -m frontier.harness 'FRONTIER BENCHMARK'` for the local deterministic study. Report exact work counts separately from wall time and do not compare unlike work units. Report host tokens only from comparable measured receipts.

A controlled host study should use the same Astra build, enunciations, admissible tools, limits, and independent proof rubric for A (Astra alone), B (4.0/LOGOS 2.0) and C (5.0/FORGE 1.0). Keep entire mathematical families out of training, freeze policy and library snapshots before evaluation, and separate new proof, partial lemma, finite control, and inconclusive. Equal budgets include setup and replay. Token telemetry, when unavailable, is **unmeasured**, not zero.

Ablate synthesis, verified library reuse and reformulation individually and together. Check proof artifacts, not merely solved flags. Local controls do not establish generalization, research-level superiority, solutions to open Erdős problems or improvement over the same host alone. No extensive host campaign was run.

## Observed RC1 results

| Frozen local evaluation (7 cases, 4 source families) | Exact answers with accepted certificates |
| --- | ---: |
| All mechanisms | 6 |
| Without program synthesis | 4 |
| Without learned library | 6 |
| Without reformulation | 2 |

The remaining full-system case returned a verified interval, not an exact answer. On this same packet, library reuse reduced counted FORGE work from **405 to 222** without changing the 6 exact outcomes. These counts are internal operations, not tokens or FLOPs. The separate common-fragment comparison gave **5/5** exact natural-index polynomial summations for both the pinned 4.0 kernel and cold FORGE; neither won on completions. See [all eight local ablations and per-case replay receipts](benchmarks/forge50_observed.json) and [pinned 4.0 checkout receipt](benchmarks/forge50_pinned_legacy.json).

Run `python -B benchmarks/forge_poset_scope.py` from the checkout to reproduce the restricted-poset coverage census. This is a scope check, not part of the seven-case benchmark or evidence of a host advantage.

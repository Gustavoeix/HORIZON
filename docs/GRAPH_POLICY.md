# LOGOS typed-DAG strategy policy (experimental)

Use `"graph_policy": true` on `FRONTIER LEARN` to train, and on `FRONTIER DISCOVER` to route with this model. Omit it to keep the existing structural policy and portfolio. Add `"ablate": ["graph_policy"]` to remove only the DAG model while retaining all other policy parameters; `"unlearned": true` removes the whole trained policy. Held-out requests use `"evaluation": true` and cannot train.

The encoder builds a bounded DAG of the typed statement and premises, preserving ordered argument roles, equal/shared subterms, alpha-safe binder references and canonical free-variable aliasing. Constants and uninterpreted symbols share type/size-class embeddings without being treated as equal. A 12-channel neural encoder backpropagates through graph messages, shared token embeddings and role gates. Action heads predict the chance of a verified result within the available grant and normalized log work. Their observation-count uncertainty is a routing heuristic, not a calibrated statistical interval. Prediction cannot certify a goal, change a premise, prune a proof rule, or give input access to untrusted code. Currently discovery inputs (maps, graphs, examples, samples) receive a coarse request-type token. Domain-specific structural encoders are future work.

Only deterministic, versioned events accepted by the proof feedback gate train the weights. Exact successful certificates and narrowly defined completed misses are handled separately from partials, timeouts, unfinished searches and unchecked sample fits; no untried action receives a label. Identical structural/action/grant/outcome/cost records within the bounded 2,048-event window do not inflate observation counts. The policy parameters and observations are JSON-replayable, subject to the existing trusted store. Historical events without graph fields still replay as before. The 160-node, 512-edge and 32-depth limits fall back to the baseline instead of truncating proof semantics. Usage is standalone Python, no model API calls or model-weight modifications.

The separate proof-edge policy gates training with `"train_search_policy": true`. It learns from independently replayed E4 proof transitions; `"ablate": ["search_policy"]` disables it. The DAG policy chooses an operator at the portfolio level; the edge policy only participates in the search kernel's own priorities. Neither is a verifier.

## Fixed curriculum control

Run `python -B benchmarks/graph_curriculum.py` for per-case records or add `--summary`. Training exposed both eligible actions for each of 24 addition/implication lessons (48 recorded attempts, 42 distinct graph updates). The evaluation pairs freeze one policy across 16 disjoint-generator product/conjunction controls, budget 12 per case. Each closure was checked independently through the certification entry point:

| Arm | Verified | First-attempt closures | Charged work |
|---|---:|---:|---:|
| DAG policy | 16/16 | 8 | 48 |
| DAG ablated | 16/16 | 8 | 48 |

The result is a tie, not a demonstrated gain. This local engineered curriculum shows only that the train/replay/freeze mechanism runs end to end. It is not unseen-corpus scientific validation, cross-disciplinary discovery, a token benchmark or a comparison against Astra. No tuning was performed against this holdout.

## Optional offline tools

`logos.graph_rehearsal.candidate` constructs a separate balanced rehearsal snapshot from canonical audited events supplied by the trusted local store. It interleaves at most one lesson per family per pass, caps retained events, and deduplicates observations. Adoption is never automatic: `gate` rejects a lost verified closure, an unchecked claim, mismatched work budgets or a tie. The gate expects genuinely held-out, independently replayed receipts and cannot generate them. This is bounded continual rehearsal, not general meta-learning or evidence that forgetting has been solved.

`logos.graph_tensor.scores` optionally applies the same Python-trained weights with real CPU float64 PyTorch tensor operations in an offline process. It does not import PyTorch inside the default worker. Install the optional PyTorch runtime separately, and run `python -B -m unittest tests.test_graph_optional -v` to check parity on a trained policy. There is no claim of higher throughput, gradient parity, contrastive learning or distillation.

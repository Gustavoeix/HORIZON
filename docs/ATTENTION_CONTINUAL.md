# Hierarchical attention and intermission learning

These optional components train and evaluate local LOGOS strategies, not host model weights. CPU PyTorch is needed only for these explicit commands. No neural output can certify a claim, change a premise, or reject a symbolic proof.

## Typed graph attention

The encoder builds a graph of typed terms, shared anonymous variable nodes, lexical binders, goal premises, and the root sequent. The token vocabulary never uses free variable names; operator declaration identity and nominal type identity are shared anonymous nodes. Directed role edges distinguish left/right operands, introduction of lexical scope, and goal/premise links. Two learned masked graph-attention stages exchange context; separate term, goal, premise and sequent channels are pooled in a second attention hierarchy. Token/edge encoding, the query/key/value weights, the pooling layers and action heads update on actual auditable outcomes. Maximum graph size is 160 nodes/640 edges; unsupported cases fall back instead of truncating the mathematical problem. The notation tests cover alpha-renaming, free renaming and premise permutations, not arbitrary semantic rewrites. The Weisfeiler–Lehman-style neighborhood fingerprint is a conservative duplicate screen, not an equivalence prover.

The public commands are:

| FRONTIER command | Input |
|---|---|
| `ATTENTION TRAIN` | `records`, optional `budget`, `epochs`, and an accepted typed `seed` model |
| `ATTENTION CALIBRATE` | `model`, distinct `records`, optional `budget` and `alpha` |
| `ATTENTION PREDICT` | `model`, typed `case`, optional matching `budget` and `calibration` |
| `ATTENTION EVALUATE` | `model`, `calibration`, third-set `records`, matching `budget` |

Each record is `{"family":"tag","case":{"goal":...},"action":"deduce"}`. Cases contain only typed MIR declarations, hypotheses and goal. Feedback is recorded only after replay-checking actual successful operator certificates or observing a fully classified bounded miss. A miss is about the operator, not a mathematical claim being false.

Calibration uses split-conformal nonconformity scores and a separate Jaccard novelty screen on role-graph token signatures. Training/calibration/evaluation reject overlapping family and notation fingerprints. The nominal conformal guarantee requires exchangeable examples and does not extend to arbitrary new mathematical domains; the novelty screen is heuristic. The controller abstains without calibration, when no action applies, for an out-of-distribution score, at an uncalibrated budget, or when its label set does not confidently contain only a verified success. An abstention is a handoff to the existing portfolio. The evaluation reports coverage, Brier score and selective error, including undefined error when no prediction is selected.

## Explicit rehearsal between missions

- `CONTINUAL STAGE`: `previous?`, `mission`, new `records`, separate `calibration`, separate `retention`, `budget?`, `epochs?`, `alpha?`. Runs old and new canonically deduplicated lessons, rehearses them round-robin across families, and warms a copied attention policy. It preserves historical calibration/probe fingerprints and family exclusions. Old retention probes are always carried forward. A staged result is proposed only; it is tied to the prior checkpoint and the submitted budgets.
- `CONTINUAL ACCEPT`: `previous?`, `staged`, `expected_stage`, optional `bootstrap`. Replay recalibrates and independently rechecks every retained control using the same work grant. Any lost verified closure, invalid claim, no gain at equal work, stale parent, or spillover from held-out cases prevents adoption. An explicit initial bootstrap can accept a no-loss tie to establish a baseline. On later ties the prior checkpoint is returned byte-for-byte. The adapter returns a versioned checkpoint; the host stores it and chooses whether to pass it to the next mission. There is no autonomous background retraining or deployment.
- Reptile-style verified support adaptation is still available under the separate advanced learning methods in [ADVANCED_GRAPH_LEARNING.md](ADVANCED_GRAPH_LEARNING.md). The attention experiment does not claim a separate meta-trained transformer or resistance to forgetting outside its retained probes.

## Fixed development result

Run `python -B -m unittest tests.test_attentive_continual -v` and `python -B benchmarks/attentive_continual.py` with optional CPU Torch installed. With PyTorch 2.6.0+cpu, three public-path tests passed. The four-record training loss decreased from 0.71391 to 0.62977. Post-calibration evaluation on three disjoint cases covered 2/3 labels with Brier score 0.27977, recommended none, and explicitly abstained on the unusual algebraic case. Selective error is undefined because no prediction was selected. On three exact intermission guard cases, the second snapshot had no lost verified result but no gain in result or work either, and the checkpoint remained unchanged. This is a verification of the mechanism, not evidence of empirical superiority.

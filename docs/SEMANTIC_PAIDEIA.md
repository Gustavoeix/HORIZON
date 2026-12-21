# Semantic PAIDEIA: provenance-bound mechanism routing

This local, deterministic pilot learns to select a proof mechanism from reviewed statement-level features. The mechanism, its proof role, the mathematical scope and the provenance are kept separately. The predictor sees only typed structure, goal family, reviewed premise-side tags and finite graph shape; it does not see the expected label, source locator, paper title, proof narrative or proof-role field. A suggestion is not proof. The finite tactic runner constructs an independent candidate certificate and passes it to a separate replay checker.

## Commands

- `FRONTIER SEMANTIC STATUS`: count records admitted by the independently reviewed historical manifest.
- `FRONTIER SEMANTIC TRAIN`: `records` plus optional bounded `epochs`.
- `FRONTIER SEMANTIC ROUTE`: `model` plus unlabeled typed `case` (domain, goal, structure, premise-side tags, optional exact finite instance).
- `FRONTIER SEMANTIC EVALUATE`: `base`, `support`, and `holdout`. The base-trained policy is the cold arm; the warm arm is adapted only on a disjoint support set. All three sets are checked for family, record-ID and graph-notation fingerprint overlap. The graph fingerprint is a conservative color-refinement screen, not a proof of arbitrary semantic non-duplication. Scientific studies still need human review for disguised overlap.

Each record declares statement, assumptions, mechanism, proof role, scope, and source/revision/locator/review metadata. Exact synthetic controls require certificate replay. A historical record additionally has to match an entire individually reviewed row in a pinned manifest; submitting the string “historical reviewed” does not suffice. Only explicitly scoped benign graph/order/topology cases are eligible. Raw archives and historical weights never enter training on their own.

## Historical provenance status

The pinned NOUS semantic summary reports 24,749 structural trajectories, 4,051 grounded sources, 20,698 pending sources and 6,580 expert steps, of which 677 had more than one available choice. The accompanying README describes conditional finite-order schemas, preliminary source references and no conjecture-success feedback. These aggregate files are **not** a set of fully audited proof trajectories. This synthetic pilot does not claim training on those 24,749 trajectories.

Two exact manuscript passages have now been individually admitted as `source_reviewed` rows: [M432 root-component count](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/Paired-states-and-Hamiltonian-cycles-in-cubic-bipartite-planar-graphs-September-24-2026/build/paper.tex#L598-L614) (double-counting), and [M336 Markov gluing](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/L1-Embeddings-of-Graphs-of-Bounded-Treewidth-September-23-2026/build/02-cut-laws.tex#L103-L166) (local-to-global). The NOUS join is at the manuscript/family level; there is no verified join to any individual historical trace span. The exact row bodies and Git blob IDs are pinned in `knowledge/semantic_paideia_historical.json`. Supervised fitting on these two independently reviewed source anchors completed; see `benchmarks/semantic_paideia_source_receipt.json`. With zero admitted historical traces and no separate reviewed evaluation cases for these mechanisms, this receipt does not report an accuracy or transfer gain.

## Exact finite controls

Run `python -B benchmarks/semantic_paideia.py` to generate the reproducible receipt. The three splits comprise 21 base, 14 support and 28 held-out exact synthetic graph cases. Goal and graph shape differ from labels; proofs/refutations are replayed with topological order or directed cycle; checked coloring or odd cycle; matching and equal-size cover; spanning tree or component cut. The learned cold and warm policies each returned 24/28 verified first tactics, compared with 16/28 for the fixed goal heuristic and 4/28 for the majority mechanism. Support adaptation changed parameters but did not improve the measured result. Fixed and learned first-tactic runs each charged 442 edge-work units. The simple fixed portfolio with the same per-case cap may try both relevant tactics and reached 28/28 at 602 charged units. The learned first-action choice used less work here but missed four certificates the full portfolio found. Charged work is not CPU time or token usage.

The test measures selecting and executing familiar finite tactics on a designed suite. It does not establish proof-method transfer on difficult unseen theorems, validate historical trajectory attribution, or show an advantage over a specialist graph algorithm or the base model.

# Semantic grounding admission (FRONTIER 3.7)

This admission boundary distinguishes three different kinds of evidence. Counts are **not additive estimates of one training corpus**.

| Tier | Count | Meaning |
|---|---:|---|
| Legacy structural-only | 24,749 | Aggregate structural trajectories reported in the pinned NOUS release, not proof trajectories admitted here |
| Source-reviewed manuscript | 2 | Human-readable mathematical role annotations at exact pinned manuscript loci, with no individual NOUS trace-to-span join |
| Newly curated, mechanically replayed | 2 | New explicit finite examples that implement those source methods and pass independent replay |

The pinned legacy aggregate reports 4,051 preliminary grounded records, 20,698 pending records, 6,566 proposed chains and 6,580 expert steps, of which 677 had a genuine choice. **Zero legacy proof trajectories were admitted.** This module never opens the raw history. A historical trace would need an immutable index-to-source-span join, typed hypotheses and conclusions with exact scope, and replay of every inferential step. A structural label, source excerpt, matching family ID, external review flag, or claimed proof status does not replace any of those.

## Allowed benign sources and new evidence

Both source anchors are pinned to OpenAI/math revision `25d68c071b4859f800ddbe07a3d51f37830104d2`. The package's exact two-row source manifest is also SHA-256 pinned; caller-supplied source links and evidence tiers are not accepted.

- `curated-M432-oriented-forest-01` uses the [root-component count](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/Paired-states-and-Hamiltonian-cycles-in-cubic-bipartite-planar-graphs-September-24-2026/build/paper.tex#L598-L614). On the submitted eight-vertex oriented forest it reconstructs components independently using disjoint-set structure, verifies the zero/one outdegrees, and checks that counting outgoing arcs gives exactly one root in each component. This includes the isolated vertex. It does not certify the paper's Hamiltonicity result or attribute the finite example to NOUS.
- `curated-M336-binary-gluing-01` uses [Markov gluing](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/L1-Embeddings-of-Graphs-of-Bounded-Treewidth-September-23-2026/build/02-cut-laws.tex#L103-L166). The explicit four-variable instance has three binary bags. A separate exact-rational checker verifies the tree and running intersection, local separator consistency, all 16 joint assignments (including eight zero-separator assignments), and agreement with every supplied bag law. It does not certify the paper's embedding bound or the universal gluing theorem.

Each evidence packet carries a statement, typed mathematical assumptions, a proof-role interpretation, a fixed scope, the reviewed source hash and the exact step ledger. Replaying a different input, a swapped source, an extra evidence tier or a changed step is rejected. Recognition of a source does not confer historical trace identity.

## Public entry points

- `FRONTIER GROUNDING STATUS` — tier counts, pinned historical revision and admission blockers.
- `FRONTIER GROUNDING SOURCE` with `source_id` — one of `NOUS-M432-root-components` or `NOUS-M336-markov-gluing`.
- `FRONTIER GROUNDING TRAJECTORY` with `trajectory_id` — one of the two curated finite trajectory IDs above, with its certificate and replay result.
- `FRONTIER GROUNDING VERIFY` with `certificate` — independent replay in the exact allowlisted scope.
- `FRONTIER GROUNDING TRAIN` with both `certificates` — requires two distinct mechanically replayed finite controls. Re-fits the existing semantic PAIDEIA classifier **only on the two reviewed manuscript-method labels**, not on unverified proof claims, proof discovery rewards or historical trajectories. The model hash is `3f12de52727578a526eb34c792151b137cb199c91a939bdb219faebf6f07b266`, the same as the previous source-only fit. The new receipts provide an admission gate, not additional learned signal. No held-out performance effect was measured.

Run `python -B -m unittest tests.test_grounding37 -v` to check the public calls, provenance denials, finite mathematical replays and replay-gated fit.

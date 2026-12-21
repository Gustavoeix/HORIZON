# Research with FORGE

Run CHECK first. Use a typed problem in `forge` and set a finite work budget. A stable mission name records private checkpoints. An `evaluation:true` request does not update the store or train on its task.

For example, integer lattice slices
`0 ≤ x ≤ k` for `0 ≤ k < n` produce a parametric counting problem. FORGE seeks the slice width polynomial, looks for a polynomial antidifference and replays the resulting count against the original inequalities. The verified statement is for the **declared family and quantifiers**, not merely a table of sampled counts.

```sh
python -B -m frontier.harness 'FRONTIER RESEARCH' - < examples/forge-lattice.json
python -B -m frontier.harness 'FRONTIER STATUS' '{"engine":"forge","mission":"lattice-demo"}'
python -B -m frontier.harness 'FRONTIER RESUME' '{"engine":"forge","mission":"lattice-demo","budget":20000}'
```

Use VERIFY with the same `forge` object and the full returned `certificate`. Omission, contradictory scopes and wrong proof tags must not be passed off as certificates. Use `learn:true` only for admissible research/development, never with `evaluation:true`.

Record source references and keep previous results accessible. Do not assert that a transformation is reversible unless the certified contract establishes both directions. Keep a research question open when it falls outside the executable fragment.

Inspect the provenance ledger with `FRONTIER FORGE CORPUS AUDIT`; this is an audit, not bulk training. `FRONTIER FORGE LIBRARY STATUS` reports the current library version. To undo one opt-in admission, use `FRONTIER FORGE LIBRARY ROLLBACK` with that version as `expected`. Neither command rolls back prior research receipts.

A held-out request is cold unless it explicitly names a frozen `library_version` (the immutable digest reported by the library status command). This opens the library read-only, does not read mission history, and cannot learn from the held-out request.

Other executable cases include bounded typed sequents and conjunctions of explicit subgoals, set packing and independent sets, rational-polynomial antidifferences, and binomial moments. See [reformulation details](docs/FORGE-REFORMULATIONS.md) for the input assumptions and exact scope of order counting and packing.

See [restricted integer images](docs/FORGE-GRID-IMAGE.md) and [uniform dependent random choice](docs/FORGE-UNIFORM-DRC.md) for exact additive and extremal methods. The latter certifies a guarantee for **every** simple bipartite graph with the supplied size and edge floor, not by enumerating that graph class.

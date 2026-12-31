# Research with PRISM

For open problems, start with [a directed mission](docs/RESEARCH-DIRECTION.md). Supply `spec` with the original wording, gaps and one central obstacle. A typed target is optional. See the [Erdős 60 question](examples/inquiry54_erdos60.json) and [six-round example](benchmarks/research_direction.py). Use `engine:"inquiry"` for that mission's STATUS and RESUME. Local evidence and a proof of the original typed target have separate statuses.

## Select and develop questions

[SCOUT](docs/LABORATORY.md) probes supplied typed problems under one allowance. Send `examples/scout.json` to `HORIZON SCOUT`. Its rankings guide selection. Check any resulting certificate against the question it actually answers. The same experiments run automatically in standalone and directed research on supported goals.

The [four-cycle case study](docs/ERDOS60-ENVELOPE.md) gives a proof for a restricted family and identifies the remaining hypothesis for the original question.

## Standalone typed work

Use [PRISM DISCOVER and TRANSLATE](docs/DISCOVERY.md) for finite structures, quantified first-order formulas and controlled records. Distinguish finite truth from a theorem over all models.

Run CHECK first. Use a typed problem in `prism` and set a finite work budget. A stable mission name records private checkpoints. An `evaluation:true` request does not update the store or train on its task.

For example, integer lattice slices
`0 ≤ x ≤ k` for `0 ≤ k < n` produce a parametric counting problem. PRISM seeks the slice width polynomial, looks for a polynomial antidifference and replays the resulting count against the original inequalities. The verified statement is for the **declared family and quantifiers**, not merely a table of sampled counts.

```sh
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/forge-lattice.json
python -B -m horizon.harness 'HORIZON STATUS' '{"engine":"prism","mission":"lattice-demo"}'
python -B -m horizon.harness 'HORIZON RESUME' '{"engine":"prism","mission":"lattice-demo","budget":20000}'
```

Use VERIFY with the same `forge` object and the full returned `certificate`. Omission, contradictory scopes and wrong proof tags must not be passed off as certificates. Use `learn:true` only for admissible research/development, never with `evaluation:true`.

Record source references and keep previous results accessible. Do not assert that a transformation is reversible unless the certified contract establishes both directions. Keep a research question open when it falls outside the executable fragment.

Inspect the provenance ledger with `HORIZON PRISM CORPUS AUDIT`; this is an audit, not bulk training. `HORIZON ATLAS ACTIVATE STATUS` reports the current library version. To undo one opt-in admission, use `HORIZON ATLAS ACTIVATE ROLLBACK` with that version as `expected`. Neither command rolls back prior research receipts.

A held-out request is cold unless it explicitly names a frozen `library_version` (the immutable digest reported by the library status command). This opens the library read-only, does not read mission history, and cannot learn from the held-out request.

Other executable cases include bounded typed sequents and conjunctions of explicit subgoals, set packing and independent sets, rational-polynomial antidifferences, and binomial moments. See [reformulation details](docs/FORGE-REFORMULATIONS.md) for the input assumptions and exact scope of order counting and packing.

See [restricted integer images](docs/FORGE-GRID-IMAGE.md) and [uniform dependent random choice](docs/FORGE-UNIFORM-DRC.md) for exact additive and extremal methods. The latter certifies a guarantee for **every** simple bipartite graph with the supplied size and edge floor, not by enumerating that graph class.

## Structure-based requests (5.1)

A structural request's `forge` value declares `objects`, `relations` and a
`target`. Relations bind explicitly to an object; the controller matches
its type and the target before running any mathematical operation. Keeping
the hypotheses explicit is part of the verification boundary.

Try `examples/forge51_erdos60_polynomial.json`: it asks PRISM to verify the
algebraic inequality used in the scoped [Erdős #60 pilot](docs/RESEARCH51-ERDOS60.md).
This example checks one sublemma, not the open conjecture.

Use `HORIZON PRISM CORPUS AUDIT '{"suite":"5.1"}'` to replay the
source-linked structural extraction and transfer checks. The 5.0 audit is
still the default. No corpus sweep or host call is performed by either command.

Try the [nested termination example](examples/forge51_nested_termination.json)
for a synthesized proof program, or
[incidence probabilities](examples/forge51_incidence_walk.json) for an exact
reformulation. The template, input data, discovered terms and verified
consequences are distinct. The [creative synthesis notes](docs/FORGE51_CREATIVE.md)
state the transition assumptions and explain why the solved nested example
requires more than one scalar affine rank.

Use `HORIZON PRISM CAPABILITIES` to inspect typed signatures, hypothesis
requirements, what is transformed and what must be replayed. Cost values are
route priorities, not empirical runtime. The
[cross-domain scalar example](examples/forge51-cross-domain-scalar.json)
compares values by discharging two separate proof obligations and replaying
the relation between their certified outputs.

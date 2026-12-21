# Independent release audit: nonlinear invariants and ranked terms

**Finding.** Four proof receipts and one counterexample receipt passed public
`FRONTIER RESEARCH` / `FRONTIER VERIFY` and an independent mathematical check.
This is evidence for the two languages below. It is not a score for creativity
or a demonstration of progress on a previously open conjecture.

## Protocol and reproduction

The five inputs, their expected behavior and the total budget per run (75,000)
were fixed before viewing solver outputs in
[`generalization51_audit_lock.json`](../benchmarks/generalization51_audit_lock.json).
SHA-256: `e5562b646b93d8af730f26a69ed84f8d7387bff49607c6e76d238de6a546f582`.
The evaluator knew the supported input languages; the controls are not a random
or blinded sample of research mathematics. These cases were not used for fitting.

From the candidate checkout, point to a second checkout of baseline commit
`04eb4b7b67ea5dc521c159e2bd92efbe5d151636`:

```sh
python -B benchmarks/generalization51_audit.py --baseline /path/to/baseline
python -B -m unittest discover -s tests -p test_release53_independent_controls.py
```

The script checks fingerprints of three matched-baseline source files; every
solver and verifier request uses a fresh CLI process. Full results and wall
measurements are in the [receipt](../benchmarks/generalization51_audit_results.json).
No samples, calls or tokens from a hosted model enter these comparisons.

## What the checks establish

* **First integrals.** For each of two maps and its inverse, the search had
  to construct a separating polynomial from raw coordinate updates, with no
  invariant supplied. The two cases encode coordinates shifted on curves
  `v-u²=constant` and `v-u³=constant`. A checker independent of search and
  replay verified each returned invariant by exact evaluation on a determining
  grid, not an arbitrary test set: each difference polynomial has degree on
  either axis at most the invariant degree times the greatest map degree.
  More than that many distinct points along both axes proves the identity
  identically. Different values at the endpoints then imply nonreachability
  under **every** finite word of updates. Giving an actually reachable target,
  restricting to degree one, or granting only one unit of search all returned
  open rather than an unsupported conclusion.
* **Term synthesis and equivalence.** Terms have nullary constants, a unary
  operation, and a binary ordered operation. A six-state table reduced to a
  four-state fold. Four contexts distinguish four realized states, proving a
  lower bound even without the solver's certificate; independent ground-term
  closure checks an explicit four-state model and the emitted model as upper
  bounds. A relabeled five-state implementation gives the same observation for
  every term. Modifying one binary transition changes the observation at
  `join(leaf,leaf)`; the evaluator checked both this elementary counterexample
  and the actual counterterm returned. In all three tasks, one unit correctly
  returned open.
* **Replay negatives.** All 13 altered requests were rejected: changed endpoints,
  a false polynomial, changed output observation, missing data, a wrong quotient
  observation, a non-closed relation or a nondistinguishing counterterm. Counts
  refer to replay requests, not independent theorems.
* **Prior expensive operation.** Both versions produced the same verified
  state count (10 down to 2), spent 4,267 discovery units, and matched the
  hand-derived two-register update on all 511 words of length up to eight.
  Four fresh runs per side, alternating the order, include CLI and worker
  startup in the wall times. The raw intervals overlap; the work counts are
  identical. This is compatibility evidence, not an established speed advantage.

## Interpretation of the seven criteria

| Criterion | What this audit supports | What it does not settle |
|---|---|---|
| Scientific rigor | Bound receipts, exact independent oracles and negative cases | External peer review, broad coverage |
| Implementation | Two distinct executable routes work end-to-end | Exhaustive verification of all routes |
| Simplicity | The same two public commands are sufficient | Overall codebase size or maintenance cost |
| Optimization | Matching legacy workspace cost; raw repeated timings | Superior total cost or host-token savings |
| Evolutionary discovery | These cases do not use evolutionary policy updates | Improved general-purpose learning |
| Mathematical creativity | Constructs an unstated polynomial or reducing fold | Novel mathematics outside its declared search space |
| Generalization/open synthesis | Universal conclusions for the supplied guarded mathematical languages | Open-ended synthesis, unrelated-family transfer or a solved open problem |

The final row combines the two closely related capability limits. No new
numeric grades are assigned by the implementers on the strength of this sample.

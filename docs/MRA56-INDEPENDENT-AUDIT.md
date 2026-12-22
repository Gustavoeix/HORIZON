# APEX: independent controls for unknown signatures and advice

The finite tables, law schemas, goal, bottlenecks and refusal criteria were frozen in [the fixture lock](../benchmarks/adaptive56_audit_lock.json) **before** looking at the candidate's code or answers. SHA-256: `67cf785ff1e999aee97441ea126c8f26c1319a7edc608b5afa6a8817b551c1cf`. These are feature-aware, author-designed controls, not a random or blind research benchmark. The two list-order comparisons below are supplemental. The test driver calls the public harness; its mathematical oracles do not import constructors or their checkers. [Raw, machine-readable results](../benchmarks/adaptive56_independent_results.json).

| Original problem | Independent check | Public result |
|---|---|---|
| Conveyor inspected in three colors, new two-sort signature | Following the orbit gives exactly four distinguishable motion columns and four readout columns. Every output term must be a readout of one of those motions. The returned program was interpreted independently, at all four inputs. | Target program verified in 52 search units. A second target is outside that set: complete obstruction replayed, 100 units. Budget 1 yielded OPEN, not impossibility. |
| Unseen rack/bin equation | For every model with `u(w(x))=x` and `l(w(x))=w(p(x))`, substitute the latter twice into `u(l(l(w(t))))` then the former once, obtaining `p(p(t))`. This is a general conditional proof, not finite model checking. As a separate control, enumerate all 256 two-point interpretations: eight satisfy both laws and none falsifies the equation. | Verified with both supplied laws, 42 units. With the intertwining law removed, the solver returned OPEN at 5,000 units. The independent oracle exhibited an actual countermodel: take wrap, unwrap and lift as identity; push constant zero; use t=1. Bounded search not finding a proof is not itself a refutation. |
| Horn problem with two conjunctive routes, a cyclic distraction and an irrelevant candidate | Enumerated all 32 subsets of the five optional premises. The two minimal repairs were {map, parity} and {map, balance, closure}; all three minimal cuts were {map}, {parity, balance}, {parity, closure}. | Diagnosis agreed, 138 units. It identifies `map` as necessary and `pretty` as irrelevant **in this rule set**. Does not assert that map is true. |
| Evidence-aware insight selection | Bind a required gap to a refuted recurrence, and bind an alternative support to true evidence. Only positive checked evidence is admissible. | With the false required gap, OPEN, no goal certificate. With both required gaps true, conditional Horn proof. A refutation substituted inside the proof was rejected. |
| Prior recurrence behavior | Same packet, evaluation settings, budget and interpreter as baseline `9a1083f`. | Verified in 34 local search units on both versions. |

Ten core mutation checks passed: changed original problems, modified inner programs/obstructions/equality steps/Horn boundaries, and three altered compact displays. Compact receipts were independently replayed against the original problem ID and card. Supplemental controls also rejected a nested refutation substituted as positive evidence.

**Selection control.** With exactly two dispatches available, the adaptive selector reached the goal when the first declared candidate was irrelevant; declared order did not. When the two useful candidates were already first, both reached the goal. Every arm used 208 logical units. This is improved choice in one ordering, not a speed, token or general efficiency result. Native generation and replay require no host calls in these controls. No actual Astra-only arm, token receipts or hosted inference costs were measured.

**Boundaries.** An unfamiliar operator spelling or a new well-typed signature is not an unknown mathematical semantics. The caller supplies finite carrier tables, or a symbolic signature and laws, or the Horn theory and bindings. Replaying a derivation cannot establish that a user's interpretation of a string atom is correct. Neither incompleteness at a bounded budget nor a few successful new signatures supports a claim of universal insight discovery, mathematical creativity on arbitrary open problems, or ratings of 8–9 on unspecified dimensions.

## Reproduce

```sh
python -B benchmarks/adaptive56_independent.py --baseline /path/to/9a1083f --output /tmp/mra-audit.json
python -B -m unittest tests.test_adaptive56_independent -v
```

The baseline path is optional if the old checkout is unavailable; omitting it deliberately omits the before/after control. The compact receipt checks use temporary local storage.

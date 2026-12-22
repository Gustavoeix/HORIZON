# Choosing the next checked insight

The APEX can receive a declared proof frontier and choose which mathematical
obligation to work on next. The choice is advice. A return path is a proof
**only in the supplied finite Horn model**, conditional on its hypotheses,
rules and the user's interpretation of its atoms. This is not an automatic
translation of an informal conjecture or an observation of a host's private
reasoning.

## Reproduce

From the checkout:

    python -B -m horizon.harness 'APEX' - < examples/forge56-adaptive-insight-selection.json
    python -B -m unittest tests.test_select56

The native kind is `adaptive_insight_selection`. The envelope has `forge`
and the shared constructor `budget`. Inside `forge`:

- `frontier` is a complete `reasoning_bottleneck` packet: declared hypotheses,
  candidate gap atoms, positive finite rules, and one goal.
- `bindings` maps **every** candidate gap to one exact original typed problem.
  Supported inputs are the checked recurrence, minimum Horn proof, proof macro,
  network boundary, sorted equational, finite operator synthesis and
  finite operator transport routes. The selector cannot call itself recursively.
- `candidates` lists an `id`, `gap`, optional `estimated_work` (positive integer)
  and optionally a full wrapped native `certificate`. If `problem` is repeated
  in a candidate, it must exactly match its binding. With no certificate the
  selector calls the native constructor. The estimate does not supply evidence.
- `policy` is `adaptive` or `declared`. `candidate_limit` (0–32) bounds actual
  dispatches. Optional `per_candidate_budget` caps each construction;
  the total outer logical budget is still enforced.

The scheduler uses the original frontier's complete family of minimal repairs.
It removes already discharged members, rejects supports no longer attainable
with available candidates, and compares remaining supports by the sum of the
cheapest declared estimates for each missing member. Ties favor candidates that
would complete the goal immediately, then those shared by more routes, then
individual cost and declaration order. It recomputes the choice after each
attempt; it does not infer which untried theorem is true. A default estimate
of one is not a learned competence prediction.

Only a native **positive** replay on the identical binding can introduce a
new seed. An exact counterexample is a finding about that binding, not a
refutation of the goal or a proof of an unrelated claim. An invalid certificate
is rejected, and search exhaustion is inconclusive. If a supplied rule attempts
to route a proof through a gap that has already been refuted, such a route is
not delivered; an independent unaffected route may still succeed. This is not
a global consistency check of all supplied rules. Rule interpretations are not
invented or certified by the scheduler.

The positive certificate combines checked seed receipts with only the original
Horn steps used to derive the goal. The public verifier replays every seed
against its original packet and checks the Horn steps again; neither estimated
cost nor scheduler preference can produce a proof. A lead insight gives one
actual verified operation (for example, the recurrence substitution), not a
list of tactic names. Callers can request the full returned witness rather
than relying on the compact card.

## Controlled comparison and limitations

The example provides an irrelevant candidate, a false conditional route, and
a true route through a geometric-difference recurrence. Both policies receive
the same diagnosis, 1,000 logical units, and a per-candidate allowance of 100.

| Policy | Attempt cap | Goal | Logical work |
| --- | ---: | --- | ---: |
| Adaptive | 1 | open | 51 |
| Declared | 1 | open | 51 |
| Adaptive | 2 | checked | 86 |
| Declared | 2 | open | 82 |
| Adaptive | 3 | checked | 86 |
| Declared | 3 | checked | 117 |

In the adverse control, the true route is listed first and the false route
looks cheaper. With one attempt declared order succeeds while adaptive fails.
These controls establish the mechanism, not a learned or universal speedup.
Allocation can still favor an inexpensive-looking false lead. The units are
charged diagnosis operations, native construction work and one per dispatch;
bounded ranking and replay overhead are timed separately from those units.
No host calls are made, no token savings inferred, and the example is not a
benchmark against a human or a language model. For unrepresented problems,
incomplete gap interpretations or inadequate budget, the correct result is
open.

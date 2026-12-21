# PAIDEIA 3.6: cost, scope shift, and guarded adaptation

This opt-in research component compares two exact finite positive-Horn tactics: indexed forward agenda and backward goal-cone construction followed by indexed propagation. The input contains only bounded atom identifiers, facts, implications, and a query. Outcomes are a checked derivation, a checked satisfying valuation excluding the query, or unknown because the work grant was exhausted. A false query never follows from a failed search.

Every charged cone edge, cone seal, agenda incidence and agenda seal appears in the trace and is independently replayed by a separate safe transition checker. It then verifies either a complete derivation or a closed countermodel against all original rules. Countermodels from a goal-cone run set atoms outside the proof-relevant cone to true and still check closure against the whole input. The user may supply two complete traces, one per tactic; replay, not a supplied outcome flag, determines the score. When no traces are supplied, PAIDEIA explicitly generates exact synthetic controls. The declared work units do not include construction of input indexes or independent certificate replay and are not seconds or tokens.

The fitted model combines small contextual value weights with nearby examples. Value rewards verified closure and penalizes charged work. Neighbor disagreement, separation from observed contexts, too few observations and a narrow score margin cause an abstention to an incidence-aware heuristic. These diagnostics are not statistically calibrated confidence intervals. The heuristic uses directly enabled goal rules, the two-level goal cone and live rule incidences, without solving the query. Adaptation updates a frozen clone from checked support examples only. This is support-conditioned transfer, not a new general meta-learning algorithm.

## Public commands

- `FRONTIER PAIDEIA36 TRACE`: `instance`, `method` (`agenda` or `cone`), `budget`.
- `FRONTIER PAIDEIA36 REPLAY`: `instance`, exact `trace`, original `budget`.
- `FRONTIER PAIDEIA36 TRAIN`: `records`, optional `budget` and `epochs`. Each record has `family`, `instance`, and optional explicit `traces` keyed by tactic.
- `FRONTIER PAIDEIA36 ADAPT`: same records, budget, an explicit `seed`, optional `guard`. With a guard, no verified case may regress relative to either the seed or heuristic, and the candidate must beat both on verified closures or same-closure work. Otherwise it returns the original seed; it never deploys anything.
- `FRONTIER PAIDEIA36 EVAL`: disjoint `base`, `support`, `holdout` and optionally independent `guard`, with an identical work grant. Anonymous graph-shape fingerprints and family tags screen dropped-in repeats; this is not automatic semantic decontamination.

## Fixed pilot

The nine base instances have unary implications (reachability); the six support instances use shared multi-premise guards. Nine query cases instead use alternative goal rules and branching conjunctions, so support and query generators do not share the same rule families. No external archive is included. Both tactics completed all 18 base traces. In support, six of 12 tactic traces completed and six exhausted the checked budget.

Each arm had a 48-unit grant per query. Exact held-out results:

| Arm | Verified | Charged work | Abstentions |
|---|---:|---:|---:|
| Incidence-aware heuristic | 9/9 | 183 | 0 |
| Unary-trained cold | 9/9 | 183 | 3 |
| Multi-premise support-adapted | 9/9 | 213 | 0 |
| Multi-premise adapted forced | 9/9 | 213 | 0 |

The adaptation regressed on work (+30, same closure count); abstention alone did not catch it. A separate later protection control uses three directly enabled triple-prerequisite cases. Seed, candidate and heuristic each verified all three with 15 units, so the gate rejected adoption on a tie and retained the old seed. The protected arm therefore also used 183 on the original nine. This last readout is post hoc, not a fresh confirmatory experiment. None of the controls show a predictive gain over the strong heuristic, and nothing here measures a hard open conjecture.

Reproduction:

```sh
python -B -m unittest tests.test_paideia36 -v
python -B - <<'PY'
from logos.paideia36 import evaluate
from tests.test_paideia36 import corpus, guard_fixtures
print(evaluate(*corpus())["summary"])
r=evaluate(*corpus(),guard=guard_fixtures())
print(r["adaptation_guard"]["summary"], r["adaptation_guard"]["status"])
PY
```

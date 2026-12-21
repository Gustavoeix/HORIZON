# Exact first-integral search: scoped cost and compatibility audit

**Problem.** The search for polynomial first integrals used rational objects even for
integer coefficients. Its monomial pullback, sparse elimination and independent
distributive replay performed many redundant denominator operations. This mattered in
nonlinear trajectories with integer maps; it is not a general explanation of solver cost.

**Change.** Parse integer coefficients as exact Python integers, including normalized
rational strings with denominator one. Keep integral pivots integral when possible;
explicitly switch to exact rational division whenever the quotient is not an integer.
Intermediate size bounds, fuel accounting, traversal order, independent expansion,
certificate encoding and the one-sided interpretation of separation did not change.
No floating-point coefficient enters the proof. The replay still distributes the terms
of each monomial directly; it does not consult search or cache the answer.

**Functional comparison.** The seeded control produced 100 small systems of rational
polynomial maps (33 witnesses, 67 open at full budget). Old and new outputs agreed
exactly on **400 searches and 132 independent replays**, including immediately below
and at the old work boundary. Separate regressions check big integer pivots, signed
rationals, denominator-one strings and tampered identities. Finite regression testing
is not a formal proof of equivalence for every input.

**Wall time.** Old/new median milliseconds on this machine, seven paired trials per
arm after one warm-up. Warm: local function, six calls per trial. Cold: new public CLI
interpreter plus a new isolated worker for every call; ordinary filesystem caches.
Execution order alternates, both arms have the same historical host and differ only
in the kernel. The benchmark records raw timings and scratch environments do not
share proof histories. Time is not deducted from, or confused with, logical work.

| Case | Work (kernel) | Warm old → new (ms) | Cold CLI old → new (ms) |
|---|---:|---:|---:|
| Cubic Vieta nonreachability | 544 | 1.121 → 0.572 | 122.90 → 128.36 |
| Dense quartic search, two mass-transfer maps | 13,173 | 23.374 → 9.284 | 148.98 → 136.10 |
| Cubic same-level query remains open | 350 | 0.790 → 0.352 | 120.66 → 134.79 |
| Dense search exhausted at 50 | 50 | 0.273 → 0.135 | 132.76 → 139.06 |
| Independent replay, true cubic | 194 | 0.321 → 0.292 | 112.50 → 114.85 |
| Changed coefficient correctly rejected | 54 | 0.182 → 0.162 | 105.20 → 106.57 |

The dense example fell by about 60% in the warm kernel and 9% in the cold command.
The small examples' kernel savings did **not** give lower median cold latency. No
claim is made about total runtime on unrelated problems, stochastic variation on
another host, model tokens, creativity or theorem-proving power.

**Reproduction.** Use the previous checkout at commit
`d00c5e8610598b28171e6ffac7e31ed25dfecbd1` as `BASE`. The timing script checks
the baseline kernel's SHA-256 and emits both hashes.

```sh
python -B benchmarks/inquiry54_invariant_cost.py --baseline "$BASE"
python -B benchmarks/inquiry54_invariant_parity.py --baseline "$BASE"
python -B -m unittest discover -s tests -p test_inquiry54_invariant_cost.py
```

# Constructive asymmetric local lemma

The method considers finitely many independent Boolean variables with
explicit dyadic biases. Each forbidden event is a conjunction of
indexed variable values. The goal is to construct an assignment where
none of the events occurs. This is an executable instance of the
[Moser–Tardos variable local lemma, Theorem 1.2](https://arxiv.org/pdf/0903.0544),
not a general SAT solver.

```python
from logos.library36 import solve, verify

spec = {
    "biases": [[1, 2]] * 24,
    "forbidden": [[[i, 1] for i in range(12)]]
                 + [[[i, 1], [12+i, 1]] for i in range(12)],
}
result = solve(spec)
assert result["status"] == "proved"
assert verify(spec, result["certificate"]) == "proved"
```

## A genuinely asymmetric example

The central event fixes all twelve center bits, and a leaf fixes one
of those bits together with its own private bit. Thus each leaf is
adjacent only to the center in the event-overlap graph, of degree 12 at
the center. Every leaf has probability `1/4`; the center has probability
`2^-12`. A common weight would require `1/4 ≤ x(1-x)`, forcing
`x=1/2`; that value fails the center inequality, whose right side would
be `2^-13`. The solver finds exact weights `33/4096` at the center
and `1033/4096` at each leaf. The reproducible run reaches a verified
assignment after two resamples.

## What is checked

- The input supplies the product distribution. The solver builds an
  incidence graph and searches for proper rational trial weights on
  a finite grid with monotone rounded updates. This is a heuristic
  for finding weights, not a completeness or infeasibility proof.
- Replay independently compares every pair of event scopes and
  cross-multiplies exact integers to check
  `p_i ≤ x_i · ∏(1-x_j)` over neighbors of event `i`.
- The construction resamples every variable in a violated event and
  then rechecks just the affected events. A fixed seed makes the
  execution reproducible. Replay directly checks all patterns on the
  returned assignment; it does not trust the seed, event-selection
  history, or violated-event cache.
- The certificate separately records the exact bound
  `∑ x_i/(1-x_i)` from the ideal independent-resampling
  theorem. This is not a runtime guarantee for a seeded pseudo-random
  run or a claim of derandomization. No bound on failure probability of
  the particular implementation is inferred from it.

The implementation restricts scope to 96 variables, 128 events, 16
literals per event, and dyadic denominators at most 4096. The inference
grid, iteration count, resampling count, and combined discovery/replay
work are bounded. A failed weight hypothesis or truncated construction
returns open, not unsatisfiable. The operation does not claim a general
new theorem or a solved Erdős problem.

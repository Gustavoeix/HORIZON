# APEX · Polynomial path sums

Given polynomial transitions $T_i$ with costs $g_i$ evaluated before the step, find a single rational polynomial $P$ of total degree at most $d$ satisfying

$$P(T_i(x))-P(x)=g_i(x)$$

for every branch and all rational states. Summing gives an endpoint formula for every finite path. This can compress a sum when endpoints are known. Computing the endpoints can still require simulation.

## Input and replay

[The example](../examples/prism-path.json) supplies simultaneous updates in coordinate order. Each polynomial is a list of integer rows `[coefficient, exponent_0, ...]`. Terms add, the empty list means zero, and exponents are nonnegative. There are 1–3 variables, 1–4 branches, degree bound 1–5 and at most 16 terms per input polynomial. Updates have degree at most 2 and absolute coefficients up to 10,000. Costs have degree at most 10 and absolute coefficients up to 2³¹−1.

```python
import json
from pathlib import Path
from horizon.prism import apex, verify

problem = json.loads(Path("examples/prism-path.json").read_text())["prism"]
result = apex(problem)
assert result["status"] == "verified"
assert verify(problem, result["certificate"])["accepted"]
print(result["insight"]["potential"])  # [[1, 1, 1, 1]] means 1/1 times xy
```

## Why the search works

For each nonconstant monomial $m$ in increasing total degree, form a column containing every coefficient of every $m(T_i)-m$. Constants cancel. Sparse rational elimination tracks the original monomial combination for each pivot. As soon as the stacked costs are in the span, that combination yields a potential. Its rows are `[numerator, denominator, exponents...]`. The search stops at the first sufficient degree. Independent SymPy substitution checks the claimed identities directly.

If a residual survives the entire basis, choose a nonzero coordinate and apply the transposes of the elimination projections in reverse order. The resulting linear functional annihilates every column but gives a nonzero value on the cost vector. AXIOM checks these conditions directly using weights `[branch_index, numerator, denominator, exponents...]` with zero-based indices. A refutation excludes only common polynomial potentials within the declared degree. A higher degree or a different representation may work.

One work unit constructs one monomial for one branch. That counter excludes symbolic replay and coefficient arithmetic costs. A budget cutoff returns open. The worker has a separate time limit. The checker bounds certificate integers to 4096 bits.

[Implementation](../frontier/forge/potential.py) · [Tests](../tests/test_horizon.py) · [Comparison](../BENCHMARKS.md)

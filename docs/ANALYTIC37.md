# Exact real-series enclosures

`FRONTIER ANALYTIC SERIES` (alias `FRONTIER ANALYTIC ENCLOSURE`)
uses the `analytic37_spec` field. It produces a canonical exact-rational
enclosure, not a claim that the sum is rational or that its exact value
was symbolically identified. `FRONTIER VERIFY` with the same field and the
result's `certificate` replays its arithmetic and input binding.

```json
{"analytic37_spec":{"kind":"real_zeta","exponent":2,"cutoff":32}}
```

```json
{"analytic37_spec":{"kind":"periodic_zero_mean","exponent":1,"cutoff":32,"coefficients":[1,-1]}}
```

Scope is strictly a real series at an integer exponent (zeta 2–10;
periodic 1–10), with 1–512 prefix terms. The periodic series is
\(\sum_{k\ge1}a_{(k-1)\bmod p}/k^s\), with explicitly supplied, zero-sum
integer coefficients (length 1–32, magnitude at most 10,000). Interval
and tail endpoints are reduced integer numerator/positive-denominator
pairs. No complex-argument continuation, symbolic character analysis,
prime search or L-function-zero calculation is implemented. The model
and external numerical libraries are not used.

## Rules and replay

Write \(f(x)=x^{-s}\). For zeta, convexity gives
\[
 \int_{N+1}^\infty f(x)\,dx+\frac{f(N+1)}2
 \;\le\; \sum_{k>N}f(k)
 \;\le\; \int_{N+1/2}^\infty f(x)\,dx .
\]
The lower bound sums trapezoid inequalities starting at \(N+1\). The
upper bound sums the inequalities comparing each midpoint value to the
mean on its centered unit interval. For example, at \(s=2,N=32\) the
exact tail is between \(67/2178\) and \(2/65\), with interval width around
\(7.064\times10^{-6}\).

For a zero-mean period, rotate the coefficients to start at index
\(N+1\), and let \(A_j\) be their partial sums, including the full-period
zero. This gives a bounded periodic sequence. Write
\(w_j=(N+j)^{-s}\). Abel summation gives
\[
 T=\sum_{j\ge1}A_j(w_j-w_{j+1}).
\]
The weights are nonnegative with total \(w_1\), yielding a first interval
from the minimum and maximum of \(A_j\). Center \(A_j\) at its period
average \(\bar A\) and let \(C_j\) be the bounded periodic partial sums
of that centered sequence. A second Abel summation gives
\[
 T-\bar A w_1=\sum_{j\ge1}C_j(w_j-2w_{j+1}+w_{j+2}).
\]
These weights are nonnegative by convexity and sum to \(w_1-w_2\),
so extrema of \(C_j\) give a second rigorous interval; the result
intersects both. Boundedness and decay justify the vanishing endpoint
terms, including at \(s=1\).

The producer accumulates fractional terms and running primitives. Replay
reconstructs the prefix via a common integer denominator and checks the
tail using a direct triangular-sum expression for the second primitive.
The numerical certificate is exact under the documented calculus rules;
this is not a Lean formalization of those rules. The budget is a nominal
bounded-work preflight including prefix and period arithmetic, not a
CPU-time or model-token metric. Insufficient budget yields `open`.

## Independent controls

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_analytic37.py`

Alternate identities and elementary bounds independently enclose the true
values: 16 zeta cutoff/exponent pairs via the odd/even alternating series,
21 periodic cutoffs via exact log(2), −log(2) or log(3) enclosures, and
three additional nonalternating periodic controls using a block
mean-value bound. Boundary sizes, scope changes, malformed data, changed
intervals, insufficient budgets and both public routes are also checked.

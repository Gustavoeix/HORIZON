# Exact rational action kernel: measured computational change

**Scope:** finite, dimension-bounded rational linear actions already supported by FORGE. The algorithm still synthesizes and independently replays the same recurrence or minimal observable machine. No new solution class, rating, or host-level capability is claimed here.

Previously every coordinate pair in a dot product produced a rational multiplication and addition, including zeros. The new kernel skips zeros, accumulates integral products in arbitrary-precision integers and combines the remaining fractions exactly. The bit cap on **each reduced product** and on the **final sum** is unchanged. Intermediate partial sums are not bounded differently from the previous implementation. The independent replay now reuses prefix states only inside one certificate check for one matrix family and one seed. It recomputes them from the original inputs; it never trusts states supplied by a certificate. Actual logical charges still apply to cache hits, so increased speed does not buy a looser mathematical search budget.

## Paired measurement

Nine alternating-order repetitions per case after one warm-up per implementation. Same process, same Python, same callable, same inputs, same declared work cap and identical returned objects. The baseline and candidate file digests, absolute timings for every call and ordering protocol are in [the receipt](../benchmarks/exact_kernel_efficiency_observed.json).

| Case | Old median (ms) | New median (ms) | Ratio old/new | Output |
| --- | ---: | ---: | ---: | --- |
| Sparse integral matrix, all seeds | 29.192 | 9.644 | 3.03 | Verified |
| Dense rational matrix, all seeds | 1.321 | 1.196 | 1.10 | Verified |
| Two named actions, synthesis + replay | 39.484 | 8.112 | 4.87 | Verified |
| Replay a valid minimality certificate | 31.284 | 3.383 | 9.25 | Accepted |
| Replay a singular minimality witness | 29.490 | 3.177 | 9.28 | Rejected |
| Exhausted synthesis budget | 0.520 | 0.228 | 2.28 | Open |

The direct kernel interface excludes CLI startup and host deliberation; these milliseconds are not token counts, general proof-search speedups, or deployment guarantees. The examples were specified to exercise computational paths, not sampled from a representative workload. The dense case shows only a small difference and is more sensitive to timing variation. The prefix table trades temporary memory for time and is discarded after each replay; there is no cross-goal cache.

## Reproduce

Export the old `frontier/forge/invent52.py` to `/tmp/baseline-invent52.py` (its SHA-256 is `084b9aaaddc3f12131d97b8e4bc22a77a13a0200f60d8f0ee17b1dbfacc85a00`), then run:

```sh
python -B benchmarks/exact_kernel_efficiency.py --baseline /tmp/baseline-invent52.py
python -B -m unittest discover -s tests -p test_exact_kernel_efficiency.py
```

Regression tests compare with direct Fraction arithmetic, including width-limit cancellation, zero seeds, signs, and source-isolated cache accounting. Older operator-invention tests continue to check the actual algebraic conditions, arbitrary-word guarantees and rejection of altered hypotheses/certificates.

## Public-command ablation (including worker startup)

A separate [benchmark](../benchmarks/exact_kernel_public_ablation.py) runs the real public `FRONTIER RESEARCH` and `FRONTIER VERIFY` commands. Both run identical package copies except for `invent52.py`. Each command starts its normal isolated worker, using the selected copy as the worker root. This matters: just exchanging modules in the parent interpreter would benchmark the same worker implementation twice.

On the same ten-dimensional two-action packet, nine alternating-order repetitions gave:

| Whole public operation | Baseline median (ms) | Candidate median (ms) | Old/new ratio |
| --- | ---: | ---: | ---: |
| Synthesize and replay | 127.520 | 65.843 | 1.94 |
| Replay valid witness | 109.214 | 67.312 | 1.62 |
| Reject false witness | 82.166 | 54.432 | 1.51 |
| Stop at exhausted budget | 50.161 | 52.012 | 0.96 |

The exhausted public command was slightly slower in this run; no win is claimed there. Stable response fields, including certificates, decisions and logical budgets, matched. The benchmark omits only the command's internal elapsed-time field from equality. It records wall time for the public call and includes worker creation; it does not measure an LLM or tokens. See [raw public timings](../benchmarks/exact_kernel_public_ablation_observed.json). Run with the same `--baseline` argument used above.

# Independent MRA audit: scoped mathematical claims and host boundary

Five fixtures and outcomes were frozen in `benchmarks/mra55_independent_lock.json` (SHA-256 `e0165a4612f1aaac2f222ca653d56badafdf159946eef135be1792bca037e068`) before viewing candidate outputs. The harness uses the public operations RESEARCH, VERIFY, FORGE ACCELERATE and FORGE ACCELERATE REPLAY, not a simulated response. Oracles do not import discovery or replay implementations.

| Case | Independent mathematical answer | Public result |
|---|---|---|
| Distinct characteristic roots | Target equals the recurrence sequence for all n | Verified |
| Repeated root, nonconstant coefficient polynomial | Target equals the recurrence sequence for all n | Verified |
| False linear extrapolation after two matching seeds | First disagreement at index 2: actual 7, claimed 5 | Refuted |
| Weighted Horn proof sharing a common prerequisite | Unique cheapest subset costs 8; direct rule costs 9 | Minimum 8 verified |
| Unfounded cycle of zero-cost rules | No derivable target | Refuted relative to the supplied rules |

At budget 1 all five searches returned OPEN. Empty evidence, an unsupplied new axiom, an asserted cheaper proof, altered hypotheses, an invalid separating model and crossed goals do not yield a proof. For the positive cases, substituting new problem fingerprints both outside and inside the receipt still fails on the altered mathematics. The compact output has no standalone proof authority: its receipt resolves to a native certificate; the verifier checks that certificate, reconstructs its mathematical guidance, and detects an altered displayed insight or a crossed problem identifier.

The independent recurrence oracle uses the annihilation dimension bound for the difference of two sequences, not an arbitrary finite check. The Horn oracle saturates primitive facts for **every subset** of the rule set (128 and 16 subsets in the frozen cases). A second exploratory test checks 24 deterministic eight-rule systems (14 derivable, 10 not derivable; no open at 10,000 units) against 6,144 subset saturations. These are small, scoped mathematical controls, not community benchmarks or blinded research-level problems.

The unrelated pre-existing nonlinear observation problem was run in an A/B/B/A order against the supplied baseline and candidate, each in a fresh Python process with a 1,000-unit allowance, no inference and no learning. Both verified it in **290 logical work units** on both runs. Wall-clock observations are retained for reproducibility, not presented as a statistically supported runtime advantage. No comparison with a host model reasoning without the tool was performed. Smaller certificate displays in bytes do not imply lower billed tokens, and edge weights represent a declared cost model, not the number of thoughts a human or model needed.

The legacy FORGE proof module, FORGE core engine, and LOGOS Apodeixis verifier were unchanged byte for byte from the supplied baseline. The new route-specific certificate checkers extend the trusted implementation and require their own review; byte identity of old kernels is not a universal soundness theorem. Horn rules are explicitly assumed for the local contract and are never promoted to mathematical axioms.

Run from the repository root:

```sh
python benchmarks/mra55_independent.py --baseline /path/to/baseline --output /tmp/mra-audit.json
python -m unittest discover -s tests -p test_mra55_independent.py
```

Omit `--baseline` to reproduce all mathematical and public-boundary checks without the earlier checkout. Machine-readable outcomes: `benchmarks/mra55_independent_results.json`.

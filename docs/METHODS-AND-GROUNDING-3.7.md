# FRONTIER 3.7 RC1 / LOGOS 1.8: exact methods and semantic grounding

The scientific unit is a typed statement, its explicit hypotheses and an
independent replayable witness. The new entry points do not imply general
solvers for the mathematical areas that motivated them.

| Route | Scope | Boundary |
|---|---|---|
| `ADDITIVE ENERGY` (`additive37_spec`) | Finite explicit integer sumsets, exact multiplicity and energy identities, and scoped progression structure | No general inverse theorem or new asymptotic bound |
| `ANALYTIC SERIES` (`analytic37_spec`) | Exact rational enclosures for positive real zeta sums and specified periodic zero-mean series, with an explicit truncation error | Real-series fragment, not complex analytic continuation, distribution of primes, or automating analytic number theory |
| `FOURIER HEAT` (`fourier37_spec`) | Radial lazy diffusion on a finite hypercube; exact basis relations, Parseval and mode decay, checked in physical space | Not arbitrary harmonic analysis or arbitrary input signals |
| `GRAPH STABILITY` (`stability37_spec`) | Finite triangle-free Mantel stability with explicit edge edits; triangle-removal witness and packing lower bound | Not the asymptotic triangle removal lemma; nonmatching bounds do not prove optimality |
| `SEMIDEFINITE` (`sdp37_spec`) | Exact rational positive semidefinite and primal-dual certificate checking for equality-constrained programmes, plus constructive MaxCut SDP controls | No arbitrary SDP discovery or assertion that SDP optimum equals the combinatorial optimum |
| `GROUNDING` commands | Distinguish historical rows, source citations, checked operator hypotheses and admitted mathematical evidence | No claimed model-weight training or assimilation of the complete archive |

All five mathematical contracts can be submitted to `VERIFY` with a
certificate. A returned proof status means the explicitly scoped result,
which can be a bound, not necessarily an optimality or existence theorem.
An exhausted search is not a proof of nonexistence. The same contracts can
be placed into a persistent research mission using kind `additive37`,
`analytic37`, `fourier37`, `stability37`, or `sdp37`. This operational
integration does not certify a global open conjecture.

## What the historical archive contains

The [checkpoint audit](RESEARCH-CORPUS-ERDOS64.md) pins the recovered data and
counts **24,749 structural rows**, with TeX/Lean modalities, manuscript IDs,
block digests and action labels. The count 24,759 is not supported by the
pinned receipts. A structural action sequence is not a theorem statement and
does not show that a proof step was valid for the original hypotheses.
Manuscript-level annotation also cannot authenticate an individual legacy
row. Missing texts, exact span joins, hypotheses, or independent replay stay
explicit blockers rather than being guessed.

For a source-derived trajectory, distinguish all of the following:

1. A source identifier and immutable revision, exact position and approved
   provenance.
2. A statement and hypotheses with explicit domains and typed dependencies.
3. A scoped mathematical claim, rechecked by a corresponding verifier.
4. An authorized training admission, bound to the evidence, separate from the
   inventory and from any held-out evaluation.

Only separately reviewed safe examples may take that path. No bulk
installation, training ingestion, modification, or redistribution of the raw
historical corpus is part of this candidate. No claim of the complete corpus
being semantically grounded or learned is made. The evidence document and
admission commands expose any numbers supported by the actual run.

## Reproduction

```sh
python -m frontier.harness CHECK
python -m unittest discover -s tests -v
```

The software suite covers compatibility and failure cases. It does not
establish greater mathematical intelligence or an advantage over the
host on open problems.

Implementation proofs and controls: [additive](ADDITIVE37.md),
[analytic](ANALYTIC37.md), [Fourier](FOURIER37.md),
[stability and removal](STABILITY37.md), [SDP](SDP37.md), and
[grounding](GROUNDING37.md). A source-supervised fit on two rechecked finite
examples reproduces the prior two-source policy; it is not a gain in
mathematical reasoning and admits zero historical rows.

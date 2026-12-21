# Polynomial certificates for restricted integer images

This local WORKBENCH specialization answers one explicit question. Given
finite nonempty integer sets (A_i), integer coefficients (w_i), and
integer affine forms (L_j), how many distinct values are taken by
(W(x)=\sum_i w_i x_i) on the tuples in the grid for which **every**
(L_j(x)\ne0)? A result is an integer interval for the cardinality.
Only coincident endpoints give an exact answer. This counts values, not tuples.
All-different sums and proper list-coloring weight sums are special cases
of the *same* contract. There is no unrestricted extremal theorem prover here.

## How the lower certificate works

After substituting singleton domains in the avoidance forms, normalize
proportional forms, drop nonzero constants, and detect an identically zero
constraint. Let (v_j(x)) be the homogeneous linear part of each surviving
form, and let (s) be their number. Search for an integer (k\ge0)
and a multi-index (a) with (a_i<|A_i|), (|a|=s+k), and a nonzero
coefficient of (x^a) in (W^k\prod_j v_j).

If there were at most (k) outputs, choose (k) integers covering them
(repetitions/padding allowed). The polynomial
(\prod_j L_j(x)\prod_{h=1}^k(W(x)-y_h)) would vanish everywhere on the
grid. Its degree-(s+k) coefficient at (x^a) is precisely the nonzero
coefficient above. To see the contradiction directly, in each coordinate
retain any (a_i+1) distinct domain points. The weighted evaluation
functional from univariate Lagrange interpolation annihilates powers of
degree below (a_i) and takes value one at (x_i^{a_i}). Tensoring these
functionals extracts the indicated coefficient on total degree at most
(|a|). It cannot be nonzero for a polynomial vanishing at every point.
This is a use of [Alon's Combinatorial Nullstellensatz](https://doi.org/10.1017/S0963548398003411),
not a new theorem. The witness thus proves a lower bound of (k+1).

The producer multiplies homogeneous polynomials incrementally and discards
exponents beyond the coordinate caps. The checker does *not* regenerate the
polynomial, choose (a), or enumerate the original grid. At the auxiliary
grid (0\le b_i\le a_i), a mixed finite difference of order (a)
must equal the claimed coefficient times (\prod a_i!); integer arithmetic
and an independent formula suffice. A verified coefficient is bound to
the original mathematical input. Offsets affect the argument only in lower
degree, but are still bound and checked. There is no extrapolation from samples.

## Upper certificates and composition

The engine greedily partitions variables into cliques with a common domain
and explicit pairwise inequality constraints. Every variable in a block must
take a distinct label. Pad the block's weights with zeros for unused labels.
Pairing sorted labels with these weights in the same and reverse orders gives
upper and lower extrema for the block. The checker independently bounds each
block by decomposing sorted labels into threshold indicators and bounding the
sum of weights above each threshold. It checks every claimed edge against the
actual predicates; the partition need not be maximum. Too many variables for a
block's domain proves emptiness. Otherwise combine block ranges and the gcd of
the within-domain weighted differences to upper-bound the number of possible
outputs. An interval upper bound is not a guarantee that its slots are attained.

If the constraint incidence graph separates, the output is a Minkowski sum
of the local images. For nonempty finite integer sets (U,V),
(|U+V|\ge|U|+|V|-1): take in increasing order
(u_1+v_1,\ldots,u_m+v_1,u_m+v_2,\ldots,u_m+v_l).
This lower bound and the product upper bound compose local certificates;
the verifier checks that every input variable belongs to one block and no
avoidance predicate crosses blocks. A missing certificate of nonemptiness
is not evidence of emptiness. The direct search is retained as an ablation.

## Scope and evidence

Eight coordinates maximum, 1–64 distinct entries per domain, 40 affine
predicates, exponent search through (k=96), at most 40,000 terms per
polynomial state and 32,768 auxiliary grid points per coefficient replay.
Search uses a deterministic budget in candidate transitions, inspected terms
and replay grid nodes; input validation, normalization, integer bit costs,
sorting and process initialization are **not** measured by that counter.
Generation and replay work are separately reported; the partitioned route
charges both local and final independent replays. An exhausted search can
leave the interval loose. The route requires neither network nor model calls.

With four independent edges, 16 integer colors, and unit weights, there are
(16^8) input tuples; the checked image has 113 distinct values. At the same
100,000-unit budget, the connected-only coefficient strategy returned [7, 113]
(95,134 units) and block composition returned [113, 113] (4,792 units).
This illustrates the value of a *specific* algebraic decomposition; it is
not a comparison with Astra, evidence of a new open-problem solution, or
evidence that a trained policy discovered the decomposition. The specialized
direct baseline (local image enumeration and dynamic set addition) also
obtains 113 and is simpler for this input.

Reproduce this control from the repository root with
`python -m unittest discover -s tests -p test_forge_specialization.py -v`.
The suite includes seeded random finite checks against full enumeration,
certificates with altered hypotheses, nonmatching bounds, signed coefficients,
singleton domains, and impossible sets of constraints. No Lean formalization
of this combined operator is claimed. Existing 4.0 exact routes for SDP, LP,
finite Fourier, stability, analytic series and sumset multiplicities remain
available under their historical contracts; no new general coverage of those
subjects is inferred from this result.

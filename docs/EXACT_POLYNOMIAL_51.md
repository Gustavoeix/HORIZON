# Rational polynomial operators (FORGE 1.1)

These are two operators within FORGE, not another subsystem or a learned policy. Their input is a typed object, its defining relation, and the requested conclusion. An identifier or a keyword in prose is not an applicability test.

## Bounds valid at every point in a box

A polynomial object supplies variable names and sparse terms (powers, rational coefficients); a rational-box relation supplies the closed domain; a lower-bound target supplies the threshold. Duplicate monomials are added before measuring degree. Variables range over **real** points in the box, not just the grid used by an experiment.

1. Express the input in its tensor-product Bernstein basis on the original box. Every basis element is nonnegative, and the sum is one; the least coefficient is therefore a rigorous lower bound.
2. If this is inconclusive and the input is quadratic, attempt exact square completion. A positive semidefinite quadratic form is decomposed into positive rational multiples of squared linear forms. Solve for a stationary point on admissible box faces. The expansion at the witness gives the value there, a linear term nonnegative for every feasible displacement (the signed boundary-gradient test), and a sum of nonnegative squares. This proves global minimality on the stated box. A returned rational point below threshold instead disproves the proposed inequality.
3. Otherwise split a varying axis at its rational midpoint. De Casteljau subdivision propagates the control net instead of repeatedly expanding the polynomial. Search visits the resulting cells under a hard work and depth cap; both children must certify the requested threshold. A failed bound, missing child or depth cutoff never refutes a statement. Exact rational test points may refute one.

For a Bernstein certificate, replay reconstructs each individual cell from the midpoint decisions. It computes its coefficients by affine monomial expansion and power-to-Bernstein conversion, **not** the blossom/de Casteljau search algorithm, then checks each claimed minimum. The optional independent audit goes through rational collocation and inversion. For a quadratic certificate, replay recomputes the gradient and expands the square certificate, instead of rerunning active-face search or accepting a PSD solver's status.

**Scope:** 1–4 variables, degree at most 8 per variable and 12 per monomial; at most 64 input terms, 384 tensor coefficients, 255 bounded search units, depth 12. Input rationals have at most 64 numerator/denominator bits. Exact verifier serialization and the independent audit also have resource bounds; a bounded audit can abstain. Higher-degree squares touching zero may stay open, e.g. `(x−1/3)^4 ≥ 0` under bounded dyadic subdivision. No claim of a general nonnegativity decision procedure.

## Circuit synthesis with an independently checked cost bound

A rational-ring relation on a polynomial-expression object permits addition, subtraction and multiplication with rational constants. The target asks for an equivalent arithmetic expression with at most **k tree operations**. Inputs forbid variable division and analytic operations; the rules therefore require no hidden nonzero or sign hypothesis.

The first search interns enodes, merges justified equalities, closes congruence, folds bounded constants, factors common terms and extracts a minimum-cost tree *from the constructed e-class*. E-class members may be shared; cost in the returned expression counts repeated tree occurrences separately. Search uses at most 256 enodes, five rounds and bounded child matches, not complete ring saturation. Congruence enables rewrites inside larger expressions; for example `(x+0)y−yx` can be compressed to zero.

When this fails the bounded CEGIS search proposes finite grammar programs in nondecreasing size. Candidate samples initially include zero and one. A symbolic coefficient oracle finds a distinguishing integer argument for every spurious sample fit: one coordinate at a time, select a value among 0 through its degree that preserves a nonzero residual polynomial. Add this point to the samples and continue. The maximum candidate grammar cost is five; search is limited to 4,096 units and input constants plus 0 and 1. This is not just random testing. The cheapest program outside the explored grammar or budget may still be unknown. Neither route claims a global optimum or proves an impossible budget from exhaustion.

The independent proof check does not trust polynomial expansion in the search. For each variable it bounds the two expressions' degrees; agreement on a tensor product of degree-plus-one distinct rational points per coordinate implies exact equality on all rational inputs by iterative univariate interpolation. Replay also counts the output's tree operations itself. Inputs/candidates are limited to three variables, bounded degrees and grid size, 127 AST nodes, depth 22.

## Reproduction

Run `PYTHONPATH=. python -B examples/exact_polynomial_51.py` at the checkout root. The script calls the **public FRONTIER RESEARCH and VERIFY commands**, then the audit oracle. The frozen receipt is `benchmarks/polynomial_operators_51.json`. It includes measured end-to-end local research, verification and audit durations. Timings from one machine and run do not demonstrate a speedup.

Seven development controls: a concavity bound, a quartic requiring subdivision, a coupled non-diagonal quadratic with non-dyadic optimizer, a false inequality with explicit witness, a factored circuit, a circuit with nonlocal cancellation, and an insufficient-cost circuit that agrees with a wrong constant at its initial samples. Five certificates of the target and one genuine counterexample were replayed by both checkers; the last control stayed open. These control problems are **not held-out research families**, an original theorem, an Astra comparison, or evidence of general mathematical intelligence. Independent benchmarks and other operators have their own scopes.

With 16 logical units per circuit, the native paired ablation verified both the factor and the nonlocal constant in full mode. Equality saturation alone verified only the factor; CEGIS alone verified only the constant; neither enabled verified neither. See the eight rows in the receipt for status, cost, inclusive worker wall time and independent replay. This is targeted evidence of complementary operations at a fixed cap, not a host or machine-learning comparison.

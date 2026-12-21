# Nonlinear observable models

**Question.** Given total polynomial actions on rational states and observables to
preserve, can one represent all future observations as a closed dynamical
system? The input gives no candidate state updates or additional coordinates.

`frontier.forge.semiconjugacy53.discover` searches for a feature vector
`P=(h₁,…,hᵣ,pᵣ₊₁,…,pₖ)`. It synthesizes a polynomial update vector for every
action. The initial features are precisely the requested observables. When a
pullback cannot be written as a polynomial of degree at most the contract
limit in the available features, its original-coordinate polynomial is added
as a new feature (if the feature cap allows). It has an explicit origin, not
merely an embedding. To express a pullback, the engine constructs the
evaluated monomial dictionary in the current features and solves for a linear
combination of its coefficient vectors by exact rational elimination.

**Replay and theorem.** The verifier neither refits a formula nor reruns search.
It recomputes each appended feature from its earlier feature and source action.
For every action `a`, it checks the coefficient identity
`P(F_a(X)) = G_a(P(X))` by literal symbolic substitution. The empty action word
has identical projected and reduced initial states by construction. If the
equality holds for a word, applying the next single-action identity gives the
equality for the extended word. Induction proves it for all finite words and
all rational source states. The result is a semiconjugacy: it does not assert
injectivity, a unique/minimal representation, or surjectivity onto all
rational feature vectors.

**Example.** In `examples/nonlinear-observation-model.json`, the measured
quantity is `s=x+y`. On the action `advance`, `s'=(x+y)²+z` and `z'=z+1`;
on `reflect`, `s'=-s` and `z'=z`. An update for `s` alone cannot work: states
`(0,0,0)` and `(0,0,1)` have different next sums. The engine adds the new
feature `q=(x+y)²+z` and derives

    advance: (s,q) ↦ (q, q² + q − s² + 1)
    reflect: (s,q) ↦ (−s,q).

All words preserve the observed evolution. For instance, the same program also
runs any signed-state realization with these two closure identities once its
own source projection has been separately verified. A match of names, numerical
data or coefficients on finitely many trajectories is not enough.

**Wire and limits.** Named actions each give a complete vector of original-state
coordinate polynomials. Each polynomial is a list of distinct, nonzero terms
`[exact_coefficient, exponent_vector]`; `[]` is zero. The contract accepts
1–6 variables, up to 8 actions, 1–6 features and total update degree 1–4.
Individual original coordinates/observables have degree at most six and at
most 100 terms. Search and replay cap intermediate total degree at 24, sparse
support at 400 and coefficient width at 512 bits. Budgeted work units count
sparse coefficient updates, products and generated monomials, not host tokens
or wall time. Exhaustion returns `open`: alternatives outside this generator
schedule, degree, work or arithmetic limits are not excluded. No general
utility or unknown-theorem discovery is inferred from the example.

Run: `python -B -m unittest discover -s tests -p test_semiconjugacy53.py`.

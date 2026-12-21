# LOGOS — Exact symbolic deduction (4.7)

This is the first executable mathematical reasoning kernel that searches for algebraic certificates and witnesses rather than merely ranking host-authored mathematical proposals. It is not a new trained model, a proof assistant for all mathematics, or an independent research agent. No promise of a Millennium Prize solution is implied.

## When to use

During active work and after checking AION/OIKONOMIA, identify a concrete live lemma. If its mathematical content is representable by one of the exact types below, use LOGOS before relying on an intuition, a numerical sample, an external CAS verdict, or another prompt tournament. For a hard obstruction, try a **sufficient** reduction to these types, not an arbitrary relaxation or only another necessary filter. Record an explicit translation and the direction of the lift, including quantifiers, domains, signs, exceptional denominators, and information loss. A finite residue obstruction can refute an integer existence claim only when every valid integer witness would yield a modular solution. Treat an `unknown` result as an open sublemma, not a failure of the mathematical statement.

Use `python scripts/logos.py search INPUT.json` with `{"task": {...}, "work": 180000}` or `python scripts/discovery4.py pilot INPUT.json` with `{"kind":"logos","task":{...},"work":180000}`. The latter invokes an isolated subprocess with the existing pilot timeout. `work` counts bounded exact operations (not model tokens or checkpoints). Search has limits on variables, degrees, basis size, coefficient length and rows, and never silently escalates them. `python scripts/logos.py verify INPUT.json` accepts `{"task": {...}, "certificate": {...}}`. A failed replay does not mean the encoded theorem is false. No external dependency or code execution from input.

## Task types and mathematics

### Algebra

`{"kind":"algebra","variables":["x","y"],"domain":"Q","equalities":[[[1,[1,1]],[-1,[0,0]]]],"nonzero":[],"goal":{"relation":"neq","poly":[[1,[1,0]]]}}`

Sparse polynomial terms are pairs `[coefficient, [exponents...]]`; coefficients are integers or exact rational strings. The empty term list denotes zero. Each equality polynomial is set equal to zero. Every `nonzero` polynomial is required to be nonzero. Domain is Q, R, Z or C. Goals are `eq` (polynomial equals zero), `neq` (polynomial not zero), or `inconsistent` (no point meets the hypotheses, omit `poly`).

- Exact sparse polynomial arithmetic over Q and graded-lex monomial order.
- Buchberger search, priority queue of S-pairs by degree, product criterion, exact normal forms. Each intermediate basis polynomial carries its representation in the **original** generators. The proof certificate is an explicitly replayable polynomial identity, not a Gröbner basis status.
- Nonzero assumptions are translated to `1-t*h=0` with a new auxiliary variable. For an equality goal, search direct ideal membership first, then radical membership via contradiction with the goal nonzero. For nonzero goals, assume the goal vanishes and search for a unit ideal. These are field extensions for the logical implication; integer points may be lifted to rational auxiliary coordinates. Do not interpret an algebraic non-certificate as absence of integer or real solutions.
- For integer tasks, try exact modular contradictions after clearing denominators. Nonzero integer assumptions are not imposed modulo a modulus. A finite modular obstruction is valid only if all residue vectors are checked and none meet the necessary equalities. The verifier re-enumerates the space. A found residue solution is NOT an integer witness. For other domains do not use modular exclusion.
- Bounded exact rational witness search may refute a claim; no witness in a grid implies nothing universal. Complex or irrational witnesses are not searched by this version.

### Affine linear implication

`{"kind":"linear","variables":["x","y"],"constraints":[{"relation":"ge","coefficients":[1,0,0]},{"relation":"gt","coefficients":[0,1,0]}],"goal":{"relation":"gt","coefficients":[1,1,0]}}`

Vectors mean `a1*x1 + ... + an*xn + constant`. Relations: `ge`, `gt`, `eq`; the goal may also be `inconsistent` with no vector. Exact Fourier–Motzkin elimination over the rationals/reals, choosing a variable order that minimizes pair growth, retaining nonnegative multipliers of original constraints, keeping strict inequalities strict. A proof requires a contradiction in EVERY branch of the negated goal (two for equality). In a feasible branch the search reconstructs an exact rational counterexample by reverse substitution, not merely by bounded grid sampling. This is not integer linear programming; a rational witness does not refute a statement restricted to integer variables unless the host separately establishes integrality.

### Quadratic positivity

`{"kind":"quadratic","variables":["x","y"],"poly":[[1,[2,0]],[2,[1,1]],[1,[0,2]]]}`

The goal is global nonnegativity for all real inputs, with no additional hypotheses. Exact rational symmetric elimination of the augmented Gram matrix gives a nonnegative sum of squares of affine forms or a rational point of negativity, including singular forms, off-diagonal indefiniteness and negative directions at infinity. The verifier recomputes the Gram identity or directly evaluates the witness; no floating-point eigenvalue decisions. No claim of completeness beyond the encoded unrestricted quadratic problem within bounds.

## Binding to the active proof route

After a search returns `proved` or `refuted` and `verification.valid:true`, inspect the certificate and the exact translation. Attach up to three actual certificates to `request.logos_evidence` in the ordinary `discovery4 plan` / `commit` workflow. Each record has `parent` (current HERMES packet SHA), `proposal_id`, `task`, `certificate`, `translation`, and `lift`. The plan replays every certificate against its exact task, rejects stale or mismatched proposals, and includes a checked summary under `logos`; MAIEUTICA binds the selected proposal's exact sublemma summaries into its prompt receipt. Retrieve the full certificate from the request when needed. Commit replays the same packet and rejects stale receipts. Do not mutate the case between plan and commit. The engine does **not** set a HERMES obligation as proved, auto-label an evidence class, or charge an AION checkpoint. The original host review and AION/HERMES event gates are unchanged. The original statement and all sufficient lifts require adversarial mathematical review, not just arithmetic replay.

For a new sublemma, use the exact search result to derive the host's next real proof step, and log its actual reviewed outcome via AUTOGENESIS. A valid lemma without a sufficient lift is not universal progress. Reject a refutation of an auxiliary lemma only in its original domain; it is not automatically a refutation of the conjecture. Preserve actual task, certificate, translation, review, and hashes in the mission journal. No Lean during discovery; no background work. LOGOS arithmetic tests are synthetic software regressions, not measurements of new conjecture solve rate.

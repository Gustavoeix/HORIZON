# Inventing guarded polynomial bounds and exact running-time laws

Consider a nondeterministic process on nonnegative integer pairs. If x>0, set
(x,y) to (x−1,y+x²); if y>0, one may instead set (x,y) to (x,y−1).
No closed formula is supplied to the engine. A termination proof does not
by itself say whether changing the order of operations changes the duration.

```sh
python -B -m frontier.harness 'FRONTIER RESEARCH' - < examples/forge51-invented-duration.json
python -B -m unittest discover -s tests -p 'test_evolution52_polynomial.py'
```

**Exact duration, for every initial state and every scheduler.**
The solver recovers P(x,y) = y + 7x/6 + x²/2 + x³/3. It does not read a
sum-of-squares formula. It solves for a polynomial with unit decrement against
the transitions themselves. The original guarded updates preserve the natural
counters, no move is enabled at (0,0), and a move is enabled at every other
point. The nonnegative rational potential falls by exactly one per move; no
infinite path is possible. Hence every maximal path ends at (0,0), where P=0,
and the number of moves from any source is P(source). From (7,2) it is 149.
A variant with y+x rather than y+x² independently yields y+3x/2+x²/2.

## Two genuinely different objectives

- **guarded_polynomial_descent**: evolve a scalar polynomial rank expression.
  Mutate exponents by multiplication with a state coordinate, keep parents
  with distinct unresolved symbolic obligations, and use concrete failing
  states to choose which parent to recombine with which features and at what
  coefficient. Search checks sign conditions on the polynomial after moving
  the guard's lower corner to zero. Admission recomputes mixed Newton
  differences by evaluation of the submitted AST in the original coordinate
  system. Nonnegative coefficients in the binomial basis, plus constant drop
  at least 1, suffice everywhere on the natural lattice; a finite sample
  alone does not. The recovered 2x³+y bounds, but does **not** generally equal,
  the duration. No scalar affine rank can pay y+=x² for all x while also
  strictly decreasing on y--: that second rule requires a positive weight
  on y and the first rule has unbounded cost against that weight.
- **guarded_polynomial_duration**: request the stronger exact law. Generate a
  degree-filtered monomial space. Map each candidate to its full formal
  decrement vector on all declared transitions. Sparse exact-rational
  elimination finds a representation of the all-ones decrement, retaining
  the combination of generating monomials. A separate checker evaluates
  the resulting polynomial against the original transition maps on an
  unisolvent multivariate simplex. Substitution gives a known degree bound,
  so interpolation verifies an identity for all inputs, not fitted agreement.
  The checker also verifies the terminal-state criterion and potential
  nonnegativity. Different policies may have different durations; when an
  additional y:=y−2 rule is enabled at y>=2, a universal duration formula
  cannot exist. The method returns open, not a false proof.

Both objective packets declare variables, coordinatewise lower guards, a
nonnegative integer matrix, offset, and optional nonnegative polynomial update
terms of degree at most two. Search and replay are local and require no model
call. Certificates are bound to the original packet; a newly proposed program
on changed dynamics is independently checked rather than inherited as true.

## Scoped development evidence

| Update | Evolved upper bound | Candidates | Without witness-guided choices | Exact clock units |
|---|---|---:|---:|---:|
| y+=x | 2x²+y | 8 | 10 | 21 |
| y+=x² | 2x³+y | 29 | 31 | 43 |

Removing nonlinear mutation or recombination left both upper-bound searches
open in these controls. The clock's units are charged column/pivot steps, not
the evolutionary score trials: these columns are **not** cost-equivalent.
Tests additionally explore different schedule orders using a separate exact
enumerator and reject tampered coefficients, source bindings and closure
claims. No token, host-level speed, novelty or open-conjecture claim.

Degree ≤4, at most three counters and 12 declared rules, finite syntax and
memory ceilings. The natural-orthant sign test and the positive-coefficient
clock test are sufficient, not necessary. For example P=x³+13x+y drops by
3(x−2)²+2 when x≥1, x:=x−1, y:=y+9x, but the checker's first Newton
difference is negative and that true ranking remains unaccepted. The discovery
mechanism is open to many generated expressions inside these grammars, not
unrestricted synthesis over all mathematics. Planned wall/CPU limits are
supplied by the public worker; logical work does not represent runtime.

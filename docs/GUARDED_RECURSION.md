# Heuristic discovery, certified guarded recursion

The module synthesizes a terminating recursive program and, when the
solver finds a suitable invariant, an exact numerical postcondition.
Its input is a restricted mathematical rule specification, not
arbitrary user-provided code and not finite examples alone.

```python
from logos.guarded_recursion import synthesize_recursive, compile_recursive

spec = {"dimension": 3, "output": 2, "branches": [
    {"guard": ["any", "pos", "any"],
     "matrix": [[0, 1, 0, 0], [-1, 0, 1, 0], [1, 0, 0, 1]]},
    {"guard": ["pos", "zero", "any"],
     "matrix": [[-1, 1, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]},
]}
result = synthesize_recursive(spec)
assert result["audit"]["termination"] == "proved"
assert result["audit"]["correctness"] == "proved"
run, predict = compile_recursive(spec, result["certificate"])
assert run([8, 0, 0])["value"] == predict([8, 0, 0]) == 36
assert predict([10**18, 17, 2]) == 10**18 * (10**18 + 1) // 2 + 19
```

## Representation, intuition, and exact proof

- A row is an affine update in the form `[bias, coefficient_0, ...]`.
  Simultaneous updates must preserve the natural domain on their entire
  guard. Guards use `zero`, `pos`, and `any` for each coordinate.
  They may not overlap. States outside all guards are terminal.
- The search starts with an outer/inner-counter intuition. It ranks
  sparse nonnegative affine combinations of state coordinates by how
  many not-yet-handled branches they strictly decrease without changing
  the others. Multiple phases are allowed: an outer branch can reset a
  later rank component to a larger value. Replay checks every branch
  and the first nonconstant difference; a lexicographically descending
  tuple of naturals is well-founded.
- The next conjecture is a conserved quantity isolating the desired
  output on all terminal states. The solver tries affine, then
  quadratic forms. An exact failing polynomial coefficient adds a
  constraint. Each failed proposal carries a concrete guarded transition
  with differing before/after values. Those failures refine hypotheses;
  they are not promoted as lemmas.
- Independently of coefficient search, replay checks equality on a
  mathematically complete interpolation grid for a polynomial of
  total degree at most two. For each guard substitute fixed zeroes
  and positive-coordinate offsets; the values at the origin, each
  coordinate point, each doubled coordinate point, and each pair
  point determine every constant, linear, square and cross coefficient.
  Thus this is a polynomial identity proof, not extrapolation from
  a few test inputs. At every terminal orthant, the surviving
  invariant equals a positive multiple of the output coordinate.
  The exact quotient of the initial invariant gives the certified result.
- The evaluator runs the tail recursion by trampoline, or evaluates
  the certified closed form. The execution cap limits a concrete run,
  not the proven input domain. A suspended run reports a reachable
  prefix only. No verified postcondition means `predict` refuses;
  the executable loop may still have a verified termination proof.

## Boundaries

At most six natural-valued state coordinates and 16 branches. No arbitrary
guards, unrestricted recursion, dynamic execution, neural guarantee or
formal Lean endorsement. Rank synthesis explores sparse linear components,
and output-law synthesis only checks degree one and degree two. Failure to
find either is open, even if a genuine solution exists beyond these
grammars. The algebraic certificate is replayed by this engine.

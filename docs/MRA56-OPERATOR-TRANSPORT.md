# Reuse a synthesized operator across a new finite presentation

A program can work in two structures by accident. This APEX route instead asks:
**is there a single change of sorts, operation symbols, and carrier elements that
preserves every primitive and the intended goal, and carries this particular
certified source program to a correct target program?**

The `finite_operator_transport` input contains exactly `source`, its raw
`source_certificate` (the `finite_term_operator.v1` receipt), and `target`,
in addition to `kind`. Source and target are closed
`finite_operator_synthesis` specifications: all sorts and ordered carrier
labels, total primitive tables, input/output sorts and the complete target
function are explicitly supplied. Use the raw receipt inside the PRISM
certificate envelope, not the whole envelope. See
[`examples/mra56-operator-transport.json`](../examples/mra56-operator-transport.json)
for a complete input with independently recomputable source binding.

1. Sort and symbol bijections are enumerated with signature and argument-role
   pruning. Names, declaration order, and carrier order need not agree.
2. Element images are assigned under bijectivity and propagated from every
   primitive equation and target equation. For a primitive `f`, images satisfy
   `h(f(x1,...,xr)) = rename(f)(h(x1),...,h(xr))`. Nullaries are included.
3. A verifier that does not run this search checks each commuting square on
   every input tuple, including tables of primitives unused by the program.
   It then validates the original source proof and destination proof, and
   requires the latter's DAG to be exactly the renamed former. An alternative
   correct destination program is not proof of this transport.
4. The receipt records `sorts`, `operations`, and `elements`, the latter as
   target carrier indices in source order. Its `target_certificate` is portable:
   invoke the ordinary operator verifier on the original destination specification
   and this receipt without running a target term search.

**Scope.** Transfer is complete for presented finite isomorphisms only when the
search finishes within declared bounds; exhaustion and failure to find an
isomorphism remain OPEN, not a refutation of the target conjecture. The source
program may still apply across non-isomorphic structures, but that requires a
separate destination check and does not establish transport of the whole
structure. A completely unknown semantics, infinite carrier, goal in free prose,
or equivalence up to input-variable permutation is outside this route. Primitive
tables come from the user; no source code is executed and no representation
is guessed from samples. The equalities imply transfer for every term by
structural induction, but the runner only issues the submitted program's receipt.

**Cost.** With the checked seven-level saturation fixture, ordinary destination
synthesis examines 14 semantic term classes (532 search units and 42 replay
units); transport with an existing source program uses 196 search units and 148
replay units. These are algorithm-specific counters (table-cell probes,
assignment trials, or instruction evaluations), not measured CPU time or
model tokens. Source synthesis cost is not included. On small/easy programs or
high-symmetry algebras, transport can be more costly than direct proof. Both
discovery and final replay share a hard work limit. Validation of bounded input
shapes, wire serialization, and sorting are not counted as search work.

**Reproduction.** Run `python -B -m unittest -v tests.test_mra56_transport`.
The independent oracle compares the decision on every ordered pair of the 16
binary operation tables on two elements (256 pairs) against direct enumeration
of the two carrier permutations. The suite also covers unrelated but same-size
tables, multisorted signatures, arbitrary element renumbering, budget exhaustion
and several corrupted proof packets. This is an exact finite audit, not a claim
of general mathematical creativity or lower host inference cost.

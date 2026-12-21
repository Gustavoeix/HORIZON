# Extensible mathematical objects and universal path laws

A type name alone does not add a capability. In the 5.1 object calculus, a
new domain-specific type can instead be a structural product or a **refinement**
of an existing exact type. Refinements are predicates made of interpreted
mathematical constructors; the kernel evaluates the predicate whenever a value
is admitted or explicitly cast. No Python names, bytecode, import paths,
network calls or arbitrary evaluators are accepted.

For example, a host can define a new projector type over an existing finite
carrier `V`, with no new solver or Python subclass:

```json
{
  "types":{
    "V":{"kind":"axis","labels":["x","y"]},
    "Q":{"kind":"matrix","source":"V","target":"V"},
    "survey.projection":{"kind":"refine","base":"Q","predicate":{
      "op":"eq","args":[{"op":"compose","args":[{"self":true},{"self":true}]},{"self":true}]}}
  },
  "objects":{"sample":{"type":"survey.projection","value":[[1,0],["1/2",0]]}}
}
```

The admitted matrix genuinely satisfies its defining equation. Replacing the
first diagonal entry by 2 fails that test. Reusable composite objects are
expressions, not opaque result values: an object entry `{"expr": ...}` is
topologically replayed on load. Cyclic or dangling references are rejected.
A live session can call `space.extend(name,expr)`, then save `space.export()`.
Projection from and assembly of records retain field types. Reindexing matrices
or relations requires actual, checked bijections on both axes. Carrier names,
their sorted elements and every relevant refinement are included in value
fingerprints. Equal dimensions are not enough to identify two spaces.

Matrices have declared row and column orientations. Dense input follows the
declaration order; runtime values use canonical sorted labels on each axis, and
the input is permuted to preserve its mathematical meaning. Scalars are exact
integers or rational strings; approximate floats are rejected.

## Source-independent, parametric consequence

`prove_path_identity(space,left,right)` works on a finite but unbounded-in-
cardinality family of models. It quantifies over the used carrier names and
relation signatures. Other declared object values are not used. In the CLI the
same family can be submitted as a `universal_path_identity` contract.

For a binary relation R write [R] for its zero-one indicator and supp(M) for
the nonzero entries of a nonnegative integer matrix. The kernel normalizes
relation expressions to typed paths of letter variables and their converses;
composition concatenates paths, converse reverses and flips the letters, and
identity gives the empty path. This preserves existential path semantics.

For a matrix built from indicators it retains a *sequence of groups*: a group
represents existential relational composition inside one indicator; joining
groups by matrix multiplication counts assignments of the intermediate
boundary indices. Over a finite set this count is positive iff at least one
path exists, so support may erase the grouping. Matrix equality may **not**
erase the grouping. Induction on the finite expression tree proves that equal
typed normal forms give equal denotations on every finite interpretation. No
claim of completeness is needed. Concrete values or finite examples alone do
not prove the identity.

Thus the procedure proves `supp([R]·[S]) = R;S` for arbitrary relations on
compatible carriers; this transports an integer-matrix computation into an
existential-reachability question. It does not prove `[R]·[S] = [R;S]`: two
intermediate witnesses can give 2 on one side and 1 on the other. It does not
reason through cancellation for signed matrices. This is a general theorem
within the fragment, not a new theorem in the literature.

## Limits and reproduction

The finite packet interpreter starts from explicitly declared carriers
(currently 1–64 labels per axis), rational matrices, relations, products and
a bounded expression grammar. Concept names and combinations are extensible;
the trusted semantics of primitives are not synthesized from scratch. Matrix
coefficients have explicit bit bounds and a local operation budget; timing,
memory and provider tokens are not equated with arithmetic operation counts.
Not all mathematical structures are representable, and this is not an
unrestricted natural-language formalizer. A failed normal form is unresolved,
not automatically false. The canonical form judgment is replayed by the same
small kernel; its soundness argument and independent finite cross-checks are
distinct kinds of evidence, not independent Lean verification.

Run `python -B -m unittest discover -s tests -p test_object_space51.py -v`.
The suite also enumerates all 256 pairs of binary relations on two points
against an independent existential path oracle, including input mutations that
must not turn the relational law into a numerical multiplicity identity.

### Inclusion, not just syntactic equality

`path_inclusion` goes beyond common-normal-form equality. Given symbolic
positive path queries P and Q with the same endpoints, it creates the
canonical P instance: a fresh vertex per position and only the labelled
oriented edges needed by P. If Q connects the endpoints, the solver extracts
an endpoint-preserving map from its path into P. Composing this map with any
actual P witness proves P ⊆ Q for **all** finite interpretations. If no such
map exists, that canonical finite instance itself refutes the inclusion. Extra
unused carriers may be populated with isolated points. Thus this is a decision
procedure for that precisely stated query fragment, subject to explicit work
limits. It is not a procedure for all relation expressions, arbitrary logical
formulae, inequalities of signed matrices, or graph isomorphism.

For example, the inclusion R ⊆ R;Rᵀ;R is proved via the discovered map
[0,1,0,1]. Its converse is false: take edges a→b, c→b and c→d. Then (a,d)
is in R;Rᵀ;R but not in R. The independent checker verifies each edge of the
map, or re-evaluates Q on the entire counterinterpretation. The two proof
polarities have different certificate fields and are never interchangeable.

The canonical-instance argument is the path-query specialization of the
classical conjunctive-query homomorphism method, not a priority claim. See
[Chandra and Merlin, STOC 1977](https://doi.org/10.1145/800105.803397).

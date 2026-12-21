# MORPHE: symbolic structure diagrams

`FRONTIER STRUCTURE` now interprets two disjoint scopes.

- A [finite structure](MORPHE_FINITE_STRUCTURES.md) supplies actual tables,
  orders or families of open sets. Exact enumeration is a result about that
  model, not unrestricted algebra or topology.
- A symbolic diagram supplies named structures of arbitrary cardinality,
  typed maps and explicit hypotheses. The result is a conditional theorem in
  a small structural calculus. Finite and symbolic certificates cannot be
  replayed across these scopes.

## Input and search rules

Select `structure_spec.kind = "symbolic_diagram"`. Declare `objects` as names
mapped to finite lists of **structure kinds**, not carriers of elements:
`set`, `monoid`, `group`, `ring`, `poset`, `lattice`, and `topology`.
These declarations allow the corresponding kinds of morphisms; they do not
assert any property of a particular map. Groups inherit their underlying
monoid, lattices their partial order, and all objects their underlying set.
Multiple facets do not imply a compatibility theorem. An object expression
`["product", "A", "B"]` means the ordered Cartesian product, with each common
declared structure given componentwise or by the product topology.

A named map declares `source` and `target`. A map expression can be a name or
one of:

- `["id", object]`
- `["compose", outer, inner]` (also supports a longer ordered composition)
- `["product_map", f, g]` and `["pair", f, g]`
- `["fst", product_object]` or `["snd", product_object]`

An assertion is `["equal", f, g]` or `[property, f]`. Supported properties
are injective, surjective, bijective, monoid_hom, group_hom, ring_hom,
lattice_hom, monotone, order_reflecting, order_isomorphism, continuous,
open_map, homeomorphism and continuous_injection. Ring morphisms preserve
the unit; lattice morphisms preserve binary meets and joins. A topological
homeomorphism is equivalent to a continuous open bijection. In particular
**a continuous bijection is not automatically a homeomorphism.**

Each derivation node must follow a local rule: a listed hypothesis; a typed
identity/projection; definitional equality (normalization of composition,
identities, pairing/projection); composition/product/pairing closure where
valid; a proved one-sided inverse identity; combination or weakening of
properties; or transport along a tabled map equality. For instance, projection
from an arbitrary product is not assumed surjective, and pairing surjective
maps is not assumed surjective. Equality here is not arbitrary higher-order
unification or arbitrary rewriting under formulas. Bounds on proof depth,
path length and work can leave a true assertion open.

The certificate records a typed proof DAG and the digest of the original
entire request. A replay checks the original goal, every rule and required
premise, and rejects wrong endpoints, missing/circular nodes, counterfeit
rules, and proof data disconnected from the final root. It is an independent
traversal of the proposed DAG, with the same trusted small rule relation. It
is not itself a Lean proof or a proof of completeness.

## Reproduce a composed theorem

```sh
python -B -m frontier.harness 'FRONTIER STRUCTURE' - < examples/symbolic-diagram.json
```

In the supplied instance, `h = k ∘ (f × g)` is an explicit diagram equation.
The engine combines product and composition preservation and transfers the
continuous-injection conclusion to `h`. The carriers can be infinite: no
finite model assumption is used. Dropping a needed hypothesis leaves the
goal open. The exact proof as returned and replayed is stored in
`examples/symbolic-diagram-certificate.json`.

The corresponding mathematical statement was also checked as a separate
Lean theorem, `FrontierExample.composed_continuous_injection`, in
`examples/SymbolicDiagram.lean`. The Lean proof uses Mathlib's product and
composition lemmas, not the Python verifier. It is a kernel check of this
example, not automatic translation of every symbolic certificate. Reproduce
with Lean 4.35.0, Mathlib commit
`56a005855ea17e0b0958f73ec801ae140b0a1679` and its dependency paths:

```sh
lean -j 1 examples/SymbolicDiagram.lean
python -B -m unittest tests.test_symbolic_structures tests.test_finite_structures -v
```

The declared theorem depends only on the standard Lean axioms
`propext`, `Classical.choice` and `Quot.sound`; see the recorded tool output
in `examples/symbolic-diagram-lean.log`. The tests also check a finite
countermodel to the false continuous-bijection converse and reject transplanting
that finite certificate into the symbolic request.

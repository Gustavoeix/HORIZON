# MORPHE: exact finite structures

`FRONTIER STRUCTURE` checks explicitly supplied finite models. It runs without
model inference, floating-point arithmetic, executable input or external
libraries. The result certifies **the submitted finite structure**, not an
abstract theorem about all groups, orders, spaces or functions.

## Schema and example

```sh
python -B -m frontier.harness 'FRONTIER STRUCTURE' '{
  "structure_spec": {
    "carriers": {"C": ["e", "g"]},
    "operations": {
      "times": {"args": ["C", "C"], "result": "C", "values": ["e", "g", "g", "e"]}
    },
    "query": {"kind": "commutative_group", "operation": "times", "identity": "e"}
  }
}'
```

A named carrier lists its elements in order. A function table's values follow the
Cartesian product of its input carriers in those orders, with the last input
varying fastest. There are no unchecked partial tables or cross-sort coercions.
Use a result sort of `Bool` for predicates, with JSON booleans for outputs;
a Boolean input is ordered false, true. An arity-zero operation names an
element. A table can also represent a finite symbolic transformation or a
relation-valued predicate, but is not higher-order function inference.

An order declaration is `{"sort":"C","pairs":[["e","e"],["e","g"],["g","g"]]}`.
A topology declaration is `{"sort":"C","opens":[[],["g"],["e","g"]]}`.
These collections may be axiom candidates; their names alone assert nothing.

| Query kind | Required fields besides `kind`; exact check |
|---|---|
| `monoid`, `group`, `commutative_group` | `operation`, `identity`; homogeneous closed table, identity, associativity, then inverses and optionally commutativity |
| `ring` | `addition`, `multiplication`, `zero`, `one`; one carrier, commutative additive group, multiplicative monoid, both distributive laws; allows the trivial ring |
| `partial_order`, `lattice` | `order`; reflexivity, antisymmetry and transitivity, then binary meet/join existence for a lattice |
| `meet_join` | `order`, `left`, `right`; computes greatest lower and least upper bound of the given pair |
| `monotone` | `source` and `target` order names, and a unary `function`; verifies both orders, input/output sorts and preservation of each ordered pair |
| `topology` | `topology`; checks empty/whole carrier, pairwise union and pairwise intersection; on a finite family this checks the full topology axioms |
| `interior`, `closure` | `topology`, `subset`; computes the union of contained opens, or the complement of the interior of the complement |
| `continuous`, `homeomorphism` | `source` and `target` topology names, and a unary `function`; checks preimages of opens, then optionally bijection and continuity of the inverse |
| `formula` | `goal` and optional `objects` and `context`; checks typed MIR entailment in this model. Supports equality, Bool logic, same-sort conditionals, lexical `forall`/`exists`, and applications of the declared finite tables. |

For example, `{"kind":"formula","goal":["forall","x","C",["eq",["times","x","x"],["identity"]]]}`
checks a property of the specified group table if `identity` is supplied as a
zero-arity operation with result `C` and values `["e"]`. A successful entailment
reports both the number of free-variable assignments examined and how many
satisfy the context, so vacuous instances can be distinguished.

## Recheck a result

Submit the exact same structure specification with the returned `certificate`
field alongside it. Replay independently rechecks the result against that
input; it does not trust the declarative fields of the certificate. The digest
binds all sorts, table values, relation/open families and the query. The
verifier uses the same small exact finite semantics and is not a second Lean
kernel. If a required order or topology fails its axioms, a dependent operation
is rejected rather than advertised as a counterexample to a theorem. A
well-typed false assertion returns a concrete failed law or model assignment.

Requests are bounded: eight declared carriers of size at most 16, up to 16
table symbols, arity at most four, at most 4,096 cells per table, and at most 256
candidate opens. An integer `budget` from 1 to 100,000 limits structural steps;
it is not a time/token measurement. Exhaustion means `open`, neither proof nor
refutation. There is no unrestricted topology, abstract algebra automation,
infinite carrier interpretation, higher-order quantification or coercion.

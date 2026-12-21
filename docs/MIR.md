# Typed mathematical states

A frozen state stores O (declarations), Γ (assumptions), G (goals), K (accepted evidence hashes), D (remaining obligations), B (obstacles) and H (actions). Transitions share unchanged terms. Interned prefix trees provide a bounded expression DAG. Sorted JSON and SHA-256 determine object identity. Alpha comparison uses binder depth. Capture-avoiding substitution freshens bound names. An alpha match does not silently change the stored sequent or its context.

Exactly one primary target is required. Choose goal, graph, examples, maps or samples. For goal, declare free symbols in objects. A signature entry such as {"P":["T","Bool"]} introduces an opaque predicate. Use distinct nominal identifiers for distinct carriers. domains maps a finite sort to a nonempty list of distinct labels. Z, N, Q, R and Bool cannot be redefined there. Arithmetic over undeclared abstract carriers stays uninterpreted.

| Constructor | Semantics |
|---|---|
| integer, true, false | Integer literal or Boolean |
| nat n, rat a b, real a b | Nonnegative natural literal or exact fraction with nonzero integer denominator. R only represents the rational fragment |
| mod x n | Residue of an integer with fixed positive modulus greater than one |
| add, sub, mul, le, lt | Same-sort arithmetic and order. No natural subtraction or implicit coercion |
| eq, and, or, implies, not, if | Typed equality, Boolean operators, integer-valued conditional |
| forall x T body, exists x T body | Lexical binders over a declared or nominal sort |
| set, member, union, subset | Nonempty homogeneous finite sets and their relations |
| seq, vec, dot, matrix, mm | Homogeneous sequences, equal-length integer vectors, rectangular row matrices and dimension-checked products |

Use lists such as ["eq",["dot",["vec",1,2],["vec",3,4]],11]. Functions and algebraic operations may be represented by signatures. Their laws require explicit premises. Polynomials use arithmetic trees. Graphs use vertices numbered from zero and undirected edges. Maps update all integer coordinates simultaneously. Samples are integer lists. Examples are integer input-output pairs. Discovery data does not accept extra premises.

The unifier checks sorts and occurrence before replacing designated free variables. Matching rejects incompatible structures. Generalization retains repeated holes and treats binders conservatively. There is no full higher-order unifier or semantic decision procedure for arbitrary structures.

# Concept discovery and quantified reasoning

## Run the examples

```sh
python -B -m horizon.harness 'HORIZON PRISM TRANSLATE' - < examples/prism-quantifiers.json
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-text.json
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-audit.json
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-hidden.json
python -B -m benchmarks.replay_discovery
```

The last command checks stored receipts with the native verifier. The finite example led to a [parametric gate-count theorem](SELECTOR-THEOREM.md). The example table, polynomial certificate and proof of the theorem have different scopes.

## Discover coordinates without observing them

Supply a `structure_sentence` target with an order and tables for the symbols. Table entries follow the lexicographic ordering of tuples on 0 through order minus one. Each function is total. Predicates use integers 0 and 1. A nullary symbol has a one-entry table. The [benchmark](../benchmarks/concepts.py) permutes labels and supplies no factor orders, definitions, or coordinate map.

PRISM fixes every argument but one in each operation. Closing pairs under these unary transformations generates compatible equivalences. Joins can combine partial definitions that individually have nonuniform classes. Candidate projections must give a bijection onto a Cartesian product. Every entry in every operation must commute with both projections. Each relation must equal the conjunction of its projected relations. A subdirect representation alone would be insufficient for the quantifier step.

The constructor normalizes the sentence to prenex form. On each component it records atomic truth patterns on tuples. At earlier quantifiers, tuples are equivalent when they have identical sets of extension types. The product intersects the atomic truth masks before interpreting negations. It then evaluates each distinct pair of extension types.

AXIOM rebuilds the projected tables from the original input. It evaluates the **original syntax tree** by representing satisfying environments as unions of rectangles. Intersection, union and complement implement propositional logic. Existential quantification projects the rectangles. Universal quantification uses the complement of an existential projection of the complement. The two procedures share the parser and table lookup. They use different quantifier algorithms. If no factorization is found, evaluation can fall back to bounded direct enumeration.

### Turn a coordinate system into a definition

An arbitrary list of labels may be meaningless after renumbering. PRISM therefore looks for a term $S(x,y)$ in the original operations that returns the first input on one quotient and the second input on the other. It enumerates terms modulo the current examples, adds the first disagreement to the test set and starts again. A candidate is accepted only after checking every pair in both factors. In a product this implies the selector law for every pair in the original structure.

The two invented concepts have intrinsic definitions. Equality of the first coordinate means $S(x,y)=y$. Equality of the second means $S(x,y)=x$. The coordinates and quotient operations remain usable even if no term was found, but then no term definition is claimed.

A new target can supply the earlier receipt's `selector` field. PRISM recovers projection labels by varying one argument at a time with the other fixed at zero. It must recheck the product and term laws in the new table. The tests cover a different numbering, a different factor order and a failed transfer. Failure of one term leaves the question open.

## Translate a conjecture or proof record

The input is a single sentence or a line-oriented record. Supported labels include Hipótese, Axioma, Lema, Passo, Teorema, Conjectura and their English counterparts. Use one conclusion and put assumptions first. The output includes character offsets, original lines, roles, formulas and normalized forms. A glossary can name unary and binary relations in controlled Portuguese or English sentences. Quantifier order is preserved. The optional glossary is local and must be reviewed as part of the interpretation.

The grammar accepts nested total functions, equality, arbitrary predicates, `!`, `&`, `|`, `->`, `forall` and `exists`. Write constants as `c()`. Quantifiers bind to the right. Use parentheses to delimit scope. Unbound variables, inconsistent signatures, unclassified lines and missing conclusions require review. This is controlled language. It cannot certify that arbitrary prose, implicit domains, overloaded notation or a paper's unstated conventions have been interpreted correctly.

The audit tries each lemma against only the axioms and earlier verified lines. A false line can coexist with a true theorem. The final conclusion is always checked from the original assumptions. A successful reconstruction does not vouch for the author's informal argument.

## First-order consequence and recursive research

A `first_order_consequence` target has an `axioms` list and a `goal` string. Each formula is closed. The prover negates the goal, normalizes quantifiers, introduces fresh Skolem functions depending on preceding universal variables and instantiates universal variables by ground terms. It adds equality and congruence rules for the occurring terms. A contradiction uses a replayable sequence of unit steps and binary splits. A small model of the axioms is also required. A finite countermodel is checked directly on the original formulas. A satisfiable partial grounding alone proves nothing.

The direct proof attempt on the sixth-iterate example remains open at the configured depth. PRISM extracts candidate image predicates from nested terms, tests whether an intermediate statement would suffice and recursively proves the missing statement. It discovers that surjectivity of the third iterate implies surjectivity of the second, which implies surjectivity of the function. Each step names its allowed earlier premises. The final verifier rechecks the complete chain. This is a control for autonomous cuts. A human can solve this example immediately using the fifth iterate as a witness.

When explicitly activated, ATLAS can use a local citation graph.

```sh
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE' - < examples/atlas-gaps.json
```

Only a blocked base obligation triggers reading. The scheduler prioritizes referenced records sharing relevant symbols and avoids cycles. Source assumptions are excluded. Each proposed bridge must prove sufficient, then be proved in its own right. The example uses two illustrative records and an unrelated control. The same target is solvable without any source.

Optional `bibliography` settings on ACTIVATE can provide explicit Crossref DOI seeds or public queries. Lookup is skipped after proof or refutation, and when no open obligation is recorded. Unresolved goals and mandatory gaps affect local ranking. Only the public queries and DOI lookups leave the host. Remote metadata remains a reading queue. The [arXiv reader](PRISM-THEORY.md) is separately activated. No metadata is treated as an axiom.

## Boundaries

- The grammar is first-order over nonempty single-sorted structures. It allows alternating quantifiers and total function symbols up to arity six. It does not quantify over functions. Proof search is incomplete. The small consistency and countermodel search considers up to 256 candidates of orders one and two. Ground instantiation defaults to depth three. Set max_depth on a first_order_consequence target to an integer from 0 to 32. Work and term limits still apply. Equality closure uses at most 36 ground terms.
- Finite input orders are 1–64 with at most 24 symbols and 16,000 entries per table, subject to the native packet cap. The search for two factors and a selector is bounded. Direct products are one possible abstraction. They are not guaranteed to exist. Selector synthesis explores operations of arity at most three and programs of at most 64 nodes.
- Theoretical scope is distinct from discovery limits. A checked first-order contradiction applies to all models of the declared theory. A checked finite sentence applies only to its supplied table. A family certificate checks polynomial conditions for the stated affine theorem, whose remaining reasoning is explained in the mathematical note.
- The native proof base includes the parser, normalization, Skolemization, grounding, algebraic rules and replay code. This is not independent formalization in a separate proof assistant. No open-problem resolution, novelty search or general intelligence score follows from the development examples.

## Discovering finite representations

Run both examples from the repository root.

```sh
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-quotient.json
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-expansion.json
```

For an equality-free sentence PRISM starts with one class. It splits classes whenever replacing one argument changes a predicate value or the current class of a function output. Only symbols appearing in the sentence participate. The checker reconstructs the quotient from every original table entry and requires a surjection. Atom truth therefore agrees under projection, Boolean operations preserve agreement and surjectivity lifts quantified witnesses in either direction. Equality would distinguish members of a single class and disables this route.

The 31-element control yields three classes of sizes 11, 10 and 10. Search used 371 work units and replay used 185. Direct evaluation exhausted one million units. These counts describe the supplied formula and table.

For existential second-order search, list fresh names under `synthesize` on a structure_sentence. The matrix determines each arity and sort. PRISM branches on demanded table cells, backtracks on failed constraints and fills unused cells with zero. Verification evaluates the original sentence against the complete expansion. The example asks for an alternating predicate and a left inverse simultaneously. The search allows up to 12 fresh symbols and 256 nested cell decisions. An unsuccessful search leaves the question open. A witness is specific to the input model.

Numbered theorem and lemma lines support a subset of inline dollar-delimited LaTeX. With explicit ATLAS activation, local citation traversal can follow a reference through a change of vocabulary. The local reader accepts up to 512 documents and a lemma_limit up to 256 within packet and work limits. Extracted lines from partially understood articles are conjectural candidates. Each used claim must follow independently from the target premises. Unparsed passages remain visible in the reading report.

## Symmetry and quantification over functions

For a finite sentence with two leading individual quantifiers and an observed unary function, PRISM can propagate a proposed image of element zero through all observed unary operations. If zero generates the domain this determines a candidate permutation. The checker tests bijectivity and every tuple of every observed symbol. Such a permutation preserves equality and atom truth, hence also Boolean operations and quantification by bijectivity. Powers of the permutation therefore preserve the truth of the outer binder's body. Evaluating that body once per orbit suffices. Fixing additional free parameters would require preserving their values too, so the reduction applies only to the outer binder. A short direct probe precedes this search.

Run `python -B -m benchmarks.orbits` to reproduce the controlled comparison. Columns give order, direct work, search plus replay work, percent saved and elapsed milliseconds for each path. The four relabelings of cyclic shifts gave 77.55%, 89.35%, 93.90% and 95.90% savings. Work counts include atom evaluations, propagation steps and table checks. They exclude Python overhead. These are four sizes of one family. On asymmetric inputs a failed search can add work.

For alternating finite second-order quantifiers, pass this packet to HORIZON PRISM DISCOVER.

```json
{"target":{"kind":"structure_sentence","structure":{"order":3,"symbols":{}},"prefix":[["forall","f"],["exists","g"]],"sentence":"forall x. f(x)=g(x)"}}
```

Here each function f admits a matching g. Reversing the prefix asks for one g matching every f and yields a refutation. Prefix order determines dependencies. The interpreter enumerates total tables with short-circuit evaluation and replays the decision by recomputation. Cost can grow exponentially. Use synthesize for existential witness tables. Exhaustion is inconclusive.

The controlled translator also accepts labeled multiline display formulas delimited by `\[` and `\]`. Citation traversal keeps initial seeds first and prioritizes subsequent references by depth minus the parent title's vocabulary overlap with the local focus. This heuristic estimates relevance only.

## Infinite domains

[Infinite colorings and minimal forcing families](INFINITE.md) describes the infinite_avoidance target, the Portuguese and English question formats, ATLAS deletion trials and a sharp thirteen-position result with independently reproducible witnesses.

[Global proofs and stopping rules](GLOBAL.md) covers exact extremal densities, global polynomial inequalities, symbolic summation and suppression of repeated mission attempts.

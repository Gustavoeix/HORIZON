# PRISM · From new relations to checked arguments

## Reproduce the controls

Run from the repository root on Python 3.11+.

```sh
python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-erdos60.json
python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-ramsey34.json
python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-cube4.json
python -B -m benchmarks.relational
python -B -m benchmarks.folding
```

PRISM accepts a fresh relational vocabulary without a solver registration per predicate. Specify exactly what the relations mean and which axioms apply. All judgments refer to the specified theory. Real-world interpretations and translations from prose require separate review.

## Generalization on a local Erdős 60 argument

```python
import json
from pathlib import Path
from horizon.harness import invoke
p = json.loads(Path("examples/prism-erdos60.json").read_text())["prism"]
r = invoke("HORIZON PRISM THEORY", {"target": p, "limit": 10, "budget": 50000})
print(r["generalization"]["problem"])
print(r["explanation"])
```

Let $E$ be a binary relation. Suppose any two distinct endpoints have at most one directed walk of length two between them, in the sense of at most one middle vertex. If $E(u,x)$ and $\neg E(u,v)$, then $x\ne v$. If $E(x,a), E(a,v), E(x,b), E(b,v)$, apply the assumption to $x,v$ to get $a=b$. In a simple undirected graph without four-cycles, this is one side of the matching argument for newly created cycles. The other side follows by reversing the path in the undirected setting.

PRISM removes symmetry and irreflexivity from the local implication. It returns an explicit countermodel for each of eight unsuccessful deletions, comprising the remaining axiom and the seven literals of the goal. These countermodels refer to their own trial packets. This is a local irredundancy check under single deletions. It says nothing about uniqueness among possible formulations, global stability or an asymptotic lower bound. See [the original pilot](INQUIRY54-ERDOS60.md).

## Language and verification

Use `kind: "relational_consequence"`, an `axioms` list and a `goal` string. Each clause has a conjunction on the left of `->` and a disjunction on the right. Either side may be empty. Write `!` for negation, `&` for conjunction and `|` for disjunction. Every term is a universally quantified variable scoped to its clause. Variables need not be distinct. Only `eq` has built-in meaning. Other predicate names have arity one to four, consistent within the theory. There are no function symbols, individual constants, relation quantifiers, or existential conclusions.

The checker uses two different witnesses.

1. **Positive consequence.** Assume a violation of the goal. Its variables name witnesses. Every universal axiom holds on the induced substructure of those witnesses, including when some coincide. Ground axioms on the witness indices, enforce equivalence and predicate substitution, and negate the goal. Check unit inferences and every branch of a contradiction tree. Check a separate one-element model of the axioms to avoid accepting an inconsistent theory. This consistency test works because there are no functions or individual constants.
2. **Refutation.** Evaluate every assignment to every original axiom directly on the finite quotient model. Confirm a concrete violating assignment to the goal. `true` lists positive predicate tuples. Unlisted tuples are false. `values` assigns the goal variables in order of first occurrence. A countermodel need not be minimal.

During a split, witness transpositions must preserve the set of negated goal facts and every prior branch decision as a set. The universal theory is invariant under index permutations. A checked star of transpositions generates all permutations of the selected literals. One branch per possible number of true literals therefore suffices. The checker reconstructs these conditions. Propagated facts follow from the assumptions and decisions. For unbranched proofs PRISM also removes unused unit inferences and renders short traces with zero-based support indices.

The theory builder proposes clauses by variable renaming, unification and binary resolution over up to two generations. It prioritizes goal vocabulary and checks candidates against the original axioms. Greedy generalization deletes a hypothesis or literal only after a new proof. Surviving countermodels identify barriers. Proposed clauses do not automatically enter a persistent library.

Hard bounds include 64 axioms, 96 literals per clause, 12 goal variables, a grounding estimate of 400,000, proof depth 100, 30,000 trace entries and at most 24 intermediate lines per composed proof. The APEX relational ceiling is 1,000,000 logical work units. Work includes distinct ground clauses and clause inspections during search. Parsing, permutation tests and verifier time are separate. The worker also enforces memory, time and packet limits. Exhaustion returns open. An inconsistent theory does not receive a positive certificate.

## Reading and transferring an argument with ATLAS

Only use this when explicitly activated for the request.

```sh
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE' - < examples/atlas-transfer.json
```

The example is an illustrative formal record. Each article provides a source, domain, relational problem and ordered `steps`. PRISM validates each line against the original premises and earlier verified lines, then the conclusion. A failed line can have its own countermodel even if another proof of the conclusion exists. The composed verifier reconstructs the context in order. It does not treat the article as an axiom.

The transfer search tries predicate renamings and argument permutations with matching arities. Every proposed image must be proved again in the target theory. This establishes a destination lemma, not an isomorphism of fields. The report separates formal audits, transfers, synthesized clauses, generalization barriers, composed arguments and the original target. Article records require explicit formalization. Arbitrary natural-language articles are not converted into formal proofs by this mechanism.

For recursive bibliography discovery use `HORIZON ATLAS ACTIVATE LITERATURE` with a JSON packet containing public DOI `seeds` or public `queries`, `depth` (0–5), `max_lookups` (1–40) and optional local `focus` text. LENS follows outbound DOI references on Crossref, deduplicates cycles, favors nearer references from relevant parents, and reports failed queries, failed DOIs and pending references. Each item contributes up to 50 outgoing edges, or 30 for initial search results. Query strings and requested DOIs go to Crossref. Focus text remains local. Bibliographic metadata does not imply proof status. The traversal tests use mocked responses. The [arXiv formula reader](PRISM-THEORY.md) is a separate opt-in operation.

## Universal graph inequalities

For a finite simple pattern $H$ with $m>0$ edges and any finite simple graph $G$ on at least one vertex, let $t(H,G)$ be the probability that an independent uniform map on vertices preserves all edges. PRISM searches for certificates of

$$t(H,G)\ge t(K_2,G)^m.$$

These are Sidorenko inequalities. The mathematical rules below are part of the trusted reasoning base. The code verifies their combinatorial premises. This is not a Lean formalization.

**Folds.** A certificate describes an involutive automorphism fixing a separator pointwise and swapping two sides without edges between them. Fold either side onto the other. The images of the whole edge set under the listed maps must eventually consist of one edge.

To see why this suffices, put $T(S)=t((V(H),S),G)$ for an edge subset $S$. If $G$ has no edges the inequality is immediate. Otherwise bipartiteness makes every $T(S)$ positive. Conditional on the fixed vertices, the two sides factor. Cauchy–Schwarz with the fixed-edge indicator as weight gives $T(S)^2\le T(f^{-1}S)T(g^{-1}S)$ for the two opposite folds. Their inverse images have combined size $2|S|$. Thus

$$D(S)=\log T(S)-\frac{|S|}{m}\log T(E(H))$$

is at most the average of its two successors. At a maximum, both successors must also maximize. Apply the inverse-image operations in reverse certificate order. The composite edge map is constant, so the resulting subset is empty or full, both with defect zero. Hence every defect is nonpositive. Taking a singleton proves the claimed bound. The approach is related to Conlon and Lee's [Finite reflection groups and graph norms](https://arxiv.org/abs/1611.05784).

**Tree components.** Choose a uniformly random oriented edge of $G$, and extend along the certified tree by choosing a uniform neighbor independently for each new vertex. Write $M=2|E(G)|$, $N=|V(G)|$ and $\pi(v)=\deg(v)/M$. The marginal at every vertex is $\pi$. For a tree with $m$ edges this random homomorphism has entropy $m\log M-(m-1)H(\pi)\ge m\log M-(m-1)\log N$. Entropy is bounded above by the logarithm of the number of homomorphisms. Exponentiating and normalizing proves the bound. Disjoint components multiply and isolated vertices have no effect.

The pattern search accepts simple bipartite graphs with 2–24 vertices and 1–96 edges. The search for a collapse uses a bounded beam, so inability to find a sequence is inconclusive. Homomorphism counts include repeated vertices. They cannot be substituted directly for the number of distinct copies in Erdős 60.

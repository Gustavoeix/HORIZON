# Erdős–Gyárfás #64 • translation subgraphs

## Status and scope

The [question](https://www.erdosproblems.com/64) asks whether every nonempty finite simple graph of minimum degree at least three has a simple cycle whose length is a power of two. We treat it as unresolved for this investigation. The [problem inventory](https://github.com/teorth/erdosproblems/blob/a24fbddd88bf1685750229af2bf639a4768d167e/data/problems.yaml) lists #64 as falsifiable with proof claims. Direct access to the problem page returned HTTP 403. Current consensus and priority were not independently established.

Before search, KOSMOS screened the unrestricted claim. All seven cards require extra conditions. See the [versioned source review](LITERATURE.md) for Garcia and Ducoffe–Dumitru on bounded orders, Hu–Shen and Hegde et al. on excluded induced paths and Uyar's reports. An order bound cannot cover arbitrary groups. No outside proof was imported. This problem already appeared in development. This is a research case study with no held-out or novelty claim.

## Restricted theorem

Let G be any abelian group and S contain three distinct elements. Join x on the left to x+s on the right for every s in S. This bipartite graph contains a simple cycle of length 4, 8 or 16. It suffices to have this graph as a subgraph. Cycles need not be induced.

Translate the right side to make the chosen shifts 0, b, c. The homomorphism from the integer plane to G taking (u,v) to ub+vc describes every walk starting at left zero. No finite generation assumption on G is needed. The following gives a finite proof by cases.

1. Read the symbols 0, 1, 2 as zero and the two coordinate vectors. Add on even steps and subtract on odd steps, starting at step zero. A word of even length L closes if the final displacement maps to zero.
2. A closed word is simple exactly when its first L prefix positions (including the empty prefix) are distinct within each parity. A collision kills their difference. Sign does not matter. Differences (1,0), (0,1), (1,-1) cannot vanish.
3. At a node with assumed zero relations R, the integer span of R lies in the kernel. Use a word with displacement in that span. If simple we are done. Otherwise append one of its same-parity differences to R. Every possible collision must have a child proof. Stop with contradiction whenever the span contains a forbidden difference.
4. The table gives every non-contradictory node. Each row lists **all** assumed relations at that node. Empty leaves in the [certificate](../knowledge/translation40.json) discharge the contradictions. The checker recomputes all branches including those leaves. Induction from leaves to root proves the result.

| R | Word |
|---|---|
| empty | 0101012010201212 |
| (3,0) | 01012102 |
| (2,-1), (3,0) | 0102 |
| (3,-1) | 01212102 |
| (2,-2), (3,-1) | 0102 |
| (2,1) | 10202012 |
| (0,2), (2,1) | 1012 |
| (2,0) | 0101 |
| (2,-1) | 0121 |
| (2,-2) | 1212 |
| (1,2) | 20101021 |
| (1,2), (2,0) | 0101 |
| (1,1) | 0102 |
| (1,-2) | 0212 |
| (0,2) | 0202 |

The search uses gcds of minors for subgroup membership. A separate checker uses column Hermite normal form, recomputes interval sums, checks progress at every split, rejects missing or extraneous nodes and requires the empty root. The trusted bridge from these arithmetic checks to graphs is the argument above. No proof assistant verified that bridge.

## Independent obstruction and interpretation

In the cyclic group of order 19 take shifts 0,1,8. Vertices 0–18 are left and 19–37 are right. A witness in order is

    0 19 18 37 17 36 16 24 5 25 6 33 14 34 7 27 0

A simple-path enumeration found neither 4 nor 8. Separately, use directed edges as states and allow (u,v) to (v,w) when u differs from w. The traces of powers 4 and 8 of this transition matrix both vanish. Any simple cycle of either length would contribute a positive term. Therefore the upper bound 16 is sharp for the smallest power-of-two cycle in this class. Positive trace at 16 alone would not certify simplicity. [Machine record](obstruction40.json).

The same argument transfers to disjoint matchings given by identity and two commuting permutations. On the orbit of a point the stabilizer in the integer plane is a subgroup. Commutation makes a relation fixing one point fix the entire orbit. The trajectory therefore factors through the quotient. ACTION checks those assumptions and the final edges. This argument fails for arbitrary cubic graphs. Even in the bipartite case matching permutations need not commute. Minimum degree alone supplies no translation structure.

## Reproduction

From the repository root with SymPy installed, write fresh outputs outside the evidence tree.

    python -B -m benchmarks.translation40 /tmp/translation.json
    python -B -m benchmarks.obstruction40 > /tmp/obstruction.json

The first experiment uses a temporary private store, saves the proof and locally fitted guard predictor, then replays every normalized cyclic triple through order 30. The second performs the reuse diagnostic and searches for a sharpness witness. Wall time varies. Compare proof maps, scopes and witnesses. Private store references identify snapshots within their original run. Portable proof maps do not require those snapshots.

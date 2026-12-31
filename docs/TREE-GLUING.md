# From a pattern to a reusable proof rule

The inputs supply no decomposition, intermediate objects or search proposals. These procedures instantiate established mathematical principles. They make no claim of historical novelty.

## Tree gluing

```sh
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/prism-tree-gluing.json
```

The graph density target asks whether $t(H,G)\ge p^{e(H)}$ for $p=2|E(G)|/|V(G)|^2$ in all finite nonempty simple graphs. Homomorphisms may identify vertices. If the host has no edges the result is immediate. Discard isolated pattern vertices, which cancel in the density.

For a connected cyclic pattern with up to 12 active vertices, the search reserves part of the budget for a different representation if edge folding fails. It enumerates induced trees, then grows a cover one tree at a time. Each new bag must meet the previous union in a nonempty set S contained in an earlier parent. Search compares distances between marked vertices of S. Replay independently trims leaves outside S and checks rooted isomorphism of the two minimal subtrees with every vertex of S fixed. It checks treehood, fresh vertices and coverage of every original edge. A failed bounded search is inconclusive.

### The entropy argument behind replay

On each tree draw a stationary random walk, starting the root at the degree-biased distribution $\pi$ and sending each child independently to a uniformly random neighbour of its parent. Each oriented edge is uniform over directed host edges. Reversibility makes the law independent of the root. Marginalizing a leaf removes it, so the marked hull comparison implies equal boundary distributions.

Let $h=H(\pi)$ and $I=2h-\log(2|E(G)|)$, the mutual information on a single edge. A tree with $v$ vertices and $e$ edges has entropy $vh-eI$. Glue the new law conditionally independently given S. This preserves every earlier bag law. For the induced forest on S, the chain rule and conditioning on just one parent per nonroot give $H(S)\le |S|h-e(S)I$. Hence the new entropy is at least the old entropy plus the contribution of the fresh vertices and edges. Induction yields

$$
\log |\mathrm{Hom}(H,G)|\ge v(H)h-e(H)I
=e(H)\log(2|E(G)|)+(v(H)-2e(H))h.
$$

Use $v(H)\le 2e(H)$ and $h\le\log |V(G)|$, then divide the count by $|V(G)|^{v(H)}$. This proves the claimed density bound.

Each nonroot bag now supplies an extension operator. Keep its entire boundary fixed and repeat its interior on fresh vertices any nonnegative number of times. Every new copy still has its original parent as a witness. The exponent increases by the number of fresh edges per copy. For the example, the learned rule gives $5+2k$ for every $k\ge0$. The Python operator constructs and replays individual instances up to the native 24-vertex and 96-edge bounds.

```python
import json
from pathlib import Path
from frontier.forge.tree_gluing import extend
from horizon.harness import invoke

request = json.loads(Path("examples/prism-tree-gluing.json").read_text())
out = invoke("RESEARCH", request)
certificate = out["checkpoint"]["events"][-1]["certificate"]
instance = extend(request["spec"]["goal"], certificate, bag=1, copies=3)
assert invoke("VERIFY", {"prism":instance["problem"], "certificate":instance["certificate"]})["accepted"]
```

## Injective counts from an extremal question

```sh
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/inquiry54_erdos60.json
```

With no typed goal, a literal expression such as `ex(n,C4)` or `ex(n,K_{2,3})` can seed a separate `motif_count_identity` experiment. The recognizer covers these two pattern grammars up to seven vertices. The typed counter itself accepts arbitrary simple patterns of orders 2–7 without isolates. Text matching selects a topic only. The resulting law belongs to the auxiliary contract and never certifies the conjecture.

Group vertices with identical open neighbourhoods. Remove one such class T of size r, leaving an induced core. For each injective edge-preserving map f from the core, let c(f) count unused common neighbours of the boundary of T. Every choice of r vertices allows r! extensions because T is independent. Each non-induced copy has exactly $|\mathrm{Aut}(H)|$ labelled embeddings. Replay checks the proposed class and recomputes the symmetry factor from pairwise adjacency.

$$
\frac{|\mathrm{Aut}(H)|}{r!}\,N_H(G) = \sum_f {c(f)\choose r}.
$$

For $K_{a,r}$ the index reduces to unordered a-subsets A. The multiplier becomes 2 for equal shores and 1 otherwise. Count the first moment of c(A) by the vertex on the other side, giving $\sum_v {d_v\choose a}$. Subtract the line through the values at r−1 and r of the convex binomial sequence. The remaining sum $D=\sum_A[{c(A)\choose r}-c(A)+r-1]$ is nonnegative.

For a four-cycle, with $m$ edges on $n$ vertices and $V=\sum_v(d_v-2m/n)^2$, this gives

$$
2N_{C_4}(G)=2m^2/n-m-{n\choose2}+V/2+D.
$$

Here D counts missing common-neighbour pairs plus $(c-1)(c-2)/2$ for each pair with codegree $c\ge3$. The next obstacle is to control the combined residual at $m=\mathrm{ex}(n,C_4)+1$ uniformly in n. No such estimate follows from this decomposition alone.

An optional search within the remaining budget tries to falsify exact dependence on the degree sequence. It starts at a degree-moment upper bound on the extremal size and searches downwards. A returned pair is verified independently by enumerating complete cross-edge sets, a smaller avoiding graph and every graph of the claimed threshold size. At order six the search found two eight-edge graphs with degrees 1, 2, 2, 3, 4, 4 and respectively three and two four-cycles. This establishes failure of exact prediction at that order. It leaves possible lower bounds using degrees open.

Only the finite experiment uses host orders up to six. The symbolic counting identity applies at every positive order. These counting arguments concern injective copies. A homomorphism inequality cannot be substituted for one of them.

# DISCOVERY 3.5: certified separator composition

This operator counts and constructs undirected spanning cycles in a finite
simple graph with a small separator. Each edge-set is counted once, not
once per orientation or starting vertex. The input selects two nonempty
interiors and the shared separator; there may be no edge directly between
the interiors. An edge with both endpoints in the separator belongs to
the left piece by definition.

```python
from logos.discovery35 import solve, verify

graph = {
    "vertices": 8,
    "separator": [0,1,2,3], "left": [4,5],
    "edges": [[a,b] for a in range(4) for b in (4,5)]
             + [[0,6],[1,6],[2,7],[3,7]],
}
r = solve(graph)
assert r["count"] == 4
assert r["obstructions"]["example"]["premature_components"] == [[0,1],[2,3]]
assert verify(graph,r["certificate"]) == "proved"
```

## Invented representation and composition theorem

1. A spanning cycle restricts on each side to a linear forest, with degree
   two at every interior vertex and degree at most two on the separator.
   Since both sides have interior vertices, a closed cycle wholly inside
   one side cannot be a restriction of a spanning cycle.
2. For each local forest collect the separator degree vector and the
   pairing of boundary degree-one vertices made by its paths. The pairing
   is inferred from exact constructions; it is indispensable. In the
   example all four ports have degree one on each side, but equal pairings
   close two separate circuits, whereas either of the two other pairings
   creates one connected cycle.
3. Two profiles compose if the boundary degrees add to two and the
   multigraph of paired ports is connected. Then all vertices in the
   joined graph have degree two and the common port paths form one
   component. Distinct choices of local forests give distinct edge sets:
   a global solution determines each restriction uniquely. Thus the
   product of multiplicities for each compatible pair, summed over all
   pairs, is the exact spanning-cycle count.
4. The certificate includes complete local tables and one representative
   for each entry. Replay independently enumerates every local edge
   subset in Gray-code order and classifies components by traversal;
   discovery uses incremental pruning and traces open endpoints. Replay
   compares counts and separately checks the global witness if the count
   is positive.

The helper `repair_separator_cycles` can abduce a one-edge change in a
failed case. It verifies a count of zero for the original graph, a positive
count for the altered graph, and that the constructed witness uses the
proposed added edge. This proves minimality in number of added edges (one);
it does not claim uniqueness. When no tested repair works, the outcome
is open, not proof that repair is impossible.

## Bounds

Up to 18 vertices, six boundary vertices, 18 edges per side, and 4,096
retained profiles per side. Work includes both discovery and independent
replay; the exact bound is not a time or token measurement. A budget
or capacity failure stays open even if a useful hint was found. This
is a finite combinatorial engine, not an unbounded general cycle oracle,
a proof of Gallai or an original solution to an Erdős problem.

## Graph-only separator proposals

`infer_separator_cycles({"vertices": n, "edges": E}, budget, max_probes,
max_separator)` is an optional operation separate from `solve`, which
continues to use an explicit separator. It tests small vertex subsets
in deterministic degree-priority order. Removing a proposed subset
produces connected components. A dynamic program packs those components
into two side capacities, minimizing a local edge-enumeration proxy for
that proposal. A returned certificate preserves the entire original
graph and includes the inferred partition and the ordinary cycle proof.
Replay via `verify_inferred_separator(graph, certificate)` first checks
graph preservation, then independently checks whole counts. Running
out of separator probes or work returns open; it says nothing about
whether the graph contains a cycle.

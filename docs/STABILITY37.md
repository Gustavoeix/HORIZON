# Finite graph stability and triangle deletion certificates

The `stability37_spec` route of `FRONTIER TRANSFER` dispatches two verifiable finite-graph methods. They do not report solutions to open extremal problems or prove an asymptotic graph removal lemma. Vertex indices are 0 through n−1; simple edges may be submitted in either orientation. Submit the same specification and returned certificate to `FRONTIER VERIFY` for replay.

## Mantel stability and concrete edits

```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{
  "stability37_spec":{"kind":"mantel_stability","vertices":5,
                     "edges":[[0,1],[1,2],[2,3],[3,4],[0,4]]}
}'
```

Let the original graph be triangle-free with n vertices and m edges. Select a maximum-degree vertex v, let A=N(v) and let B be its complement. A is independent. Write d=|A|, b=e(B), and Δ=d(n−d)−m. Summing the degrees over B gives m+b≤d(n−d). Hence b≤Δ. The number of missing cross edges is Δ+b≤2Δ. Deleting the b internal edges and inserting the missing cross edges gives the complete bipartite graph on A and B, with at most 3Δ≤3(floor(n²/4)−m) edits. The certificate also reports (|A|−|B|)²≤n²−4m because d(n−d)≥m.

The checker independently verifies triangle-freeness, maximum degree, both edit lists, and the degree/count inequalities. The above C5 has deficit 1 and needs 3 edits for this partition; exhaustive independent cut enumeration also shows 3 is minimum among all complete bipartite graphs on its five vertices. At equality in Mantel's bound, the method certifies zero edits. A triangle in the original input fails the hypothesis and is returned as an exact obstruction instead of asserting stability.

## Triangle deletion via witness packing and edge loads

Choose `kind:"triangle_removal"` to obtain the exact original triangle count T and a finite deletion certificate. The compiler greedily packs edge-disjoint triangles. The set of all 3k edges from a maximal packing of size k meets every triangle; otherwise a disjoint triangle could be added. The tool prunes any packed edge whose restoration leaves the remaining deletion set still hitting all triangles. Its returned set D therefore makes the original graph triangle-free and satisfies |D|≤3k≤3T.

Every triangle deletion set has size at least k, by edge-disjointness of the packing. It also has size at least ceil(T/L) if T>0, where L is the maximum number of original triangles containing an edge, because each deleted edge destroys at most L original triangles. The tool reports the better lower bound and the actual upper bound |D|; it claims optimality only if they agree. There is no claimed relation of the form T=o(n³) ⇒ |D|=o(n²). The checker independently enumerates unordered triples, rechecks each packing member and disjointness, verifies residual triangle-freeness, and recomputes loads and both bounds.

Examples: two triangles sharing an edge give matching bounds of one (delete the shared edge), while K4 gives a count of four, an incidence lower bound of two, and can leave a gap between the verified lower and upper bounds.

## Scope and controls

Seven tests include all 1,024 simple labeled five-vertex graphs in Mantel's mode and all 64 labeled four-vertex graphs for deletion, compared against independently optimized deletion by exhaustive enumeration. They also cover equality for both vertex-count parities, the sharp C5, forged edit/count/scope fields, duplicate packing and a low-budget path. At most 96 vertices. The work threshold is a deterministic logical-size precheck, not a runtime or optimality guarantee.

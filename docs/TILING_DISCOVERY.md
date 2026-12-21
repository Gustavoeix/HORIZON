# Certificate-producing tiling discovery

Given a finite board and finitely many geometric tile types, the engine
searches for a covering by disjoint legal placements or a proof that none
exists. There are unlimited copies of each tile. Each shape must be a
four-connected polyomino with 2–8 squares. The allowed motions are
`translations`, `rotations`, or `dihedral` (the last includes reflections).
Inputs cap the board at 48 squares and support at most four tile types.

```python
from logos.tiling_invention import invent_tiling, verify_tiling

spec = {
    "board": [[x, y] for x in range(5) for y in range(5) if (x,y) != (4,0)],
    "tiles": [[[0,0],[1,0],[1,1],[2,1]]],
    "motion": "dihedral",
}
result = invent_tiling(spec)
assert result["status"] == "untileable"
assert verify_tiling(spec, result["certificate"])["valid"]
assert result["lemmas"] == {"pivot": 1, "coloring": 2, "signed_cut": 0}
```

This 24-square example is not excluded by tile area. Choose one square and
branch over the two legal placements covering it. The solver learns a
different modulo-three invariant in each residual problem and uses both
lemmas to close the original board. No case may be omitted. This is a
checkable result for the explicit specimen, not a novelty claim.

## Discovery and independent proof

- **Construction:** Placements are generated directly from allowable
  transformations and translated copies. Replay separately enumerates
  signed permutation matrices and placements using a different anchor.
  It checks board membership, shape and permitted orientation, total
  coverage, and disjointness.
- **Checkerboard generalization:** Discover modular cell weights by imposing
  zero weight on every legal placement and nonzero weight on the entire
  residual board. Replay checks all placement incidences exactly. The
  number of cells can be divisible by the tile area and this can still
  obstruct coverage. Coefficients are searched only modulo 2 or 3.
- **Signed cuts:** In the bipartite domino fragment, augmenting paths
  produce either a matching or a deficient subset. A deficiency
  generates a signed weight: negative on the deficient set, positive
  on its neighborhood. The checker needs only the resulting inequality:
  every allowed tile has nonnegative weight but the target has negative
  weight. Even a globally balanced checkerboard can have such a cut.
- **Whole obstruction:** If a short local lemma does not apply, enumerate
  every placement at an uncovered square, then check each smaller region.
  Repeated residuals share a proof node. The checker verifies each edge's
  exact residual and that all pivot choices are present; it refuses a
  clipped branch or unbound lemma. A coverless square is the zero-branch
  base case. An empty residual is a solution, never an obstruction.

Masks index cells in sorted lexicographic coordinate order. All certificates
are bound to the submitted specification. Discovery and replay budgets are
tracked independently; exhausted search, exhausted replay, or a proof
exceeding the node cap stays open. This is a finite combinatorial fragment,
not a decision procedure for unbounded tiling or arbitrary exact cover.

Reproduce finite controls with
`python -B -m benchmarks.tiling_invention_controls`. The oracle separately
enumerates geometric copies and uses plain exact cover without learned
obstructions or proof sharing.

## Reusable sealed-subboard lemma

`reuse_tiling_obstruction(target, source, certificate, [dx, dy])` translates
a previously verified obstruction into a larger board with the same tile
grammar. Every old local premise is remapped to the target indices. A
new proof node checks that no allowed placement in the larger board crosses
the boundary of the translated subboard. Any tiling of the larger board
would then restrict to a tiling of the translated subboard, a contradiction.
An embedding alone is insufficient; for example a length-three bar cannot
carry its domino obstruction into a length-four bar. The checker refuses
such a transport even when the source proof is valid.

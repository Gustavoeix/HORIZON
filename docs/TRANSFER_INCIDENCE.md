# Certified local four-cycle supersaturation from incidence geometry

This operator transfers an incidence axiom into a quantitative graph-edit argument. It serves as a local extremal-graph research tool. It does not certify that an incidence graph is extremal, settle the one-edge-above-extremality problem, or make a claim about graphs far from a supplied template.

```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{
  "incidence_spec":{
    "kind":"linear_incidence_c4_transfer",
    "source":{"kind":"linear_space","points":7,
      "blocks":[[0,1,2],[0,3,4],[0,5,6],[1,3,5],[1,4,6],[2,3,6],[2,4,5]]},
    "target":{"kind":"incidence_edit_family","claim":"single_addition_c4_lower_bound",
      "candidates":[[0,3],[2,4]],"required_additions":2,"max_deletions":2}
  }
}'
```

The engine verifies that any two distinct points are in a unique block. An absent or repeated point pair produces a specific obstruction, not a counterexample to the intended graph theorem. Vertex namespaces are point indices and block indices, and only distinct cross-part edges may be added or removed.

## Transport theorem and edit bounds

The original graph H sees each incidence as a point–block edge. The pair axiom implies H has no four-cycle: its two point vertices would be together in both block vertices. Consider a missing edge e=(p,b). For every x in b, choose the unique block j that contains both p and x. Since p is not in b, x is not p and j is not b. The three old edges p−j−x−b form a simple path. They are pairwise edge-disjoint over the choices of x: if two choices shared j, those two points would lie in both j and b, contrary to the incidence axiom; their last edges are different, and an internal edge cannot have point endpoint p or block endpoint b. Conversely, every old-edge length-three path between p and b arises that way.

After arbitrary old-edge deletions, each surviving path closes a four-cycle when e is added. Four-cycles counted for different e are distinct, because each has exactly one added edge. With a concrete target
`{"kind":"edited_incidence_graph","claim":"single_addition_c4_count","add":[...],"delete":[...]}`, the engine returns the **exact** count of four-cycles of that restricted type. It is a lower bound on all four-cycles; equal for one added edge because the original graph is four-cycle-free.

For a family target, choose exactly k among the candidate closing edges and delete at most r original edges. The certificate computes two valid lower bounds:

1. **Separate charges.** Each closing edge e=(p,b) has at least max(0, |b|−r) survivors. Sum the k smallest such numbers over the candidate pool.
2. **Shared charges.** A deleted old edge f can destroy at most one path per chosen closing edge, and at most its total path load ℓ(f) over the whole candidate pool, hence at most min(k, ℓ(f)) paths. Sum the r largest charges as an upper bound on total loss. Subtract this from the sum of the k smallest unedited path counts.

Take the maximum of these bounds and zero. Different deleted edges may hit the same path, in which case summing charges overestimates the true loss and remains sound. The Fano-plane control above guarantees 3 rather than the separate bound of 2; the actual minimum is 3 across all 232 choices of up to two deleted edges. The two path supports intersect in one original incidence, so the two largest deletion charges are 2 and 1 rather than 2 and 2.

## Replay and limits

Pass the same original specification and returned certificate to `FRONTIER VERIFY`. The proof compiler uses a unique point-pair table; the checker reconstructs the paths instead via original neighborhood intersections, verifies old-edge-disjointness, then recomputes the concrete count or universal budget bound. An exact result is limited to the original scope. Both hashes and numerical outputs can be checked, but the hash does not establish the graph mathematics.

`python -B -m unittest discover -s tests -p test_incidence_transfer.py -v`

Controls include 616 Fano single-addition/deletion cases, exact enumeration of the sharp family and a varying candidate pool, order-three and order-five projective planes, nonuniform blocks, cycles outside the one-added-edge scope, altered scopes/witnesses/counts, and malformed incidence axioms. Budget exhaustion returns open. The fragment caps point count at 128, block count at 256, and edit lists at 512; it does not find or infer the best incidence template for an arbitrary graph.

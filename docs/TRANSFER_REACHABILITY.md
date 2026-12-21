# APHAIRESIS/APORIA: from abstract order predicates to concrete graph obstructions

The opt-in `FRONTIER TRANSFER` route for `reachability_spec` is a certified, counterexample-guided transfer between finite observational predicates (truth values ordered by implication) and directed graph reachability. It deliberately does not claim cross-domain generalization beyond the stated fragment.

```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{
  "reachability_spec":{
    "kind":"finite_graph_reachability",
    "vertices":5, "edges":[[0,1],[2,4],[1,0]],
    "observation":[0,1,1,3,4], "start":0, "target":4
  }
}'
```

- A path certificate proves reachability.
- An observational separator certificate refutes reachability. Re-run the same command with the exact `reachability_spec` and the returned `certificate` at the top level to replay independently.
- An insufficient budget returns `open` and pending obligations, never a negative theorem.

## Scope and proof

Vertices are numbered 0 through n−1, with a total initial observation map on them. The abstraction identifies vertices with the same observation; the quotient contains edge a→b **if any** concrete edge has source in a and destination in b. Every finite concrete walk projects to an abstract walk. The quotient may have additional walks because two consecutive abstract edges can use different representatives.

The engine searches the quotient for a path. When no such path exists, its reachable observation classes form an inductive predicate. Written as p: observations → {0,1}, it satisfies p(start)=1 and p(target)=0, with p(a)≤p(b) on every abstract edge. Pull back p to vertices. The local checker verifies start/target and monotonicity on **every original edge**, with no dependence on the quotient search. Along any finite concrete path that starts in the predicate, induction on path length shows p remains 1. Therefore the specified target is unreachable; the statement is not about an unexplored region scored heuristically. The same verified separator prevents paths from *any* included vertex to *any* excluded vertex.

An abstract path is never a proof. Lift it by retaining **all** concrete representatives obtainable along each prefix, not one arbitrary representative. On failure, pick the last prefix with a nonempty concrete lift. Its reached representatives are a proper subset of their abstract class: a missing edge needed another representative, or the final representative was not the concrete target. Split that one fiber into the reached representatives and the others, preserving all original distinctions. Every such split increases the number of classes. Without a work limit, eventually all relevant distinctions are represented, and with singleton classes the quotient is the original graph. Resource exhaustion is an open result. A valid lift is replayed as a concrete path against the original edges.

In the example, abstract label 1 conflates two vertices. The edge implied by 2→4 cannot follow the prefix 0→1 in the concrete graph. A split gives the invariant containing 0 and 1. Adding edges 0→3 and 3→2 is a matched positive: the same short abstract path is spurious, but the refined search lifts 0→3→2→4. Both outcomes are exact.

The two independent certificate shapes are disjoint and bind to a digest of the original request. A path must contain actual vertices and edges with the correct endpoints. A negative certificate must provide a total map refining the supplied observations, valid inductive classes, and original-edge closure. Certification uses only exact bounded operations, no solver or model. Digests track scope, not correctness.

## Controls and limits

`python -B -m unittest discover -s tests -p test_reachability_transfer.py -v`

Seven test methods include 2,880 comparisons to independent concrete closure (all 64 loopless directed graphs on 3 vertices, 5 observation partitions, and 9 source/target pairs), tampered scope/edge/partition controls, and deterministic exhaustion. Limits: 256 vertices, 8,192 edges, logical transition work budget ≤ 2,000,000. The user-provided observation may produce little or no compression. This proof of sound transfer and tested functionality is not evidence of speed over ordinary reachability algorithms on general graphs or of analogous transfers in unmodeled domains.

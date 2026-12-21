# Certified topology via graph chord coordinates

`FRONTIER TRANSFER` with `transfer36_spec` transfers the one-skeleton of a finite simplicial complex into an exact coordinate system for its homology over F₂. Each listed face is a filled triangle, not just a three-cycle. Vertices are indexed 0 through n−1, and query entries are **edge indices in the submitted edge order**.

```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{
  "transfer36_spec":{
    "kind":"simplicial_homology_f2", "vertices":3,
    "edges":[[0,1],[1,2],[0,2]], "faces":[[0,1,2]], "queries":[[0,1,2],[0]]
  }
}'
```

The filled triangle gives Betti numbers (1,0,0) and Euler characteristic 1. The three-edge chain bounds face 0. The single-edge chain is not a cycle, with odd endpoints 0 and 1. Deleting the face changes the Betti numbers to (1,1,0); the same closed chain now has a nontrivial cocycle witness. Replay the exact request and certificate with `FRONTIER VERIFY`.

## Structural bridge

Choose a spanning forest of the one-skeleton. A chord is an edge absent from this forest. For each chord e, its endpoints are joined by a unique forest path, giving a fundamental cycle z_e by adding e. Projecting a cycle to its coordinates on chords sends z_e to the corresponding standard basis vector. This map is injective because a nonempty subgraph of a forest with an edge has a leaf of odd degree in one component; thus no nonzero F₂ cycle lives wholly in the forest. It is surjective by the fundamental cycles. This explicitly identifies the entire cycle space with a full binary vector space indexed by chords.

Each triangle boundary has three edges and is a cycle. Apply the chord isomorphism to each face boundary, choose independent boundary columns, and extend them by standard coordinate vectors to a full basis. A certificate supplies a dual basis: pairing every dual row against every basis column must give the corresponding identity matrix. The checker also recomposes every triangular boundary coordinate from the selected boundary columns. Thus the proof gives both independence and span, instead of trusting a reported rank.

The unfilled quotient coordinates give H₁. Every nonselected face gives a relation to its exact selected-face combination, yielding one independent H₂ cycle since each relation has a distinct nonselected face and there are no 3-cells. H₀ counts the checked connected components. The checker verifies both the simplex count and the computed Betti form of Euler characteristic.

For queried closed chains, an explicit list of triangles replays to the original edge mask when the query bounds. Otherwise the certificate supplies a cocycle mask on original edges: it vanishes on each original triangle boundary and pairs to one with the queried chain, proving no listed 2-chain can fill it. A noncycle query lists its exact odd vertices. The checker never reruns the elimination used to discover these certificates.

## Controls and scope

`python -B -m unittest discover -s tests -p test_transfer36.py -v`

Seven tests include 113 finite simplicial complexes on four labelled vertices, compared against direct enumeration of binary boundary spans, plus a tetrahedral sphere, a periodically triangulated torus with certified nonboundary loops, disconnected graphs, malformed simplices and tampered bases/counts. The fragment covers complexes of dimension at most two (24 vertices, 64 edges, 128 faces and 16 query chains), only over F₂. It does not establish integral torsion, homotopy type, arbitrary manifold recognition, or solutions to open conjectures. The work threshold is a deterministic logical-size check, not a runtime guarantee.

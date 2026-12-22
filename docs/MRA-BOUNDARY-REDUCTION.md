# Reusable, goal-directed boundary reduction

`network_boundary_shortcut` asks for the electrical response seen by an **explicitly named set of terminals**, not a solution for one fixed voltage. The constructor discards the interior only after producing a witness that reconstructs the minimizing interior voltages and certifies the terminal response for every real boundary assignment. This is a scoped, classical reduction discovered on the input graph, not a new theorem in electrical network theory.

## A complete example

```json
{"kind":"network_boundary_shortcut","vertices":["s","x","t"],"terminals":["s","t"],"edges":[["s","x",1],["x","t",2]]}
```

It yields the single terminal edge `["s","t","2/3"]`, with interior lift `x = s/3 + 2t/3`. The compact host insight omits the full lift; the replayable certificate retains it. Currents are outward, and the energy convention is the sum of conductance times squared voltage difference over **unordered** edges (no additional factor of 1/2).

```python
from frontier.forge.accelerate55 import compute
from frontier.forge.reduce55 import compile_response

p = {"kind":"network_boundary_shortcut","vertices":["s","x","t"],
     "terminals":["s","t"],"edges":[["s","x",1],["x","t",2]]}
result = compute(p)
run = compile_response(p, result["certificate"]["receipt"])
assert run([3,0]) == {"currents":["2","-2"], "minimum_energy":"6","edge_evaluations":1}
```

## Construction and independent proof

At a chosen interior vertex `v`, completing the square in its incident energy gives its optimum voltage as the conductance-weighted mean of its neighbors and adds a conductance `c_iv c_vj / sum_k c_vk` to each pair of neighbors. Zero-fill leaves are eliminated first; otherwise the planner selects a minimum-degree vertex and breaks ties by the number of currently absent neighbor pairs. A reverse pass composes local means into the lifting matrix `H`. This is a heuristic for economical construction, not an optimization proof.

The verifier does **not** execute a star–mesh transformation. It independently computes the currents of every original edge on each column of `H` and verifies:

1. The boundary rows of `H` are the identity in the requested terminal order.
2. All interior fluxes are zero.
3. All terminal fluxes match the Laplacian of the proposed reduced positive network.

For any boundary data `b`, let `u=Hb`. Linearity gives the checked currents on `u`. For any other extension `u+z`, the vector `z` vanishes on the boundary. With `L` the original Laplacian, the cross term `zᵀLu` vanishes by interior harmonicity. The excess energy is exactly `zᵀLz ≥ 0`, with equality only if `z` is constant on every component; each component has a terminal, so `z=0`. Thus the harmonic extension is the unique minimizer. Its energy is `bᵀL_reduced b`. No sampling of boundary conditions is used in the certificate.

## Costs, controls and limitations

The checked macro supports many queries: after compilation each query takes one edge evaluation per nonzero reduced edge. It is not faster in all graphs; eliminating interiors may densify the terminal network, and preparation and proof checking are real costs. Scanning all competing elimination orders would itself be expensive. The input-order control uses the identical arithmetic, budgets, lift reconstruction and verification; only pivot selection changes.

A reproducible sparse-fill control has a hub, nine nonterminal leaves and two terminal leaves, with all eleven incident conductances equal to one. Listing the hub first gives:

| Ordering | Pair updates | New fill edges | Charged construction + constructor replay |
|---|---:|---:|---:|
| Input | 220 | 55 | 448 |
| Degree / fill | 1 | 1 | 122 |

The resulting checked boundary edge has conductance 1/2 in both cases. This control deliberately exposes a bad ordering: it is not a result against an optimized solver. Work units count degree scans, examined fill pairs, pivot neighbors, pair updates, lift coefficients and replayed edge/basis contributions, not CPU instructions or tokens. The public PRISM boundary rechecks the receipt separately. The test suite also compares all simple labelled four-vertex edge supports (fixed two-terminal boundary, varying rational conductances) against an independent dense Dirichlet solve and checks forged responses and changed original hypotheses.

Closed input language: simple undirected graphs, every component contains a terminal; positive integer or rational-string conductances, no parallel edges or loops, up to 48 vertices, 256 edges, and 16 terminals. Coefficient and work caps may leave a valid problem open. The same certificate does **not** imply preservation of all graph eigenvalues, internal edge currents without the lift, time-dependent response, or nonlinear behavior. Compare inputs with only terminals: there may be no work worth compressing.

Reproduce: `python -B -m unittest discover -s tests -p test_reduce55.py -v`.

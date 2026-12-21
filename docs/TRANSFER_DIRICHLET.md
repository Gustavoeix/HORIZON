# Higher-order Dirichlet transfer: probability → weighted physical networks

The certified `FRONTIER TRANSFER` variant with `dirichlet_spec` transports a **linear operator on entire boundary functions**, rather than a scalar value or a label match. The source is a reversible Markov chain; supported targets are a finite resistor network and a scalar network of springs with positive conductances/stiffnesses. The returned matrix is a representation-independent way to apply the transferred strategy to every real boundary assignment.

```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{
 "dirichlet_spec":{
   "kind":"reversible_dirichlet_transport",
   "source":{"kind":"reversible_chain",
     "transition":[[[1,2],[1,2],0],[[1,5],[1,5],[3,5]],[0,[3,4],[1,4]]],
     "measure":[2,5,4],"boundary":[0,2]},
   "target":{"kind":"resistor_network","claim":"unique_boundary_extension",
     "vertices":3,"edges":[[2,0,1],[0,1,3]],"boundary":[1,2]}
 }
}'
```

The certificate gives correspondence `[2,0,1]` from chain vertices to the target and matrix `[[[3,4],[1,4]],[1,0],[0,1]]` in target vertex and boundary order. Thus vertex zero has value `(3/4)b₁ + (1/4)b₂` for every real choice of the two prescribed voltages. Supply the exact same `dirichlet_spec` and returned `certificate` at the top level to replay. Integers and explicit rational pairs are accepted; no approximate arithmetic enters the proof.

## Bridge and universal certificate

1. The checker requires a finite nonnegative row-stochastic source matrix P and positive measure m. It checks detailed balance mᵢPᵢⱼ = mⱼPⱼᵢ. Send each pair of **distinct** source states to an undirected conductance Cᵢⱼ = mᵢPᵢⱼ. Self-loops are irrelevant to this construction and may be present in the source.
2. Discover a bijection that preserves **all** pair conductances (including missing edges) and maps the boundary set exactly. Candidate search uses weighted neighborhood signatures; rejecting a signature or exhausting that search is not a negative theorem about the target.
3. On the source, build the linear extension operator H by solving the rational matrix equation (I−Pᴵᴵ)Hᴵ = Pᴵᴮ with identity boundary rows. The superscripts select interior/boundary blocks. Map rows and columns to the target, taking into account each declared boundary order.
4. Independently replay the claimed source and target matrix equations and identity boundary rows. For target interior i, check every column k of `Σⱼ Cᵢⱼ (Hᵢₖ−Hⱼₖ)=0`. This is the Kirchhoff/force balance law. The coefficient equality entails equilibrium for every real boundary vector, not only vectors explicitly tested. The source equation corresponds to the same law since multiplying hᵢ−ΣⱼPᵢⱼhⱼ by mᵢ gives the target expression. Every coefficient, boundary order, and conductance is rechecked; the digest only binds provenance.

## Uniqueness

Every connected target component must touch the boundary. For two equilibria with the same boundary values, their difference d vanishes there. Multiply each Laplacian row by dᵢ and sum; by symmetry this equals the sum over undirected edges of Cᵢⱼ(dᵢ−dⱼ)². It is zero because interior Laplacian rows vanish and boundary dᵢ vanish. Positivity forces d constant along edges, and anchoring forces that constant to be zero on each component. This proves uniqueness for every real boundary assignment. No connectedness assumption for the whole network is required. The same argument forces the source's interior matrix to be invertible under the checked bridge.

## Controls and limits

`python -B -m unittest discover -s tests -p test_dirichlet_transfer.py -v`

Controls cover an uneven resistor path, a cyclic spring network with three independent inputs, disconnected anchored networks, 96 relabelings/weight values checked against the series-resistance formula, and adversarial changes (source nonreversibility, lost anchor, wrong correspondence, false coefficients, wrong scope and budget). Up to 12 vertices; budget controls correspondence and elimination work. This is a checked transfer of an operation between finite probability and physical equilibrium models. It is not a proof procedure for arbitrary systems of equations, AC networks, vector-valued spring geometry, or general analogical learning.

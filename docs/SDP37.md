# Rational semidefinite bounds and exact certificates

`logos.sdp37.verify(spec, cert)` checks the rational equality-constrained SDP

```text
maximize <C, X>             subject to <A_i, X> = b_i, X ⪰ 0
dual: minimize b⋅y          subject to S = sum_i y_i A_i − C ⪰ 0.
```

Symmetric matrix inner products include both off-diagonal entries. The
multipliers of equalities are unrestricted in sign. The proof is weak
duality: for feasible witnesses the objective gap is
`b⋅y − <C,X> = <S,X> ≥ 0`. Both PSD conditions are checked by independently
multiplying rational unit-lower factors `X=Lx Dx Lxᵀ` and `S=Ls Ds Lsᵀ`,
with **nonnegative**, rather than strictly positive, diagonal entries.
Zero pivots and singular matrices are therefore accepted; changing a pivot or
matrix without matching the complete rational factor product is rejected.
There is no tolerance, approximate optimum, automatic strong-duality claim
or external solver. The two exact values are valid bounds even with positive
gap. A zero gap certifies attained SDP optimality. Missing certificates do not
prove infeasibility or unboundedness. This verifier is exact rational Python,
not `Lean` certification, and is bounded to at most 20 dimensions and 64 equalities.

A generic input is:

```json
{"kind":"equality_sdp","objective":[[-2,0],[0,-1]],
 "constraints":[{"matrix":[[1,0],[0,1]],"rhs":1}]}
```

Use integers or rational pairs `[numerator, positive denominator]`. The
certificate has these fields: `kind: "rational_sdp_ldl_v1"`, `contract_sha256`
(from `contract_digest(spec)`), the symmetric primal matrix `primal`, dual
vector `dual`, and `primal_ldl` and `slack_ldl` dictionaries with `L` and
`D`. The supplied raw specification is bound exactly, including the
interpretation and ordering of its coefficients; no claimed objective, gap
or outcome from the certificate is used. For the example, take
`X=diag(0,1)`, `y=(-1)` and both `L=I` with `Dx=(0,1)`, `Ds=(1,0)`.
The optimum is −1.

## Constructive graph case

`solve({"kind":"maxcut","vertices":n,"edges":[[u,v,w],…]}, budget)` takes a
finite simple positive-weight graph on vertices `0..n-1`; an unweighted
edge `[u,v]` has weight one. The relaxation uses `C=L_graph/4` and
`X_ii=1`. For a graph cut the rank-one matrix `ssᵀ`, `s_i∈{−1,1}`, has
the cut as its objective. Thus a certified dual upper bound for the SDP
also bounds MaxCut. The lower bound for MaxCut comes **only** from the explicit
cut signs, not from an arbitrary feasible SDP matrix. For integer edge
weights the graph upper bound may be rounded down independently of the SDP
value.

- For any component, the constructor can take a cut matrix and dual
  `y_i=deg_w(i)/2`, for which `S` is a quarter of the weighted signless
  Laplacian, a sum of PSD terms. For bipartite components, the cut crosses
  every edge, attaining the common primal/dual value.
- For a whole triangle component of equal positive weight `w`, let the
  diagonal of `X` be 1 and the off-diagonal be −1/2. Set each
  `y_i=3w/4`. The PSD matrices have ranks two and one and the
  common optimum is `9w/4`, whereas the explicit cut weighs `2w`.
- Disconnected components form a block sum; bipartite components and
  equal-weight triangles give an exact SDP optimum for their disjoint
  union, including isolated vertices. For other components the constructor
  gives bounds, not an answer to the general MaxCut search.

The scale of work and dimensions are capped; a budget failure yields `open`.
The endpoint returns `optimal_sdp` or `certified_bounds` with exact
`primal_value`, `dual_value`, `gap`, and separate graph bounds when
applicable. To reproduce the Python checks:

```sh
python -B -m unittest tests.test_sdp37 -v
```

# Certified transfer: complex Hilbert projection to real Euclidean geometry

The `projector_spec` variant of `FRONTIER TRANSFER` finds and certifies an operator that assigns every real input its unique nearest point in the submitted real linear kernel. Source data are finite complex linear constraints with exact Gaussian-rational entries. Coordinates in the target are explicitly interleaved: (Re z₀, Im z₀, Re z₁, Im z₁, …). The two systems need not present the same rows, use the same row count, or have independent rows.

```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{
  "projector_spec":{
    "kind":"hermitian_to_real_projection",
    "source":{"kind":"complex_hilbert_kernel","dimension":2,
       "constraints":[[[1,0],[0,1]]]},
    "target":{"kind":"real_euclidean_kernel","coordinates":"interleaved",
       "claim":"unique_nearest_feasible",
       "constraints":[[2,1,1,-2],[-1,3,3,1],[4,2,2,-4]]}
  }
}'
```

A complex entry is an explicit `[real,imaginary]` pair; a real entry is an integer or a reduced or unreduced rational `[numerator,positive_denominator]`. In the example the source is z₀+i z₁=0, while the target mixes its real and imaginary equations and repeats one combination. The engine returns the exact target projection with rows
`(1/2,0,0,1/2),(0,1/2,-1/2,0),(0,-1/2,1/2,0),(1/2,0,0,1/2)`. Pass the same `projector_spec` and the returned `certificate` to the same command to replay; the checker does not repeat the search or elimination.

## Exact structural bridge

Replace each a+i b by its 2×2 real matrix with rows (a,−b) and (b,a), denoted ρ(a+i b). Taking real and imaginary parts shows that ρ(Az)=ρ(A)ρ(z), and multiplying the 2×2 blocks shows ρ preserves products, sums, identity and conjugate transpose (which becomes real transpose). It preserves the vector norm and is a bijection of underlying real vector spaces.

For the submitted complex constraint matrix A and target real matrix C, prove both row containments with explicit rational matrices U and V:
`C = U ρ(A)` and `ρ(A) = V C`. This proves equality of the realified complex feasible set and the target feasible set, not merely agreement of a sample of feasible vectors.

Construction finds a row basis B=E A using exact Gaussian-rational elimination. If B has positive rank, compute
`M = B* (B B*)⁻¹ E` and `P = I − M A`.
The Gram matrix is invertible because B has independent rows, so B* is injective and v*B B*v equals the squared norm of B*v. If A is zero, take P=I and M=0. Candidate Q=ρ(P) is the target operator.

## Independent replay and universal conclusion

The checker recomputes:
- P=P*, P²=P, AP=0, I−P=MA;
- Q=ρ(P), both constraint row containments, Q=Qᵀ, Q²=Q, CQ=0;
- I−Q=ρ(M)VC, directly in target arithmetic.

Thus Qx is feasible for every real x. If Cy=0, then Qy=y by the final factorization. Hence x−Qx is orthogonal to Qx−y: Q(x−Qx)=0, Q(Qx−y)=Qx−y, and Q is symmetric. The Pythagorean identity gives
`‖x−y‖² = ‖x−Qx‖² + ‖Qx−y‖²`.
This proves both minimum distance and uniqueness for all real input points. The scope digest binds the exact original specifications and ordering; it does not substitute for any identity.

If a proposed row containment fails, APORIA returns a checked exact nullspace vector that satisfies one original constraint system but violates a stated row of the other. The obstruction's direction identifies which inclusion failed. It rules out this correspondence, not the existence of a closest point for the target alone. Budget exhaustion leaves the request open.

## Verification and limits

`python -B -m unittest discover -s tests -p test_projector_transfer.py -v`

Eight unit tests cover 49 rank-one fractional controls against independently derived diagonal formulas, reordered/mixed and redundant equations, the zero and full-rank extremes, exact obstructions in both directions, coefficient and scope tampering, coordinate conventions, and work exhaustion. This implements a checked operator-level correspondence across finite complex/real linear geometry. It does not certify nonlinear constraints, non-Euclidean norms, indefinite forms, general operator theory, or unrestricted analogy. Source complex dimensions and row counts are at most six and target row count at most twelve; coefficient and work budgets are explicit. No dynamic library or solver runs external code.

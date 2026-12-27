# From polynomial state maps to conserved quantities

A first integral is a polynomial that stays unchanged under every allowed
move, for every rational state, not merely along a sampled orbit. The
`polynomial_first_integrals` contract synthesizes such a polynomial from
the maps. The input specifies neither a conservation formula nor examples of
states that should satisfy it.

**Example.** Supply the three quadratic involutions that replace one
coordinate of a triple by three times the product of the others minus the
old coordinate. Searching the cubic grammar yields, up to scaling,
`a²+b²+c²−3abc`, the familiar Markov invariant. Replaying its transformed
coefficients certifies it for all rational triples and all finite sequences
of the three moves. Its values on (1,1,1) and (1,1,3) are 0 and 2, so the
second triple is unreachable from the first. Searching only through degree
two produces no separator. Asking about (0,0,0) instead of (1,1,3) returns
**open**: equality of the invariant is not a path. This rediscovers known
mathematics; it is not a new theorem about Markov numbers.

The exact source packet for this example is in
[`examples/forge53_vieta_invariant.json`](../examples/forge53_vieta_invariant.json).
For programmatic use, call `frontier.forge.invariants53.discover(packet)`
where `packet` is its inner `forge` object, and then
`verify(packet,result["certificate"])`. `verify_bounded` separately reports
acceptance and work charged under a supplied budget.

## Language and proof contract

- `variables`: one to four distinct ordered names; `degree`: witness degree
  from one through four. `maps` gives one to six named coordinate maps, each
  with as many coordinate polynomials as variables.
- Each polynomial is a list of `[coefficient,[powers...]]`. Use distinct
  nonnegative exponent vectors (total degree at most four). Zero is `[]`.
  Input coefficients are integers or strings such as `"-7/3"`. No floats or
  executable expressions. The input limit is 32 nonzero terms per coordinate
  and 128 bits in each coefficient's numerator and denominator.
- Without `separate`, the contract requests any nonconstant conserved
  polynomial. With `separate:{"initial":[...],"target":[...]}`, it requests
  one that separates the given points. A verified certificate then proves
  unreachability under forward moves, including arbitrary compositions.
- Discovery builds the sparse linear kernel of all coefficient equations
  `P(F_i(x))−P(x)=0` in the specified monomial span (the constant is
  removed). Monomial-prefix caching shares pullbacks. Sparse rational
  echelon reduction produces candidates; the first suitable witness is
  returned, not a claim that the certificate describes every invariant.
- Replay does not invoke optimization, row reduction or the search's sparse
  polynomial multiplier. It independently distributes products of the
  original coordinate polynomials and rejects any nonzero discrepancy.
  It rechecks the endpoint inequality if requested. The source includes
  all action maps, both endpoints and the degree bound.
- Both paths are bounded by integer work units and rational bit limits.
  Units estimate arithmetic effort, not elapsed seconds or model tokens.
  Failure, equality on the endpoints or budget exhaustion yields **open**,
  never a reachability decision, proof of nonexistence in unrestricted
  degree, or completeness guarantee.

## Discovering laws specific to a starting state

A polynomial can stay zero on a whole orbit even when its value changes elsewhere. Ask PRISM to synthesize inductive equations with [polynomial_orbit](../examples/prism-orbit.json). The older first-integral contract still asks for global conservation.

    python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-orbit.json

Use the same variables, degree and maps as above. Add an exact rational point `initial` and exactly one of the following obligations.

* `exclude` gives a point claimed to be unreachable under every finite sequence of the declared actions.
* `identity` gives a polynomial of at most the declared degree claimed to vanish on all reachable states, including the initial state.

In the example PRISM discovers $f=x^2-y$. Under the first move $f$ becomes $xf$. Under the second it becomes $3f$. Starting at the origin both moves preserve $f=0$. At $(1000,999999)$ the value is one, so the target is impossible. The packet supplies no equation to use. In fact the first move alone admits no nonconstant globally conserved polynomial. In coordinates $(x,f)$ it sends $(x,f)$ to $(x+1,xf)$. A coefficient $a_j(x)$ of $f^j$ in a conserved polynomial would satisfy $a_j(x)=x^j a_j(x+1)$. Degree comparison eliminates all positive $j$, and a periodic polynomial over the rationals is constant.

### How the compiler finds auxiliary equations

PRISM tries dependency-closed coordinates first and keeps the original exponent slots for replay. For an identity or cost it follows dependencies backwards from the requested terms. For exclusion it can try closed coordinate projections. Hitting a projected point never suffices to refute an exclusion. Failed projections consume work and leave a reserve for the full system.

Let $V_d$ contain the monomials through degree $d$, including the constant. Expand a sampled state only when its monomial evaluation vector increases rank. This expands at most $\binom{n+d}{d}$ states in that pass. Linear dependence permits skipping a sample during discovery. It cannot justify induction for nonlinear maps.

Start with the subspace $K_0$ of polynomials vanishing on the retained states. For maximum action degree $r$ use $k=\max(0,r-1)$ and define

$$
J_k(K)=\mathrm{span}\{x^a f:f\in K,\ |a|\le k\},\qquad
K_{i+1}=\{f\in K_i: f\circ T\in J_k(K_i)\text{ for every action }T\}.
$$

Sparse elimination computes the kernel of the stacked pullback remainders. All coordinates of the expanded polynomials participate, including terms above $d$. Every strict step reduces dimension. Every family closed under these bounded multipliers and vanishing initially also vanishes on the samples by induction. It stays inside each successive space by monotonicity of $J_k$. Thus a completed calculation gives the greatest such subspace in the selected variables. This algebraic statement assumes exact operations and sufficient resources. It gives no completeness guarantee for arbitrary polynomial proofs.

The final receipt keeps only equations needed for the conclusion and their transitive dependencies. AXIOM checks initial vanishing and, for every action and equation, expands the identity

$$f_i(T(x))=\sum_j q_{ij,T}(x)f_j(x).$$

This proves simultaneous preservation even when no single equation closes alone. AXIOM checks the final combination against the requested identity or evaluates it at the excluded point. The same synthesis can discharge [endpoint sums](APEX-PATH-SUM.md#paths-from-a-specified-initial-state).

### Negative evidence and costs

If an identity survives sampling but fails symbolic closure, the compiler may refine its sampling coordinates once with monomials in the pulled-back goal. For $x'=x+1$ and $y'=y+x(x-1)(x-2)$ from $(0,0)$, the first four states have $y=0$. A linear sample can miss the next change. Adding the quadratic and cubic terms exposes the violation. A refutation contains an actual word of up to 70 actions, indexed in sorted map-name order. AXIOM executes the word on the full original state, including for a zero-step refutation. An unproved claim with no checked counterexample remains open.

The budget includes input and evidence blocks, sampled evaluations, sparse arithmetic, elimination, failed restrictions and independent replay. The replay field is part of total work. The counter prices logical operations, not CPU cycles or heap bytes. Arithmetic has a 2048-bit coefficient guard. Large intermediate expressions, unavailable multipliers or a failed replay can leave the goal open. See the [implementation](../frontier/forge/orbit.py) and [adversarial checks](../tests/test_orbit.py).

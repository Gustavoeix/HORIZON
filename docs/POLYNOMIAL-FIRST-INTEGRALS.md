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

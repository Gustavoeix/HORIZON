# FORGE 1.0: exact changes of representation

The certificate checks two distinct claims: that the new representation has
the same answer, and that the generated witness is sufficient to compute that
answer. Neither claim is inferred from similar-looking examples.

## An order map becomes an antidifference

The `poset_order_count` input specifies a strict finite order by acyclic
generating pairs on the labels 0 through m−1. The quantity of interest is the
number of weakly order-preserving maps into an n-element chain, for **every**
integer n ≥ 0. FORGE computes the cover relations and tries a pivot whose
deletion leaves no cover relation on the remaining vertices. Transitive input
edges need not touch the pivot. The pivot label is k; the other labels are
fiber coordinates. Each lies between 0 and n−1 and, where required by the
order, above or below k. The inverse coordinate map is explicit. Replay checks
that the comparisons encoded by the facets have the same transitive closure
as the original input order; merely counting the same few examples is not
enough. If no valid pivot is found, the route returns open.

The resulting `lattice_slice_count` goal represents bounded integer boxes
in each layer 0 ≤ k < n. A facet on coordinate x with coefficients [a,b,c,d]
denotes a*x + b*k + c*n ≤ d, with a = ±1. The engine derives active
integer upper and lower endpoints from the facets. For every candidate endpoint
comparison the required inequality is affine on the integer cone n=k+s+1,
k,s≥0. Checking the constant and the two slopes suffices on the unbounded
cone. If there is no global active bound, this implementation does not silently
pick one side of the crossing. Width zero is allowed.

Independent fiber coordinates give a product P(k,n) of exact integer slice
widths. The count equals the sum of P over k. A polynomial F with
F(k+1,n)−F(k,n)=P(k,n) is one **sufficient** witness, not an extra
assumption. The synthesis engine searches for F; proof replay verifies the
identity and the endpoint claim F(n,n)−F(0,n), including the empty sum at
n=0. Degree-bounded polynomial identity checks use exact arithmetic.

Example: two inputs below a pivot and two above it, including redundant
transitive comparisons. The discovered slice polynomial is (k+1)²(n−k)².
Its sum is n(n+1)(n+2)(n²+2n+2)/30. The constant-time-in-n evaluation is
specific to this symbolic result; it is not a complexity bound for arbitrary
order polynomials. See `examples/forge-poset.json`.

## A packing becomes a bipartite matching

Index the supplied family (including duplicate members and empty sets). Two
indices conflict if the sets meet. In the conflict graph of edges of a simple
bipartite graph, three mutually incident edges have a common endpoint: the
triangle alternative is impossible. For each pair of adjacent conflict
vertices, the engine therefore tries the two vertices together with their common
neighbors as one endpoint star. It checks these clusters, supplies private
endpoints for incomplete incidences, finds a bipartition, and verifies **both
directions** of the claim that conflicts correspond exactly to shared endpoints.

It then finds a matching by augmenting paths and constructs an upper bound
from alternating reachability. To certify the answer on the original input,
it supplies a nonconflicting set of size L and a partition of all indices into
U pairwise-conflicting classes. At most one item can be chosen from each class:
L ≤ optimum ≤ U. Only equality certifies the optimum. If no bipartite
representation is obtained, the algorithm attempts this same bound directly;
unequal bounds mean partial information, not impossibility. The procedure neither
solves general packing efficiently nor establishes a new matching theorem.

Both graph and geometric search are bounded; exhausting a budget is not a
mathematical obstruction. These are exact transfers on specified fragments,
not evidence of advantage over an unaided reasoning model.

# Uniform dependent random choice

**Claim.** For *every* finite simple bipartite graph with fixed part sizes
(a,b) and at least (m) edges, there exists a left subset of size at
least (u) in which each (r)-subset has at least (k) common right
neighbors. If the certified lower bound falls short, the target remains
open; the certificate is not a refutation. A subset smaller than (r)
satisfies the condition vacuously. No graph is supplied or sampled.

This implements a bounded search over numerical certificates for the
[dependent random choice method](https://arxiv.org/abs/0909.3271).
It does not claim a new general theorem or sharp extremal thresholds.

## Verification argument

For nonnegative integers (n,d,h) with (n>0), write (d=qn+s),
(0\le s<n), and put
`B(n,d,h)=(n-s)binom(q,h)+s binom(q+1,h)`, where `binom(q,h)=0`
when (h>q). Nonnegative integer degrees of total at least (d) have
sum of their (h)-binomials at least (B(n,d,h)). The increments of a
binomial coefficient are nonnegative and nondecreasing; distributing
degrees as evenly as possible minimizes this sum. The checker instead
tests an affine supporting line at every permitted degree and uses the
edge lower bound. The arithmetic is exact.

1. Count (r)-stars at right vertices. The total number of common right
   neighbors, summed over the (N=\binom a r) left (r)-sets, is at
   least (B(b,m,r)). A bad left set (fewer than (k) common neighbors)
   contributes at most (k-1); all others at most (b). Consequently there
   are at most `D=floor((b*N-B(b,m,r))/(b-k+1))` bad sets.
2. Choose (t) *distinct* right vertices uniformly, form their common
   left neighborhood, then keep each left vertex independently with
   probability (p). Its expected size is at least
   `p*B(a,m,t)/binom(b,t)`. For (t=0) start from the entire left part.
3. A given bad (r)-set survives with probability at most
   `p^r*binom(k-1,t)/binom(b,t)`. Remove one selected vertex from each
   surviving bad set that remains. The loss is no greater than the number
   of bad sets before deletion. Some choice leaves at least the ceiling of
   `(p*B(a,m,t)-p^r*D*binom(k-1,t))/binom(b,t)` vertices.
4. Compare the resulting uniform lower bound with the requested target.
   The chosen (t,p), two binomial degree sums and bound (D) are
   included in the certificate and replayed without rerunning the search.
   The all-complete and vacuity cases have separate explicit certificates.

For (a=b=32), (m=900), (r=2), (k=4), the replay proves at least
24 left vertices with every pair sharing at least four right neighbors,
**for all graphs meeting these hypotheses**. It does not return actual
vertices of a specific input graph. In the check, (t=2,p=1),
(B(32,900,2)=12208), (D=126); the lower bound is
`ceil((12208-126*3)/496)=24`. The maximum possible uniform guarantee
is not determined by this calculation.

The search uses seven predetermined rational thinning probabilities,
(0\le t\le\min(24,k)), (2\le a\le4096), (1\le b\le4096),
(2\le r\le\min(a,16)), (1\le k\le b). The work counter measures
sample/probability candidates and integer degree checks, not tokens,
machine instructions or proof strength outside this fragment. Finite
regressions compare against independent exact enumeration of all 4,096
labelled bipartite graphs with parts 4 and 3, all 13 edge thresholds and
all 9 arity/common-neighbor parameter pairs. The universal argument is
the sampling and counting proof above, not the finite regression.

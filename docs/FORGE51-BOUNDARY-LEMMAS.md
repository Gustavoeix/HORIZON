# Boundary-lemma invention and exact partition transfer

Two scoped non-neural operations are implemented in `frontier.forge.separator_lemmas`. The search itself constructs the variable order, pointwise boundary facts and, when justified, factorizations with fewer dependencies. These are computational lemmas about a specified finite model, not independent research-level discoveries.

## Formal contract

`separator_marginal` takes a dictionary of variable cardinalities, a list of retained variables, a list of exact local tables and one mode. A table's values are in Cartesian order on its listed scope (last coordinate varies fastest). In sum-product, entries are nonnegative rational weights. In min-sum, finite entries are rational costs of either sign; JSON null means impossible. Integers and fractions such as `"2/3"` are supported; floats are rejected. The result is a whole table, one entry per retained assignment in the user's order. Each subject, factor, variable, support condition and query coordinate is bound to the certificate.

Eliminating hidden variable x collects every live factor containing x. For a boundary assignment b, its contribution T(b) is the sum over x of the collected product, or the minimum over x of the collected cost sum. Every uncollected factor is independent of x. Distributivity makes substitution of T exact inside the *original* network, even for interconnected factors. Free hidden variables contribute their cardinality in sum-product and zero in min-sum. Constant factors are not discarded.

The producer searches T for inessential coordinates and proportional rows in sum-product, or rows differing by an additive potential in min-sum. It can emit several new functions in place of a single full table. Zero/infeasible rows are handled exactly. Replay does not rerun the producer or trust its chosen representation: for every assignment of the *full uncompressed boundary*, it recomputes the eliminated quantity from old factors and verifies it equals the combination of the proposed functions. It enforces that no new factor mentions any other variable, every hidden variable is eliminated exactly once, and the final factors agree with the requested answer. Distinct valid factorizations can replay.

This is an instance of the generalized distributive law; the established mathematical basis is [Aji and McEliece, 2000](https://doi.org/10.1109/18.825794), not a new general inference theorem.

## A discovered lemma that changes solvability under a local bound

A three-variable factor F on x,a,b has the two x-slices [[0,1],[5,0]] and [[2,2],[1,9]]. Neither slice separates a from b, but eliminating x gives the exact pointwise lemma

    Σ_x F(x,a,b) = [2,6](a) × [1,3/2](b).

The solver *finds* these two functions from row normalization and replay confirms every entry. Attach a nonseparable weight table [[1,2],[3,1]] to each edge of the five-clique on a,b,c,d,e except ab. With the full two-variable table kept after eliminating x, the live graph is a five-clique. No four-variable elimination bag fits. With the synthesized factorization the edge ab disappears; exact elimination now fits and proves total weight 28,295. Full global enumeration of the 64 assignments confirms it.

With budget 100,000 and the four-variable bag bound unchanged, the search with factorization used 871 logical units including replay; the search without it abstained at the width obstruction after 134. This is a controlled capability difference under a **width** constraint, not a speedup over direct enumeration (which is an excellent control on six bits).

## Transferring an optimization proof to a polynomial statement

`partition_leading_term` takes local factors with nonnegative integer `costs` and nonnegative exact rational `weights` instead of values. The declared symbolic partition polynomial for each retained assignment b is

    Z_b(t) = Σ_{hidden assignments} (∏ w_i) t^(Σ c_i).

FORGE certifies its least exponent with nonzero coefficient *and that coefficient*. It first maps weight-zero local rows to infinite energy. Exact min-sum elimination proves the conditional minimum at each boundary. It then **synthesizes tightness indicators**: each discarded variable takes a value realizing its conditional minimum, not merely one arbitrary optimizer. For each finite full assignment, the local losses (unminimized bucket cost minus its proved minimum) are nonnegative. Their sum telescopes to the original cost minus the best boundary cost. The whole assignment attains the best cost iff every indicator is one. Weighted sum-product on the original weights times these indicators therefore returns precisely the leading coefficient. There can be no cancellation because weights are nonnegative. A zero polynomial returns exponent null and coefficient zero, never an invented minimizer. The nested certificates, support masks and arithmetic answer are checked against the original problem.

On the nine-site binary antiferromagnetic ring, equal adjacent spins cost one, unequal spins cost zero. The solver returns first term **18t**, independently of enumerating higher coefficients. An odd ring must contain at least one frustrated edge; choosing which of nine edges and one starting spin gives exactly eighteen one-defect states. The five- through ten-site controls also compare the program against full polynomial enumeration, including fixed endpoint values, zero weights and nonuniform rational weights. The odd-ring control used 1,821 work units including the two local proof replays and mask construction. It does not prove a general theorem for all rings or solve arbitrary statistical mechanics.

## Reproduce and interpret

    python -B -m examples.forge51_boundary_discovery
    python -B -m unittest discover -s tests -p 'test_separator_lemmas.py'

Use `solve(problem,budget=100000)` and `verify(problem,certificate)` from the module. Budget counts instrumented local operations, not elapsed time, tokens, input validation or arbitrary-precision arithmetic bit complexity. Source and certificate size limits are separate. A user-supplied variable order may be reused between domains, but not the original scalar answer; a newly compiled certificate is mandatory. With at most 80 variables, cardinality eight, bag arity four and 160 factors per pass, high-width problems or wide lifted mask collections stay open. Separability search tests individual coordinates against the rest, not all possible block partitions. A greedy order is not an optimal-width theorem. This is a finite tabular fragment; it does not accept unrestricted physical models or mathematical prose.

# Minimum cost of a shared proof (PRISM 1.1 / APEX)

**Contract.** A finite set of atoms, initial facts `hypotheses`, one `goal`,
and primitive *assumptions* `{id,premises,conclusion,cost}`. Each rule is a
ground Horn implication; all its premises are necessary. Multiple rules for
the same conclusion are alternatives. A fact derived once can be cited any
number of times. The objective is the sum of nonnegative integer tariffs
of the primitive firings in a proof DAG, not the sum of separate proof-tree
costs and not a measurement of host tokens. A theorem about the world requires
separately justifying the supplied primitive implications. Non-entailment
within this grammar is not negation of the goal in mathematics.

Example (JSON): `{"kind":"minimum_horn_proof","hypotheses":["H"],"goal":"T","rules":[{"id":"l","premises":["H"],"conclusion":"L","cost":2},{"id":"t","premises":["L"],"conclusion":"T","cost":3}]}`.

**Algorithm.** Backward closure removes rules that cannot affect the goal. A
hypergraph label-setting pass gives a critical-path lower bound and a feasible
forward trace. If these agree, exact optimality follows without searching
knowledge states. Otherwise, a bounded Dijkstra search uses integer bitsets for
the set of available facts. Each firing requires all premises and adds a
previously unavailable atom. Such traces suffice: with nonnegative tariffs,
redundant firings never improve the optimum. A state memo is sound because
continuations and their costs depend only on available facts. Distinct fired
rules enter the cost once even when multiple later steps reuse the same atom.
Impossible states cannot be justified by a dependency cycle alone.

**Independent checks.** `verify(problem, receipt)` checks the digest, every
primitive firing, all premises, exact costs and the requested conclusion. It
never invokes search. An optimality receipt must also have a matching lower
bound, using one of two checked arguments:

1. For nonnegative atom weights with `w(H)=0` at each assumed fact, each
   primitive must satisfy `w(head) ≤ tariff + max(w(premises))`, with
   `max(empty)=0`. Induction on the firing sequence bounds every derived
   weight by the total tariff spent so far. This lower bound need not be sharp:
   AND branches can add independent costs.
2. A potential `p(S)` over sets of available cone atoms is stored sparsely:
   listed states have value below a cutoff L; every other state has value L.
   The checker requires the initial value to be zero and gives every
   goal-containing state value L. It verifies `p(T) ≤ p(S)+c` on every
   relevant transition out of every listed state. All other transitions satisfy
   the inequality automatically. Summation along any proof gives cost ≥ L.
   Projecting a proof to the cone can only drop steps and relax premises.
   Supplying incomplete rows that break a potential inequality is rejected.

If the two bounds differ, the public route stays OPEN, without a positive
certificate; `incumbent` can be separately checked with `verify_bounds`.
An exact lower and upper match is required even for a zero-tariff result.
A refutation uses a different certificate: a model that contains all starting
facts, obeys **all** original implications and omits the goal. Search timeout
alone never implies non-entailment. Certificates bind costs, original labels,
guards (premises) and rule IDs by hashing the whole packet; replay rejects a
certificate from a modified contract.

**Limits and accounting.** Up to 256 atoms and 512 rules, nonnegative integer
cost at most 10¹² per rule. The state graph can be exponential; this is a
fragment-specific exact optimization algorithm, not universal proof compression
or unrestricted synthesis. The tariff called `work` charges one logical setup
unit per cone rule (minimum one) and at least one unit per considered outgoing
rule per expanded state. The initial structural scan, certificate construction,
and replay are not included in that work number: do not compare it with tokens,
wall time, or total CPU. State caps (8,192 finalized and at most 32,768
distinct generated states) and a 2-million-inequality replay cap give OPEN if
a bound cannot be closed. Separate counts expose expanded and generated states,
and backward-pruned rules. Predictions are not grounds to omit a possible
cheaper proof: only dependency irrelevance, duplicate/subsumed paths in an
identical state, or a certified incumbent cutoff is used here.

**Tests.** `python -B -m unittest tests.test_optproof55` includes a shared-DAG
example (primitive optimum 8; independent cheapest-premise derivations cost 9),
a missing-assumption cycle, certificate tampering, partial bounds under budget,
a 70-rule chain certified without state expansion, and 400 deterministic small
graphs compared against an independent exhaustive oracle over subsets of
primitive edges. These establish controls in this fragment, not a score for
general mathematical creativity or savings for a live host.

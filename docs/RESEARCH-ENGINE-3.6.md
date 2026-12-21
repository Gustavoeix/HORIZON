# FRONTIER 3.6 RC1 / LOGOS 1.7

This candidate continues the 3.5 research programme. A finite successful
control is evidence only for its encoded claim. The original open problem
retains its status. Neither release nor a passing regression suite establishes
superiority to the host model.

## New operations and trust boundaries

- **EXACT LP** accepts at most five variables in explicit finite rational
  boxes and additional linear inequalities. It emits a primal witness and a
  vector of nonnegative dual multipliers. Replay checks feasibility and the
  identity `Aᵀy=c` plus `cᵀx=bᵀy` with exact rationals. Infeasible-looking
  or exhausted searches without a certificate stay open. It is not an SDP
  solver and does not assert a general runtime bound.
- **HOMOLOGY TRANSFER** uses a graph cycle basis to transfer a finite simplicial
  problem to linear coordinates over F₂. Its replay concerns the submitted
  complex and queries, not integral homology or unknown spaces.
- **LLL CONSTRUCT** searches for an admissible asymmetric local lemma
  certificate for independently sampled finite Boolean-variable events and
  attempts a bounded construction. Failed search is not impossibility.
- **TOURNAMENT36** allocates work over scoped proof routes and admits a shared
  result only through replay; it does not turn stalled routes into refutations.
- **FORMAL36** distinguishes generated Lean source from an actual Lean run and
  bridges a registered finite fragment. It does not prove arbitrary semantic
  equivalence between prose and formulas.
- **PAIDEIA36** evaluates verified trajectories and policies with matched
  work budgets and a deterministic baseline. All gains or ties are local to
  the frozen evaluation exhibited. The weights of the host are not modified.

All public commands consume typed inputs. There is no network call, agent
launch, citation activation, or GitHub update implicit in these operators.
`VERIFY` means independent evidence for the exact submitted contract. It
is not an authorization transfer between checkpoints or theories.

## Criteria that still separate the candidate from the full requested goal

| Prompt family | Evidence to demand before calling it complete |
|---|---|
| Deep mathematical reasoning, insight, structural intelligence, creativity, abduction, counterfactual, analogical and higher-order reasoning, generalization, specialization | Independently reviewed new proof steps on preregistered difficult problems; compare against the matched same host without this harness. Scoped typed deductions or verified finite repairs are only controls. |
| PAIDEIA proof learning, semantics, operator extraction, full strategy induction, learning from failures, self-supervision, expert iteration, long-horizon and hierarchical RL, meta/continual learning, structural transfer, world model, counterexample learning | Source-anchored proof actions across several distinct mathematical families; failed traces rechecked; held-out families and a strong baseline at the same budget. Reporting an internal score or training replay is insufficient. |
| LOGOS lemma invention, auxiliary objects, invariants, extrema, concept and definition formation, conjecture discovery, theorem synthesis, transfer, reduction, duality, symmetry, technique invention and proof architecture | New statements must be bound to the original hypotheses and independently certified. Distinguish construction in a supplied finite instance from a new theorem or method. |
| Neural MCTS, hierarchical/bidirectional search, proof dependency graphs, dynamic research spaces, tournaments, populations, evolutionary search, branching/backtracking, information gain, bottlenecks and obstructions | A policy must be measured against A*, classical agendas and alternative strategies using matched cost and frozen decisions. Cursor/branch replay and local controls do not establish research-level improvement. |
| Methods library: extremal/probabilistic/additive combinatorics, number theory and analytic number theory, graphs, algebraic combinatorics, discrete geometry, harmonics, optimization, asymptotics, experimental mathematics | Per-method executable verified examples and explicit applicability. New local lemma and linear duality contracts extend the library; complete coverage, in particular stability/removal, analytic, Fourier/uniformity and semidefinite methods, is not claimed. |
| KOSMOS: literature retrieval, theorem/hypothesis compatibility, indexing, citations, gaps, novelty, knowledge graph and monitoring | Traceable primary records and disclosure of coverage; do not infer novelty from an empty result. An ongoing monitor requires authorization and observable source checks. No monitor was scheduled for this release. |
| Persistent state, adaptive compute, asynchronous workers, verifiable debate, audit, strategy promotion, research memory, compression and reuse, stagnation, host routing, budget, regression | Replayed states, bound budgets, independent audits and policy reversion; actual host calls need independent provider receipts. The code does not infer that a named worker, tool invocation, or elapsed time implies billable token usage. |
| Automatic formalization, semantic equivalence, proof reconstruction, Lean/Mathlib, adversarial audit, counterexamples, combining/minimizing certificates, research benchmarking, ablation, out-of-distribution and host comparison | Compile a proof tied to the exact statement, verify adverse cases, record which optional backends were actually present, and count proofs, time and tokens on the genuine paired experiment. Replaying a local certificate is not evidence of solving general research questions. |

The earlier [3.5 acceptance matrix](RESEARCH-ENGINE-3.5.md) remains applicable
to historical checkpoints. Later limitations are not removed simply by
adding a named module.

Implementation notes and controls: [topological transfer](TRANSFER36.md),
[constructive local lemma](LOCAL_LEMMA_CONSTRUCTION.md),
[search tournament](TOURNAMENT36.md), [Lean certificate export](FORMAL36.md),
[PAIDEIA experiment and guarded adaptation](PAIDEIA36.md), and
[host protocol and mathematical controls](VALIDATION36.md).

The tournament’s two-cut regression is an intentionally inconsistent
propositional sequent, proving composition and contradiction handling.
It is not a demonstration of a hard new theorem under consistent assumptions.

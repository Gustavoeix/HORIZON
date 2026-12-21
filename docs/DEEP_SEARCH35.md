# Long-horizon typed AND/OR proof search

Use `FRONTIER DEEP SEARCH` with `{"problem": {"objects": ..., "context": ..., "goal": ...}, "budget": 100}`. The problem uses ordinary MIR declarations. If the turn ends before the active graph is exhausted, pass back the returned `cursor` with the **same** problem; continuation may increase the budget. Check a finished certificate with `FRONTIER DEEP VERIFY` and the original problem.

An exact scoped sequent is one node. Different legal inference routes are OR alternatives; the necessary child sequents of an inference are AND obligations. At a shared sublemma or repeated dependency the solver stores one typed node, even when different higher-level arguments need it. Each proof edge is replayed only after all its premises close. A dead local route invalidates every dependent alternative that required it, so the scheduler can pursue a different route instead of repeatedly attempting the same branch. A cyclic dependency never proves itself.

The adaptive scheduler favors known closures and estimates information gain through shared fan-in: discharging one reusable obligation may settle several alternatives. This is a deterministic scheduling proxy, not a probabilistic theorem predictor. Every eighth expansion uses chronological order for fairness. The option `deep_policy="chronological"` uses the same graph and rules as a control. With `deep_bidirectional=true`, the solver can invoke a small, separately metered Horn implication search and embed its checked path as a leaf. The parent proof can compose deduction, nested natural induction, scoped quantifiers, and the same untrusted `search_lemmas`, `search_abduction` and `search_bridges` as mixed search.

**Trust boundary:** a certificate lists rules and exact dependency identifiers in topological order, not externally supplied premises or truth scores. The verifier starts with the original goal, reconstructs every scoped child, checks each inference, and rejects cycles, wrong roots, wrong premises or unused nodes. The discovery planner, search frontier and scheduler are not called during verification.

Limits are 768 nodes, up to 48 local alternatives per expansion, at most 24 child obligations per edge, approximately 1 MB of generated state/rule text, and a caller-provided logical work allowance. The work counter includes node expansions and metered Horn subsearch expansions, not verification or CPU time. Obligations left open by no search result, a quota, a cycle, or the tactic fragment are **not refuted**.

## Controlled examples

* In a recurrence-shaped chain with 33 propositions and verified premises, the proof closed in 64 expansions and 64 certificate nodes, with 30 shared-dependency encounters. The same derivation unfolded as a tree repeats over ten million node occurrences. This is compression of a controlled proof, not comparison with a separate solver.
* On a two-branch disjunction whose first suggestion stalls, adaptive order uses two expansions; chronological order uses three, including a documented backtrack.
* Tests also confirm scope-safe induction, the bidirectional leaf, cursor binding and tamper rejection. These are bounded engineering controls, not evidence of success on hard open conjectures.

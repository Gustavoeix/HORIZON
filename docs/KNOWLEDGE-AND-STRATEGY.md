# Knowledge, reuse, and reversible routing

`KG STORE` stores immutable, typed nodes of kind theorem, proof, definition, method, analogy or episode. Every record has a bibliographic citation and may include an explicit HTTPS reference and locator. The repository does not fetch or approve a reference merely because a user names it. A theorem or proof is indexed with verified authority only after exact replay through `VERIFY` in a clean root. Documented definitions, methods and analogies remain descriptive metadata. Relation targets must already exist, preventing dangling links. A proof-to-theorem edge requires the same exact statement.

`KG QUERY` retrieves metadata without exposing it as asserted truth. `KG REPLAY` may replay an earlier sequent as a proof of a query with identical declarations and conclusion and a superset of the original premises. The justification is ordinary context weakening. It cannot import a result under removed assumptions, change its sort or change the conclusion. The caller can recheck the evidence by repeating `KG REPLAY` with the returned node and original query. Frozen evaluation disables access to the graph.

`STRATEGY EVOLVE` mutates operator orderings, not inference rules. It removes duplicates, executes each candidate and the baseline on the same sealed cases in separate temporary roots, and requires a verified non-regression plus greater coverage or less aggregate charged work. Candidate versions are immutable. `STRATEGY ACTIVATE` requires explicit approval of a staged id; `STRATEGY ROLLBACK` restores the predecessor. `STRATEGY RUN` replays its result independently. The default evaluator permits at most ten cases and requires at least two named families. This is not automatic deployment of untrusted code or model weights.

`ADAPTIVE SESSION` checks proven knowledge first, then an exact replay receipt, then one bounded local execution. Identical exhausted local requests can be routed to a typed host handoff instead of secretly running again. Evaluation disables memory access, and the local proof is always rechecked. The handoff is data; it cannot independently start any agent or use a model API. Existing native 0/4/6 host authorization remains required.

`RL TRAIN` optionally takes `credit:"verified-intermediate"` with up to 96 moves per episode. Each positively rewarded leaf must replay as its own complete one-step sequent; it can earn credit only once per episode and does not certify the parent proof. Terminal reward requires replay of the full trajectory. Exploration adapts to the observed closure rate. The fixed terminal-only scheme remains the default for compatibility. Held-out testing rejects renamed copies of training cases and does not update the policy.

`LEMMA DISCOVER` generates conjunction projections, implication compositions and elimination candidates, ranks them and replays each admitted sequent under the original assumptions. With explicit provenance and `store_verified:true`, verified intermediate lemmas become reusable knowledge nodes. The original goal remains open until separately proved; a library candidate is not a new premise.

`CONTINUAL MISSION` stages a CPU attention snapshot against the current persistent slot. `CONTINUAL COMMIT` repeats its retention/calibration checks and compares the active parent before atomically publishing a local checkpoint, only after explicit approval. A tied rehearse/evaluate run leaves the earlier version unchanged. The first bootstrap requires its own explicit approval. `CONTINUAL ROLLBACK` changes the slot pointer, not the archived proofs; `CONTINUAL RECOMMEND` evaluates the active frozen model, with abstention.

`PLAN GRAPH` builds a typed backward DAG for conjunction, implication and
negation. Every node carries its local premises; shared identical nodes are
deduplicated. With execution enabled, it reserves three quarters of the
work budget for actual root search and prioritizes smaller unresolved leaves.
A solved leaf is not assumed and does not certify the root; the root receives
an independently replayed mixed-search certificate or remains open.

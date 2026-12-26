# Mathematical intelligence amplification in HORIZON

[MIAT monograph](https://github.com/Gustavoeix/SCALE/blob/d841cab0e9ecd1caafda7ef3077fe3884d1d161c/papers/MIAT/MIAT.pdf) · [Finite operator domains](https://github.com/Gustavoeix/SCALE/blob/d841cab0e9ecd1caafda7ef3077fe3884d1d161c/specifications/EXECUTION.md) · [Compiler and verifier](../horizon/prism/structural.py)

## Technical report

HORIZON accepts six typed SCALE contracts through RESEARCH, VERIFY and APEX. The existing Obligation representation and certificate envelope remain in use. The isolated worker calls SCALE to construct candidates. AXIOM checks the original input and the reconstructed mathematical witness without importing the SCALE solver. Existing routes, including minimum-cost Horn proofs and polynomial path sums, retain their original semantics. A multi-goal cost ceiling is a different question from a single-goal minimum. No previously checked solver was removed.

### Installation

Use a Python 3.11+ environment. Install the pinned optional dependency with the first command, or use the second from a checkout with SCALE beside HORIZON. The isolated worker needs an installed package. Setting PYTHONPATH alone is insufficient.

    python -m pip install '.[scale]'
    python -m pip install ../SCALE .

    python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-shared.json
    python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-partition.json

Use full detail for a portable proof. For a compact local receipt use APEX REPLAY. VERIFY takes the original prism packet and its certificate. A missing dependency leaves the new construction routes open. It does not prevent replay.

### Contracts and admission

|Kind|Input under prism|Certified conclusion|
|---|---|---|
|shared_horn_proof|[Example](../examples/prism-shared.json). Distinct hypotheses and goals, uniquely identified ground rules, nonnegative integer costs and max_cost. Optional proposal is a list of rule IDs. Optional max_depth is an integer from 1 to 512.|A forward derivation from these hypotheses of every goal at or below the stated rule cost. Repeated heads and reordered dependencies are rejected.|
|factor_product|[Example](../examples/prism-partition.json). Up to 32 binary positions. Each term supplies an ordered scope and normalized nonnegative integer table, with the first index in the low bit.|Finest additive partition of the sum F, individual factors and the exact sum of 2 raised to F over every subset.|
|signed_assignment|Distinct vertex names and edges [u,v,sign] with signs ±1.|A sign at each vertex realizing every edge product. A conflicting cycle leaves this positive-witness contract open.|
|tight_paths|Distinct vertex names, directed integer edges [u,v,w] and nonempty paths of zero-based edge indices.|One potential satisfies every difference constraint and is tight on every requested path. Summing inequalities bounds every competing path.|
|finite_guidance|Legal instructions by world, prices by instruction and tests mapping names to [cost, observation by world]. Up to twelve worlds and twelve tests.|A legal decision tree and exact worst prices by delivered instruction. Replay partitions each cell by its actual test, checks all leaves and recomputes prices. It does not certify global optimality.|
|nuisance_completion|Integer candidate, measurement rows, target and nuisance basis rows. Ambient dimension at most sixteen.|A rational vector with those measurements in the original affine coset. VECTOR uses SymPy to check measurements, rank and invertibility independently. No further property of the vector follows without a transfer proof.|

### How PRISM selects a proof

PRISM first attempts an affordable proposal, then falls back to closure on all original rules. It traces only necessary events backwards. A valid proof within both caps ends the search. The shared example replaces two four-unit proofs with a three-unit lemma and two one-unit consequences. Its price is five and its primitive depth is two. A deadline of one rules out that sharing.

If a cap fails, small untimed instances can use the original P2 antichain. Explicit deadlines, four or more goals or more than 48 rules select the bounded planner. It removes irrelevant producers, recognizes nested alternatives by their supports, and handles arbitrary two-level overlaps by a maximum-closure cut. For other acyclic cones it shares continuations with identical pending maxima. At most 4096 live vectors are admitted. Untimed packets of at most 48 rules reserve a second opportunity for P2 when this path fails.

For a nested prefix with m nonseed goals the ledger can give **complete_P2_join_floor**. The old exhaustive final join must consider N = 2^m pairwise incomparable event sets and pays at least N + N(N−1)/2 logical ticks. This compares with completing that specific join, even if the actual allowance would interrupt it. The lower bound does not price a competing cut solver. Planning metadata is separate from the proof.

When a deadline is supplied, long unary chains can be grouped using balanced binary transitivity. AXIOM checks every event, its dependencies, exact price and primitive goal depth, then checks the groups, their endpoints and the balanced height. Reducing height never relaxes max_depth. There is no claim of less sequential neural work.

### Synthesizing an operator

For explicit tables, SCALE builds a strict interaction forest while checking diminishing returns. AXIOM independently verifies local inequalities, strict links with their contexts, complete block coverage, zero partition gap, each restricted sum and their product. The example has overlapping scopes but separates into masks 3 and 12. Its two factors are 7 and 11. No list of solutions is supplied. Terms have arity at most eight, with up to 128 terms, n plus the sum of table maxima at most 255, and block size at most sixteen. A connected sparse instance can favor variable elimination over subset enumeration. Unsupported sizes remain open.

For explicit in-process reuse, `horizon.atlas.PartitionSeries(budget).advance(problem)` returns the usual verified result. Keep the same series for later packets. Only append terms on the same universe. SCALE imports the last published forest, checks the new squares and recomputes numerical factors. Full independent verification still includes old terms. Publication recomputes the construction under the residual cap. A failed publication leaves the prior snapshot intact, even when the current answer verified. The per-request ledger records publication separately. Retained evidence is capped at one MiB. The series is local, opt-in and ephemeral. Start a fresh series for incompatible updates.

### One proposed resolution

The Python-only `horizon.prism.resolve_once(problem, propose, budget=B, host_work=W, token_cap=T)` accepts a trusted bounded host for a shared proof without a supplied proposal. LENS projects the backward cone onto original rule IDs, premises, goals and caps. The callback takes (view, T) and returns (IDs, token count). The host must enforce the prepaid work and token ceilings including input. PRISM issues at most one call, charges W even on failure and records unknown token usage as null. It skips the attempt if it cannot reserve closure and replay. Failure can lead to abstention. The callback never enters a wire packet. The CLI makes no model calls.

LENS provides next_observation for a replayed finite tree and a history of [test, observation] pairs. It reports the next authorized test or instruction and prices. Observation authenticity is an external condition. No search service is contacted. ATLAS remains disabled by default. Its transfer_plan helper verifies a source and matches every event definition before returning a proposal for a new target. The new hypotheses are checked again. SCALE's in-memory library can also link P1 rule fragments under fresh facts, publish replayed maps and invalidate dependent entries. The integration does not automatically install learned rules into mission storage.

### Evidence and resources

- **A1.** Certificates bind to the full original packet digest. The caller must keep the original statement when replaying. Changing a goal, coefficient or assumption invalidates the binding.
- **A2.** Legal observation partitions constrain guidance. Proposals have no truth authority. PRISM consumes already typed inputs. External model generation is outside these deterministic calls and must be added to any end-to-end comparison.
- **A3.** Each successful composition yields an original-domain witness. Missing goals, inconsistent premises for a requested positive witness, failed guards and exhausted resources leave the request open. A rejected candidate proves no universal negative.
- **A4.** Construction spends logical work for admission, operator ticks, reconstruction and replay. A pass charges a base unit, 64-byte input blocks and rule or edge counts. Horn passes also charge premise incidences. Linear completion adds a cubic dimension charge. Products charge positions and table entries, then individual square checks and subset evaluations weighted by local arity. The replay allowance is protected from optional attempts. Explicit replay work is a breakdown of successful construction work. Do not add it twice. Subsequent replay is separate. The ledger reports operator deltas, retained evidence payload bytes and local elapsed nanoseconds. These deterministic routes issue zero model calls. Existing PULSE worker timeouts and Linux address-space limits remain separate from the logical cap. Direct Python calls lack process isolation. Evidence bytes exclude interpreter memory, snapshots, temporary matrices and antichains. A timeout may terminate before a detailed ledger is returned. Account separately for host retrieval, persistence, model work and observation acquisition.

### Result register

E denotes an exact bounded construction, C a conclusion conditional on external premises, A an analytical result and O an unresolved capability. IDs refer to the global register in the paper.

|MIAT|Status and implementation|Boundary|
|---|---|---|
|1, 14|E for Cmp2 finite support, C for separation|A supplied prior and control list do not prove coverage of every allowed router, external solver or mixed policy. No global frontier claim.|
|2, 3|E for fibers and uniform_hinge|Finite binary masses and uniform posterior threshold loss only. No token interpretation.|
|4, 15|E for G1, A for asymptotic rates and G2|Explicit observation cells and worst-price vectors. No free privileged code, joint block optimizer or priced switching compiler.|
|5, 6|C for T1 and T2 permutation proposals|No response-law certificate, suffix guarantee or verified balanced-output parser. No automatic prompt steering.|
|7|C, T3 withheld|No calibrated posterior alignment or symmetric nuisance law at the interface.|
|8, 9|E for inspection and T4 order under the given laws, A for adaptive sign pricing|Unique-hit and miss-only assumptions are not inferred from ordinary proof search. No adaptive sign inventory engine.|
|10|E for P1 and P2|Immutable compatible rule events. Acyclic cone required by P2. Antichains can grow exponentially.|
|11|E for Cmp1|Scalar affine lower bounds with prefix capacity truncation. Common events and conditioning require caller evidence.|
|12, 13|A for construction profiles, E for layout and R1|Finite ordered maps only. Rebuilding the initial product costs work. No unlimited recursive improvement.|
|16, 17|A|Asymptotic density and curvature estimates lack general finite token-price bounds.|
|18|E for envelope|Exact rational supporting-line transcript with free affine completion. No general optimality oracle.|
|19|C for S3|One causal query at a time. Full recovery at rank deficit requires legal exhaustion and unrestricted parameters.|
|20|E for S2|Finite rational unary and bilinear systems with full kernel-pair checks. Refusal does not disprove an invariant.|
|21|E for S4|Only the declared affine coset and measurements transfer.|
|22|E for P3|Supplied paths and one common potential.|
|23|E for P5 and separate P4 clique masks|Signed constraints and cyclic clique exclusions have separate domains. No unrestricted graph theorem.|
|24|A|A mean improvement under a hidden-prefix promise is weaker than sure identification.|
|25|E for P2_depth and balance|The price and primitive deadline are replayed. The full signature count is analytical. No universal frontier-width or optimal-order bound.|
|26|E for prefix recognition and maximum closure|Shared independent prerequisites and two alternatives per goal. The verified claim is feasibility, without a separate dual optimum certificate.|
|27|C for the exact oracle, E for separate and factor_product|The promised value oracle is Python-only in SCALE. Explicit arrays admit discovery during validation. Checked extensions save old construction scans but pay for replay and publication.|
|28|A|A separation under restricted persistence. No separation against policies permitted the same memory.|
|Section 7|E for S1|Full finite deterministic transitions with costs and observables exposed.|
|Open problems|O|Affordable transformer certification, private-state block planning, higher-order transfer and richer failure feedback remain unresolved.|

### Verification and limitations

From the respective repositories with the optional dependency installed, run the following checks.

    python -B -m unittest discover -s tests
    # HORIZON only
    python -B -m frontier.manifest
    python -B -m horizon.harness 'HORIZON CHECK'

The focused contracts in tests/test_miat.py exercise the isolated worker, changed premises, deadline and height mutations, disclosure of failed call charges, and rejection of stale partitions. SCALE tests compare the finite planner with independent event subsets and the factor product with a direct sum. No pretrained-model evaluation, general net speedup or equivalence to multiple instances follows from these checks.

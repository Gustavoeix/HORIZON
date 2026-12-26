# Mathematical intelligence amplification in HORIZON

[MIAT monograph](https://github.com/Gustavoeix/SCALE/blob/b05c08b0e2011af386db4a3f6b0a9f9acc967853/papers/MIAT/MIAT.pdf) · [Finite operator domains](https://github.com/Gustavoeix/SCALE/blob/b05c08b0e2011af386db4a3f6b0a9f9acc967853/specifications/EXECUTION.md) · [Compiler and verifier](../horizon/prism/structural.py)

## Technical report

HORIZON accepts five additional typed contracts through RESEARCH, VERIFY and APEX. The existing Obligation representation and certificate envelope remain in use. The isolated worker calls SCALE to construct candidates. AXIOM checks the original input and the reconstructed mathematical witness without importing the SCALE solver. Existing routes, including minimum-cost Horn proofs and polynomial path sums, retain their original semantics. A multi-goal cost ceiling is a different question from a single-goal minimum. No previously checked solver was removed.

### Installation

Use a Python 3.11+ environment. Install the pinned optional dependency with the first command, or use the second from a checkout with SCALE beside HORIZON. The isolated worker needs an installed package. Setting PYTHONPATH alone is insufficient.

    python -m pip install '.[scale]'
    python -m pip install ../SCALE .

    python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-shared.json

Use full detail for a portable proof. For a compact local receipt use APEX REPLAY. VERIFY takes the original prism packet and its certificate. A missing dependency leaves the new construction routes open. It does not prevent replay.

### Contracts and admission

|Kind|Input under prism|Certified conclusion|
|---|---|---|
|shared_horn_proof|[Example](../examples/prism-shared.json). Distinct hypotheses and goals, uniquely identified ground rules, nonnegative integer costs and max_cost. Optional proposal is a list of rule IDs.|A forward derivation from these hypotheses of every goal at or below the stated rule cost. Repeated heads and reordered dependencies are rejected.|
|signed_assignment|Distinct vertex names and edges [u,v,sign] with signs ±1.|A sign at each vertex realizing every edge product. A conflicting cycle leaves this positive-witness contract open.|
|tight_paths|Distinct vertex names, directed integer edges [u,v,w] and nonempty paths of zero-based edge indices.|One potential satisfies every difference constraint and is tight on every requested path. Summing inequalities bounds every competing path.|
|finite_guidance|Legal instructions by world, prices by instruction and tests mapping names to [cost, observation by world]. Up to twelve worlds and twelve tests.|A legal decision tree and exact worst prices by delivered instruction. Replay partitions each cell by its actual test, checks all leaves and recomputes prices. It does not certify global optimality.|
|nuisance_completion|Integer candidate, measurement rows, target and nuisance basis rows. Ambient dimension at most sixteen.|A rational vector with those measurements in the original affine coset. VECTOR uses SymPy to check measurements, rank and invertibility independently. No further property of the vector follows without a transfer proof.|

The compiler first tries an affordable Horn proposal as an untrusted restriction with fallback reserved. A model or user can supply it without changing the premises. A failed restriction triggers ordinary closure. The compiler eliminates unused dependencies by tracing the goals backward. Only a proof over the rule-cost ceiling can trigger antichain planning, limited to 48 rules and the remaining work budget. It reconstructs selected events by forward closure. The [example](../examples/prism-shared.json) replaces two separate four-unit proofs with one three-unit lemma and two one-unit consequences. Five is a witness price, not a runtime measurement or a general optimality claim.

LENS provides next_observation for a replayed finite tree and a history of [test, observation] pairs. It reports the next authorized test or instruction and prices. Observation authenticity is an external condition. No search service is contacted. ATLAS remains disabled by default. Its transfer_plan helper verifies a source and matches every event definition before returning a proposal for a new target. The new hypotheses are checked again. SCALE's in-memory library can also link P1 rule fragments under fresh facts, publish replayed maps and invalidate dependent entries. The integration does not automatically install learned rules into mission storage.

### Evidence and resources

- **A1.** Certificates bind to the full original packet digest. The caller must keep the original statement when replaying. Changing a goal, coefficient or assumption invalidates the binding.
- **A2.** Legal observation partitions constrain guidance. Proposals have no truth authority. PRISM consumes already typed inputs. External model generation is outside these deterministic calls and must be added to any end-to-end comparison.
- **A3.** Each successful composition yields an original-domain witness. Missing goals, inconsistent premises for a requested positive witness, failed guards and exhausted resources leave the request open. A rejected candidate proves no universal negative.
- **A4.** Construction spends logical work for admission, operator ticks, reconstruction and replay. A pass costs one plus the number of rules or edges and one unit per full 64 input bytes, with an additional cubic dimension charge for linear completion. Explicit replay work is a breakdown of successful construction work. Do not add it twice. Subsequent replay is separate. The ledger reports operator deltas, retained evidence payload bytes and local elapsed nanoseconds. These deterministic routes issue zero model calls. Existing PULSE worker timeouts and Linux address-space limits remain separate from the logical cap. Direct Python calls lack process isolation. Evidence bytes exclude interpreter memory, snapshots, temporary matrices and antichains. A timeout may terminate before a detailed ledger is returned. Account separately for host retrieval, persistence, model work and observation acquisition.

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
|Section 7|E for S1|Full finite deterministic transitions with costs and observables exposed.|
|Open problems|O|Affordable transformer certification, private-state block planning, higher-order transfer and richer failure feedback remain unresolved.|

### Verification and limitations

The targeted checks use seven SCALE test methods and 31 HORIZON test methods, including public worker replay, certificate mutations, stale assumptions, limited budgets, Horn regression, independent existing proof readers and existing APEX behavior. Run from the respective repositories with SCALE installed.

    python -B -m unittest discover -s tests -p test_operators.py
    python -B -m unittest tests.test_miat tests.test_optproof55 tests.test_forge_independent_proof tests.test_horizon.PathSum.test_cli tests.test_mra55_cost

These are implementation checks. No model evaluation or full regression campaign was conducted. The constructions do not establish a change in pretrained-model competence, a net speedup or equivalence to multiple model instances.

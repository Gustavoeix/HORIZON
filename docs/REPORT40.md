# FRONTIER 4.0.0-rc.1 • implementation and scientific report

**Decision** — Release candidate. LOGOS 2.0 and EPISTEME 1.0 support an independently replayable theory of translation graphs. The strongest evidence is a [restricted theorem with sharp bound 16](RESEARCH40.md). No matched host advantage, general solution of #64 or priority claim follows.

## Audit and design

The starting point was 52c60865313d992ce8b079772c6e752b9611a393, 994 tracked files. The static inventory covers 97 live Python modules and 840 top-level functions or classes. See [before](baseline40.json) and [after](dependencies.json). These are local import and symbol maps, not execution coverage. Historical source trees were preserved. Manual inspection concentrated on the active dispatch, trust boundaries, artifacts and relevant algorithms.

3.7 already had finite graph witnesses, exact method replays, typed literature screening, several overlapping policy and synthesis routes and private checkpoint storage. Its power-cycle checker required a concrete graph of at most 60 vertices. Unrolling every order would never prove a family theorem. The new code uses that checker for finite consequences, retains KOSMOS cards, PAIDEIA's existing tanh network and the transactional store, and adds a separate arithmetic proof checker. Historical source grounding previously lacked record-level joins. A new offline path reconstructs them. No fallback model, model API, subagent, corpus retraining campaign or change to the old proof kernel was needed.

[Architecture and data flow](../ARCHITECTURE.md) · [corpus audit](recovery40.json) · [research dossier](RESEARCH40.md) · [portable certificate and learned library](../knowledge/translation40.json) · [obstruction and reuse data](obstruction40.json).

## Activation and migration

Use Python 3.11+ with the project's SymPy dependency from the checkout. Keep the old private root backed up. No destructive conversion or automatic learning is performed. Old mission refs retain their meaning. New references live under theory/, heldout/ and episteme/v1. Use separate private roots for evaluations. Existing checkpoints do not become mathematical evidence on upgrade.

    python -B -m frontier.harness 'FRONTIER CHECK'
    python -B -m frontier.harness 'FRONTIER THEORY' '{"mission":"translation","lengths":[4,8,16],"steps":100}'
    python -B -m frontier.harness 'FRONTIER LIBRARY'

Repeat the exact mission and settings to resume. Use full=true for the proof map, contexts and observed samples. For a single blocked branch raise cap or hand the remaining relation to the host. Changing lengths, guidance, reuse or mission starts another head. The first checkpoint pins a library version. Default reuse is enabled and neural guidance is off. A fresh root starts empty. To inspect the published evidence without writing to learning memory use the following.

    python -B - <<'PY'
    import json
    from frontier.harness import invoke
    cert=json.load(open("knowledge/translation40.json"))["certificate"]
    print(invoke("CHECK THEORY",cert))
    print(invoke("SPECIALIZE THEORY",dict(cert,order=19,shifts=[0,1,8])))
    PY

Only after reviewing an independently replayed development checkpoint, pass its exact hash in the checkpoint field to ADMIT THEORY. This checks the proof again, merges its guarded programs and updates guidance. LIBRARY returns a version digest. RESTORE THEORY takes an ancestor version. Immutable blobs remain in SQLite. Discard a proposed strategy by leaving it unadmitted or roll back its version. No individual program retirement API. Do not copy receipt IDs between stores. Use evaluation=true in a separate root to prevent promotion. Publication of a certificate does not install a policy.

## Capability and contract matrix

| Interface | Mathematical contract and evidence | Limits |
|---|---|---|
| THEORY / CHECK THEORY | Three distinct translations in an abelian group. Sorted unique even lengths 4–20. Prove the disjunction by a finite tree of collision cases. Exact independent integer-lattice replay. | Noncommuting words unsupported. Search exhaustion is open. No induced-cycle guarantee. |
| EPISTEME | Alternating walks with typed shift leaves, displacement and pairwise exclusion guards. Shared-hole first-order anti-unification, relabeling, even-cut crossover, mutation and bounded instantiation. | No general higher-order synthesis. Schemas are candidates. Every use recomputes the full contract. |
| LOGOS / PAIDEIA | Prefer shorter cycles then fewer unresolved collision classes. Greedy hitting sets induce candidate conjunctive guards from negative quotient examples. Optional neural tie-breaking predicts local compatibility from word features. | Sample guards can overfit and cannot eliminate proof branches. Neither rule scores nor network outputs certify claims. |
| ACTION | Two permutations on 3–100000 points commute and are pointwise distinct from each other and identity. Use their orbit to specialize the proof and check all cycle edges. | No general permutation-group inference. |
| SPECIALIZE THEORY | Three shifts distinct modulo order 3–30 and a replayed power-cycle proof. Build the graph and run the pre-existing simple-cycle verifier. | Bounded witness route. |
| DRC | Left neighborhoods in a finite bipartite graph. Choose right vertices with replacement by conditional expectations. Remove one vertex per surviving bad r-set and check every remaining r-set. | Up to 256 vertices per side and bounded combination cost. Empty witness possible for weak data. |
| GRID | Sparse integer polynomial of total degree at most the sum of axis sizes minus the number of axes. Reconstruct its top grid coefficient by exact Lagrange interpolation and return a nonzero point when found. | Distinct integer coordinates per axis, at most ten axes. A zero coefficient alone is inconclusive. |
| U2 | Integer function on a cyclic group of order at most 256. Exact fourth power of normalized U² from squared autocorrelation and convolution. For nonempty indicators construct popular differences. | Dense quadratic computation. No general inverse theorem. |

For DRC the potential after restricting to U, with k draws left, is the sum of left degrees raised to k minus the sum of common-neighborhood sizes raised to k over bad r-subsets of U. Dividing by right order to power k gives conditional expectation. Each greedy choice attains at least the average. At k zero the potential is the remaining size minus the number of bad sets. For U2, if E is energy and m is set size, differences of multiplicity below E/(2m²) account for at most E/2 by the first moment. Each remaining difference contributes at most m². Thus at least E/(2m²) are popular.

Example payloads for the new synchronous commands follow.

    DRC {"neighbors":[[0,1],[0,2],[0,1,2]],"right":3,"arity":2,"minimum":2,"draws":2}
    GRID {"axes":[[1,3],[0,1]],"terms":[[2,[1,1]],[-1,[0,0]]]}
    U2 {"values":[1,0,1,0]}

THEORY defaults to 64 nodes per call and 30000 DFS expansions per node. It stops after at most 500 node visits per call, with cap at most 200000 per node. Expansion counts exclude library generation, ranking and replay. Branch facts and failed attempts are persisted. The controller defers exhausted branches and returns explicit obligations. This is a bounded theory builder. General metacognition, automatic selection across all existing solvers, arbitrary theory interpretation, comprehensive discipline coverage and autonomous literature surveillance remain unsupported. See [retained methods](METHODS-AND-GROUNDING-3.7.md) for earlier scopes.

## Historical evidence

The immutable input is the 756-paper checkpoint and manifest, with the local Git tree inventory for openai/math revision 25d68c071b4859f800ddbe07a3d51f37830104d2. The [link index](../knowledge/source40.links.gz) stores paper, normalized trace digest, path, Git blob, kind, normalized-stream offset, length and body digest. Coordinates are character offsets after legacy preprocessing, not original byte positions. Multiple identical spans can share a digest. A match identifies a compatible source, not necessarily the unique original occurrence. The offline inventory was trusted locally and its digest recorded.

    python -B -m frontier.recover40 /path/to/source /path/to/git-ls-tree.txt /private/cache.sqlite

Use a clean source snapshot and the output of git ls-tree -r at the revision. Raw bodies, syntactic binders, Lean statement prefixes and reference candidates remain local. Checkpoints are per file. Cache keys include parser identity and expected source blob. Missing or altered material requires investigation. The 483 paragraph records use a separate normalization path. The method does not elaborate Lean, resolve macros or infer proof correctness from references.

| Historical evidence tier | Count |
|---|---:|
| Structural records matched | 24,749 of 24,749 |
| Papers / distinct matched files | 756 / 5,123 |
| Records with syntactic references | 19,242 |
| Paragraphs in M376 and M499 | 483 |
| Newly semantically grounded full historical proofs | 0 |
| Independently verified historical proofs | 0 |
| Historical admissions to EPISTEME / PAIDEIA | 0 / 0 |
| Historical executable extractions / verified generalizations / demonstrated transfers | 0 / 0 / 0 |

The prior two reviewed sources and their finite replays remain separate. The new translation programs came from proof search. No part of that result is attributed to training on the manuscripts.

## Scientific validation and performance

Python 3.12.14, SymPy 1.14.0. Run python -B -m unittest discover -s tests -v. Of 416 tests, 403 passed, 13 skipped and none failed. Skips concern optional external executables, Lean/Mathlib and CPU PyTorch. These tests include damaged certificates, held-out receipts, typed anti-unification, resume, rollback, transfer and exact methods. They do not measure mathematical intelligence.

The development mission synthesized 45 nodes with 15 word cases and 30 contradictions. Admission produced 12 distinct guarded words, nine candidate schemas and 293 local guard examples for the neural update. The 4,060 normalized triples through cyclic order 30 produced 872 witnesses of length 4, 668 of length 8 and 2,520 of length 16. Counts describe the first selected witness, not minimum cycle statistics.

| Same theorem, repeated after admission | DFS expansions | Proof nodes | Nodes reusing a word |
|---|---:|---:|---:|
| Empty library, symbolic | 4,685 | 45 | 3 |
| Prior library, symbolic | 942 | 49 | 13 |
| Prior library, neural ranking | 942 | 43 | 14 |

A cold run can reuse words within the mission. This diagnostic deliberately repeats the same theorem. It cannot estimate generalization, total work avoided or comparative host performance. Neural guidance saved no further DFS expansions. The cold proof search took about 0.20 seconds in one local run, excluding specialization. Timing is descriptive. No token telemetry was available. Development used host reasoning. Local algorithms made no additional model calls.

Application, composition, a checked group-action interpretation and synthesis of useful intermediate case lemmas have concrete examples here. No broad capability level or unseen theory-creation claim is assigned. Independent matched host sessions with pinned reasoning settings and measured equal budgets were unavailable. No host campaign was launched. No Astra configuration or agents were used. The controlled comparison and component-wide ablations remain unevaluated. No effect size or confidence interval is estimable. The targets of halving host tokens and solution time, cutting redundant exploration by 70 percent and doubling success remain unestablished. Reuse is demonstrated only within this case study. These gaps block a stable release.

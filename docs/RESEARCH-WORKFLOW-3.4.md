# FRONTIER 3.4 / LOGOS 1.5: research workflow candidate

Base: FRONTIER 3.3 commit `53216e83501d7579bd47397b688a0985e1dabdde`.
This version adds executable scoped investigation tools and records what does **not** generalize. It does not claim an open conjecture solution, autonomous human-level mathematical creativity, or a trained reproduction of a mathematician's reasoning.

## Data and admissibility

The archived checkpoint was actually recovered from `legacy/checkpoints/756.json.gz`, and its compressed SHA-256 matches the published receipt. `manifest-756.json` has 756 manuscript IDs across 381 families; all IDs appear in the **24,749** structural rows (21,196 TeX; 3,553 Lean). There are 24,731 distinct hashed references. Each row carries a manuscript ID, a structural reference, a language, and action labels—not a standalone theorem/proof with its operative hypotheses. Only 200 manuscript records declare an explicit area. The semantic summary records 4,051 grounded projections and 20,698 pending; these numbers are not counts of audited proof steps. The exact tag name “NOUS 1.7” could not be verified from the archived references.

The corpus inspector emits aggregate metadata and selected benign, source-reviewed locators, not raw scripts or learned weights. Historical rows admitted as proofs: **0**. Two independently reviewed **manuscript-level annotations** were admitted to a separate supervised fit; there is no proved match from either annotation to an individual NOUS trace:

1. **M432, root-components:** oriented-tree outdegree counting turns a graph premise into `q - a = q - 1`. Here `q >= 1` and `a <= q` imply one root by the checked arithmetic core. [Author source and lemma](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/Paired-states-and-Hamiltonian-cycles-in-cubic-bipartite-planar-graphs-September-24-2026/build/paper.tex#L598-L614).
2. **M336, Markov gluing:** local consistency on separators plus running intersection allows a global joint law for a tree of bags. The implemented binary rational fragment rebuilds the conditional/product construction and independently checks every marginal and zero-mass overlap. [Author source and lemma](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/L1-Embeddings-of-Graphs-of-Bounded-Treewidth-September-23-2026/build/02-cut-laws.tex#L103-L166).

The source passage identifies the visible role of the step, not the author's thoughts. There is no reviewed holdout for these two manuscript annotations and no accuracy estimate for the source-only fit.

## Executable investigation components

| Aim | What is implemented and checked | Boundary |
|---|---|---|
| Semantic mathematical learning | Provenance-bound typed mechanism routing, exact witness replay, a manuscript-annotation-only fit, and separately frozen synthetic family splits. | Adequate individual historical traces remain unverified; no learned proof-strategy gain on research problems. |
| Backward/forward reformulation and structural decomposition | Matching ↔ Hall obstruction / residual-flow investigation, tight-block decomposition and replay of the lifted witness. Tournament: Hall enumeration, augmenting paths, residual flow and exact decomposition. | Equivalence is for the submitted finite graph, not arbitrary natural-language reformulation. |
| Construction and deep obstructions | Finite polyomino tilings; inferred modular invariants, Hall cuts, exhaustive branch certificates, and proof reuse on a structurally sealed subboard. | No claim of a new research theorem; a bound or timeout is not a refutation. |
| Cross-domain insight | Incidence pair-uniqueness gives disjoint length-three paths and a verified bound with overlapping deletions; tree-separator probability gluing mechanically transfers a documented proof mechanism. | The incidence template is supplied and verified, not assumed extremal. No bound for all graphs just above an unknown extremal threshold. |
| Literature intelligence | Pinned claims with quantifiers, structural scope and explicit coverage/mismatch; current reports separated from locally replayed certificates. | A cited result is not imported as a premise; no global novelty claim. |
| Stateful research | Version-bound, immutable checkpoints, explicit budgets, extension from an observed obstruction, branching, and replay of scoped certificates. | No daemon; no manufactured agents; an open global question never changes status just because a local case passed. |

## Literature and exact controls

**Erdős–Gyárfás #64.** The main statement asks for a power-of-two cycle in every nonempty finite simple graph of minimum degree at least three. The local study is *not* a new range: two independent enumerators exclude C4-free examples with minimum degree three at orders 4 through 9, and the Petersen graph has a replayed 8-cycle. There are far stronger reported finite controls (see [Ducoffe–Dumitru](https://arxiv.org/abs/2609.28594)) and restricted-class results (for example, [Hu–Shen on P10-free graphs](https://www.sciencedirect.com/science/article/pii/S0012365X24003066)). No local certificate addresses arbitrary order.

An independent counting check explains the small bound. In a C4-free graph, the subgraph on (N(v)) is a matching, and two-step destinations outside (N(v)\cup\{v\}) cannot be repeated. If there are (t) neighbor edges, minimum degree three gives (n\ge 1+3d(v)-2t\ge1+3d(v)-2\lfloor d(v)/2\rfloor). For order 8 this forces cubic vertices in disjoint triangles, impossible. At order 9 a degree-four vertex forces four distinct outside neighbors, each with at most one neighbor in (N(v)). They induce minimum degree two on four vertices, hence a four-cycle. Without a degree-four vertex the graph is cubic on nine vertices, contradicting parity. This check is an explanatory reduction, not an improvement on the literature.

**Erdős–Simonovits #60.** [He–Ma–Yang](https://doi.org/10.1016/j.jctb.2021.01.007) gives a strong restricted-parameter result. A [versioned preprint by Howe, Huffman, Kohlmeyer and Kruer](https://hexagonmath.org/pdf/2611.00751v1) claims an asymptotic refutation on a specific sequence at the actual extremal threshold. Its correctness was not audited here. Do not use this as an uncontaminated unsolved benchmark or mark it resolved from the reference alone. The Fano-plane incidence control merely improves a local edit guarantee from two to three C4s for the supplied family, reproduced by independent enumeration.

**Learning ablation.** On 28 synthetic finite cases from reserved families, learned first-action selection certified 24, versus 16 under the one-action fixed heuristic. The exact fixed portfolio certified all 28 with more charged work (602 rather than 442). Cold and warm learned arms were tied. This is a finite tactic-selection tradeoff, not a breakthrough, speedup for a serious theorem, or benchmark against Astra. Charged units are not tokens or wall time.

## How to replay

Apply the patch to the pinned 3.3 commit, run `FRONTIER CHECK` and `python -B -m unittest discover -s tests -v`. See module docs for exact contracts and budgets. A dossier can be started with `RESEARCH START`, advanced by `RESEARCH STEP`, forked by `RESEARCH BRANCH`, extended by `RESEARCH EXTEND` with explicit evidence links, and independently checked with `RESEARCH REPLAY`. The included `examples/continue_erdos64_mission.py` exercises this through the public harness. Local worker results never trigger a GitHub publish.

## Clean replay

The patch was applied in a fresh checkout of the pinned 3.3 base. The suite
ran 280 tests: 278 passed and two optional historical-backend checks were
skipped (no configured Mathlib or freshly installed native optional
executables in this environment). CPU PyTorch and Lean 4.35.0 were available.
The source-annotation arithmetic core was checked independently by Lean
with only standard axioms. These counts measure this candidate, not research
competitiveness.

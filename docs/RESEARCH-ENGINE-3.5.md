# FRONTIER 3.5 RC1 / LOGOS 1.6: research engine

This is a candidate, not a claim of general mathematical research ability. The
unit of evidence is an exact statement or finite contract, its hypotheses, and
a replayable proof or obstruction. An open research question in a mission
remains open even if every scoped experiment below it is certified.

## What to run

```sh
python -m frontier.harness CHECK
python -m unittest discover -s tests -v
python -m frontier.harness "PREMISE AUDIT" '{"premise_spec":{"facts":["a","b","extra"],"rules":[{"if":["a","b"],"then":"p"}],"goal":"p"}}'
python -m frontier.harness "DEEP SEARCH" '{"problem":{"objects":{"p":"Bool","q":"Bool"},"context":["q"],"goal":["or","p","q"]},"budget":32}'
```

- **DEEP SEARCH / DEEP VERIFY** take a typed MORPHE problem. Search expands
  an AND/OR proof graph, shares exact repeated subgoals, and can resume from a
  bounded cursor. Replay rebuilds trusted root contexts and checks inference
  steps. Search failure or suspension is not a disproof.
- **MATHEMATICAL METHODS / VERIFY** certify finite group-action orbit counts
  (Burnside with weighted quotient graphs), or a weighted second-moment cover.
  Recheck on the original objects; a permutation failing to preserve the graph
  is not accepted as a symmetry. Positive-support and quota details are explicit.
- **WEIGHTED CUT / VERIFY** derandomize the elementary half-total-weight
  max-cut bound by fixing vertices with non-decreasing conditional expectation;
  an independent summation verifies the produced bipartition, not optimality.
- **DISCOVERY LAB / DISCOVERY REPAIR** build and compose boundary profiles for
  Hamiltonian-cycle counts in a bounded graph separator model. Degrees alone lose
  information: which two boundary ports a path connects matters. For a submitted
  separator, a replayable zero count states an obstruction, and a certified
  one-edge repair can prove minimum repair size one. A failed bounded repair
  search makes no claim about the remaining candidates. **INFER SEPARATOR**
  can start from graph edges alone, proposing bounded separator subsets and
  finding a feasible component packing. Its independent replay checks the
  graph was not changed before replaying the count.
- **PREMISE AUDIT / VERIFY** minimize hypotheses by inclusion in positive
  ground Horn theories. The certificate gives a proof under the retained facts
  and an explicit countermodel for removing each one, using the same rules.
  This does not minimize cardinality or check arbitrary natural-language claims.
- **KOSMOS RESEARCH** retrieves typed, scoped results from admitted sources.
  It matches and records premises, does not install results as axioms, and does
  not claim an exhaustive novelty check or start monitoring from JSON input.
- **PAIDEIA TRACE / PAIDEIA TRACE REPLAY / RESEARCH LEARN / RESEARCH EVAL**
  expose a long-horizon pilot with replay-admitted trajectories. The research
  learner is distinct from the host model. Verified finite failures and
  work-budget exhaustion are distinct outcomes. Evaluation must be family-held-out.

The `RESEARCH START/STEP/REPLAY` entry point also accepts
`methods35`, `discovery35`, `premise35` and `weighted_cut35` tasks. Each one rechecks its
certificate through the public verifier. Existing 3.4 storage is untouched;
checkpoints bound to the old verifier digest are not silently resumed as 3.5
proofs. Use the matching old verifier or explicitly revalidate their scoped
evidence before reuse.

## Acceptance matrix

| Requested capability | Delivered evidence | Still not established |
|---|---|---|
| Advanced reasoning and discovery, abstraction, abduction, counterfactuals, higher order, generalization and specialization | Shared scoped proof DAG, Horn premise countermodels, separator-derived auxiliary objects and bounded repairs; earlier typed induction, representation and transfer retained | General higher-order discovery, unrestricted novelty, and generalization across arbitrary mathematical domains |
| PAIDEIA semantic learning, proof strategies, failure/counterexamples, self-supervised, expert iteration, hierarchical/long-horizon RL, meta and continual learning, structural transfer, mathematical world model | Bounded trajectory admission, tactical feedback and equal-budget local comparison; earlier optional neural and continual controls retained | Research-level semantic learning or world modeling, reliable long-horizon RL and transfer to unknown conjecture families; no new training over the legacy corpus |
| LOGOS new lemmas, objects, invariants, extrema, concepts, conjectures, duality, symmetry, architecture | Finite symbolic composition and proof DAG, explicit symmetric quotient and exact counts, counterfactual existence/nonexistence | Open-ended invention of lemmas, definitions, or techniques and independent discovery of original unrestricted theorems |
| Long-horizon search, neural MCTS, hierarchical, bidirectional, population, evolutionary, information gain, bottlenecks and obstructions | Bounded AND/OR search and exact-context reuse, scheduling/backtracking, scoped tournament infrastructure retained | No new research-level win over a neural or classical baseline; no claim of complete or optimal proof search |
| Executable mathematical library | Three concrete new methods with premise checks and replay; prior finite graph, projection, tiling and other operators retained | Not a comprehensive library of Turán, stability, removal, LLL, additive combinatorics, analytic number theory, Fourier/uniformity, SDP, or asymptotics |
| Bibliographic intelligence, source hypotheses, graph, gaps, novelty, ongoing literature | Typed local source retrieval and bounded provenance; evidence separated from proof | Exhaustive novelty assurance, broad bibliographic indexing or always-on monitoring; none scheduled |
| Autonomous infrastructure, memory, routing and budget, asynchronous workers and debate | Persistent mission/branch/extension and bounded typed operator dispatch; no ambient authorization for delegation; local agent comparisons do not fabricate host usage | No self-launching autonomous research service, no demonstrated cross-provider routing or research-level compute advantage |
| Formal and adversarial verification and research-level benchmarks | Exact certificate replay, minimality countermodels, prior Lean integration preserved, additional finite held-out comparisons; local and host metrics never conflated | No Lean certification claimed for the new certificates, arbitrary prose equivalence, paid-model economy, or research-level model superiority |

No finite control in this package is a resolution of an open Erdős conjecture.

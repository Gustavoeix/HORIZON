![FRONTIER — Adaptive Mathematical Intelligence. Powered by LOGOS. Beyond known mathematics.](assets/frontier-banner.svg)

# FRONTIER

**Adaptive Mathematical Intelligence** · Powered by LOGOS, the Adaptive Mathematical Discovery Engine

FRONTIER is a native mathematical research harness for Codex and ChatGPT with a compatible Linux workspace. The host interprets a problem and checks that the formalization matches the question. LOGOS can then search a proof graph, challenge a claim with a model, synthesize a procedure or replay a certificate. No model API or inference server is required.

**Release candidate 4.0.0-rc.1** · LOGOS 2.0 · EPISTEME 1.0.

[Activation, migration and evidence](docs/REPORT40.md) · [Translation graph theorem](docs/RESEARCH40.md) · [Replayable proof](knowledge/translation40.json).

Use `python -B -m frontier.harness "FRONTIER THEORY"` to start the bounded collision search. No learning is installed automatically.

[Research evidence and scope](docs/METHODS-AND-GROUNDING-3.7.md) · [Architecture](ARCHITECTURE.md) · [Changelog](CHANGELOG.md).
The benchmark suite measures scoped behavior; it does not establish general research-level improvement.

## Design principles

- Keep premises, conjectures, computed facts and remaining obligations separate.
- Use exact local computation where the representation permits it.
- Learn from verified outcomes and keep a reversible record of each intervention.
- Return control when symbolic work has little expected value.

## Architecture

![Request path through FRONTIER](assets/frontier-architecture.svg)

The [FRONTIER layer](frontier/) manages resources, persistence, host interaction and evaluation. The [LOGOS layer](logos/) works on typed mathematical states. [Architecture and trust boundaries](ARCHITECTURE.md)

## Mathematical discovery

**Implemented** — typed terms, scoped proof search, union-find equality saturation, exact polynomial calculations, finite models, graph search, counterexamples and resumable exploration. Some operations decide a restricted fragment. Others return obligations.

**Experimental** — strategy induction, integer program synthesis, transfer by analogy, learned routing and strategy promotion. The controller combines contextual statistics, a small trainable predictor and explicit costs. Only learning missions update the policy. Neither training nor inference modifies the host model.

**Planned** — broader formal proof translation, more external mathematical backends and independent studies of transfer to unseen problem families.

## Quick start

Open the repository in a host workspace with Linux, Python 3.11+ and SymPy 1.12–1.x. SciPy is optional. Use the [native skill](.agents/skills/frontier/SKILL.md) or invoke its adapter from the repository root.

```sh
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m frontier.harness 'FRONTIER INIT' '{"mission":"parity"}'
python -B -m frontier.harness 'FRONTIER DISCOVER' '{"mission":"parity","objects":{"x":"Z"},"goal":false,"context":[["eq",["mul",2,"x"],1]],"operators":["modular"]}'
```

The last call asks whether the given integer equation implies a contradiction. A residue obstruction modulo two establishes the implication. Do not interpret this as a proof of an unrelated goal under consistent premises.

## Commands

| Prefix each command with FRONTIER | Purpose |
|---|---|
| CHECK, BACKENDS | Verify sources, inspect dependencies or probe selected tools |
| INIT, STATUS, SHOW | Open a mission, inspect its head or retrieve evidence |
| DISCOVER, REASON, SEARCH | Route a typed request, focus on reasoning or explore sequents |
| SYNTHESIZE, ABSTRACT | Fit a restricted program or retrieve typed analogies |
| LEARN, REPLAY, STRATEGIES | Update local parameters, replay events or inspect promoted plans |
| EVOLVE, PROMOTE | Inspect and approve a strategy or a fitted expression |
| VERIFY, FORMAL | Replay a certificate or submit closed arithmetic to optional Lean |
| CHECKPOINT, BRANCH, RESUME, ROLLBACK, RESTORE | Label, fork, continue or recover work |
| BYPASS | Return directly to the host |

ADAPTIVE is the default. Additional modes are LIGHT, DISCOVERY, DEEP RESEARCH, LEARNING, CERTIFICATION and FORMAL. [Host integration and examples](docs/HOST_INTEGRATION.md)

## Verification and scientific status

A proof is scoped to its typed inputs. A sample fit does not imply a universal identity. An unsuccessful search is not a refutation. [Verification model](docs/VERIFICATION.md)

[Local checks](docs/local-checks.txt) cover synthetic tasks, migration and safety. No claim of mathematical superiority, autonomous original discovery or generalization has been independently validated. [Study design](docs/SCIENTIFIC_VALIDATION.md)

## Research notes

[Implementation report](docs/REPORT.md) · [Compliance matrix](docs/COMPLIANCE.md) · [Representation](docs/MIR.md) · [Algorithms](docs/ALGORITHMS.md) · [Search](docs/SEARCH.md) · [Learning](docs/LEARNING.md) · [Synthesis](docs/STRATEGY_SYNTHESIS.md) · [Evolution](docs/EVOLUTION.md) · [Migration](docs/MIGRATION.md) · [Changes](CHANGELOG.md)

## License

No repository-wide license is declared. Obtain permission before redistribution. Historical material retains its original terms.


## New opt-in commands

- `FORMALIZE`: controlled English → typed MIR, with ambiguity and hypothesis checks.
- `SEARCH`: `neural_astar` or `neural_mcts`; `LEARNING` can opt in to verified trajectory learning.
- `DISCOVER` and `VERIFY`: typed `projector_spec` and `recursive_spec` contracts.
- `ATTENTION TRAIN/CALIBRATE/PREDICT/EVALUATE` and `CONTINUAL STAGE/ACCEPT`: optional offline learning with separate evaluation.
- `PLAN GRAPH`, `LEMMA DISCOVER`, `KG STORE/QUERY/REPLAY`, `STRATEGY EVOLVE/ACTIVATE/ROLLBACK/RUN`, and `ADAPTIVE SESSION`: provenance, checked reuse, gated strategies, and host handoff.
- `PRAXIS` portfolio selection and independently replayable composed exact arithmetic.

For measured results and test conditions, see [Validation 3.3](docs/VALIDATION-3.3.md). For checked reuse and rollback, see [Knowledge and strategy](docs/KNOWLEDGE-AND-STRATEGY.md).

## Research dossiers

Use `RESEARCH START/STEP/EXTEND/BRANCH/REPLAY` to track bounded investigations with explicit premises, budgets, and exact local certificates. See [the 3.4 evidence matrix](docs/RESEARCH-WORKFLOW-3.4.md). A finite witness or benchmark success does not close the associated general research question.

## Research continuations in 3.6

See the [3.6 implementation and evidence matrix](docs/RESEARCH-ENGINE-3.6.md) for versioned entry points, optional certification, independent replay, and acceptance criteria.

## Exact methods and semantic corpus admission

See [3.7 methods and grounding](docs/METHODS-AND-GROUNDING-3.7.md) for the
five typed mathematical operators, source and hypothesis replay, and the
distinction between structural inventory and source-grounded training.

![FRONTIER — Autonomous Mathematical Intelligence. Powered by FORGE. Beyond known mathematics.](assets/frontier-banner.svg)

# FRONTIER 5.1 RC1

**Powered by FORGE 1.1** · Beyond known mathematics.

FRONTIER is a native mathematical research harness for Codex and compatible ChatGPT workspaces. It uses exact local computation to discover, compose and replay mathematical arguments. It does not supply a standalone assistant, call a model API, or launch agents on its own.

This is a **release candidate**, not evidence that FRONTIER increases the general mathematical ability of its host. See [measured evidence](BENCHMARKS.md) and [limits](LIMITATIONS.md).

## Mathematical Reasoning Accelerator

[MRA](docs/FORGE-MRA.md) is a checked FORGE 1.1 route for decisive
mathematical transformations and low-cost proof plans. Run
`FRONTIER FORGE ACCELERATE` for a compact handoff and
`FRONTIER FORGE ACCELERATE REPLAY` to recheck its local receipt.

## Open mathematical inquiry

[The inquiry workflow](docs/FORGE51-OPEN-INQUIRY.md) starts from the original
statement and open gaps, tests rival ideas and only then composes checked
consequences. It includes a bounded native agenda and a one-worker batch path.
The prose goal does not become a theorem because a related lemma is verified.

## Nonlinear and branching discovery

[The next 5.1 update](docs/FORGE51-GENERALIZATION.md) composes conjectured
representations with checked conservation laws, synthesizes evaluators
for finite branching terms and accelerates existing rational computation.
Old commands, certificates and the private research archive keep their scope.

## Extensible mathematical exploration

[The checked host loop](docs/EXTENSIBLE-FORGE.md) accepts new type declarations
and executable mathematical definitions in an active session. The host can
propose the next question after seeing verified procedures or counterexamples.
The same local replay boundary verifies the original typed claim.

## Discovery refactor (same FRONTIER 5.1 / FORGE 1.1)

The active route does not train models or ingest historical manuscripts.
FORGE now derives and checks contextual ranking programs, invents finite
separator lemmas and resumes a scoped dependency graph. The host can submit
typed programs; the verifier does not accept model confidence as evidence.
See [implementation and limits](docs/REPORT51-DISCOVERY.md).

## Start here

Open the repository in a Linux workspace with Python 3.11+ and SymPy 1.12–1.x. Invoke the adapter from the repository root.

```sh
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m frontier.harness 'FRONTIER RESEARCH' - < examples/forge-lattice.json
python -B -m frontier.harness 'FRONTIER STATUS' '{"engine":"forge","mission":"lattice-demo"}'
python -B -m frontier.harness 'FRONTIER BENCHMARK'
```

A research response separates its status, checked result, certificate, trace and work. To recheck the exact claim, submit its original `forge` object and its returned `certificate` to `FRONTIER VERIFY`. Use `FRONTIER RESUME` with `engine:"forge"` to reopen a named mission. Legacy commands and snapshots remain available; see [migration](MIGRATION.md).

## Architecture

![The six FRONTIER components](assets/frontier-architecture.svg)

- **FORGE** synthesizes mathematical programs, learns verified executable abstractions and searches for alternative representations.
- **LIBRARY** preserves and reuses operators with explicit mathematical contracts.
- **WORKBENCH** runs bounded symbolic and finite calculations.
- **SCOUT** identifies applicable knowledge and keeps provenance separate from proof.
- **PROOF** replays evidence against the given problem, independently of search.
- **RUNTIME** handles the native host interface, limits and persistence.

[Architecture](ARCHITECTURE.md) · [Research workflow](RESEARCH.md) · [Benchmarks](BENCHMARKS.md) · [Migration](MIGRATION.md) · [Limitations](LIMITATIONS.md) · [Technical report](docs/REPORT51.md) · [Changelog](CHANGELOG.md)

Historical releases, artifacts and terminology remain in Git and the repository. For the previous generation's theory and certificates see the [4.0 report](docs/REPORT40.md) and [checked translation graph dossier](docs/RESEARCH40.md). No repository-wide license is declared; historical material retains its original terms.

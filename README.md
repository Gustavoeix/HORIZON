<p align="center">
  <img src="assets/HORIZON.svg" width="600" alt="HORIZON · Powered by PRISM · Intelligence through insight.">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="RESEARCH.md">Research</a> ·
  <a href="BENCHMARKS.md">Evidence</a> ·
  <a href="LIMITATIONS.md">Limits</a>
</p>

## Manifesto

Mathematical discovery is not merely the accumulation of deductions. It is the invention of perspectives that make the previously inaccessible intelligible.

HORIZON is built upon the conviction that the next frontier of mathematical intelligence lies not in reasoning more, but in discovering better ways to reason.

Through PRISM, we seek to uncover hidden structures, invent mathematical concepts, compress complex reasoning, and reveal paths that conventional exploration may never encounter.

Our purpose is not to accelerate computation alone, but to expand the possibilities of mathematical thought.

## Open problems · Directing the investigation

[Compare competing mathematical constructions](docs/LABORATORY.md) with `HORIZON SCOUT` on a [sample portfolio](examples/scout.json). In five typed languages, RESEARCH can alternate between a proof and a search for obstructions under one allowance. See the [controlled comparison and losses](docs/LABORATORY-RESULTS.md) and the [restricted four-cycle bound](docs/ERDOS60-ENVELOPE.md).

[Discover a correspondence](docs/CORRESPONDENCE.md) between two inference systems or construct a latent hypergraph from equations alone. HORIZON can propose a missing principle, attack an auxiliary statistic and derive a new system from a reusable boundary. The research brief separates conjectures from checked consequences.

Start from a statement and the inference blocking a proof. HORIZON compares mathematical predictions across encodings and follows checked dependencies. It can [derive an auxiliary counting law or synthesize a reusable tree gluing](docs/TREE-GLUING.md) without model proposals. For a missing witness, [combine domain principles into a new operator](docs/METASYNTHESIS.md) and test the resulting method against the original goal. PRISM can independently synthesize intermediate lemmas and [terminating policies](examples/prism-reachability.json) in supported languages.

```sh
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/research-direction.json
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/inquiry54_erdos60.json
python -B -m benchmarks.research_direction
python -B -m benchmarks.metasynthesis
python -B -m benchmarks.correspondence
```

[Run a mission and inspect its evidence](docs/RESEARCH-DIRECTION.md) · [Scope and limitations](LIMITATIONS.md)

## PRISM · Mathematical Intelligence Compiler

[Mathematical foundations and technical report](docs/MIAT.md) · [Shared proof example](examples/prism-shared.json)

PRISM can compile typed mathematical obligations using the independent [SCALE](https://github.com/Gustavoeix/SCALE) library. It shares proof strategies under cost and depth constraints, builds finite guidance, recovers rational representatives and certifies graph constraints. It can also [discover an additive partition](examples/prism-partition.json) and reuse its checked structure on later extensions. Every successful route checks the result against the original premises. Model-level improvement remains an open question.

## PRISM · Discovering hidden equations

Can two moves take the origin to $(1000,999999)$? The [problem](examples/prism-orbit.json) provides the moves and endpoints. PRISM finds $x^2-y$ and proves that each move multiplies it by a known factor. Zero stays zero. At the target the expression equals one. The same method can turn a sum over arbitrarily many moves into a [formula using just the endpoints](docs/APEX-PATH-SUM.md#paths-from-a-specified-initial-state).

    python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-orbit.json
    python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-seeded-path.json

[Induction, counterexamples and limits](docs/POLYNOMIAL-FIRST-INTEGRALS.md#discovering-laws-specific-to-a-starting-state)

## PRISM · Discovering a coordinate system

Given one operation table on 35 scrambled labels, PRISM recovered factors of orders 5 and 7. It then found a three-operation expression that selects one coordinate from each input. The expression led to a [theorem on exact selector complexity](docs/SELECTOR-THEOREM.md) for an infinite family of affine products.

```sh
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-hidden.json
python -B -m horizon.harness 'HORIZON PRISM TRANSLATE' - < examples/prism-text.json
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-text.json
python -B -m benchmarks.replay_discovery
```

[Concept discovery, controlled translation and quantified proofs](docs/DISCOVERY.md) · [Measurements and limits](BENCHMARKS.md)

## PRISM · New relations and graph inequalities

Describe an unfamiliar structure with universal axioms, search for intermediate lemmas and inspect a proof or countermodel. A second engine searches for graph folds proving density inequalities uniformly in the host order. [Mathematical foundations and limits](docs/RELATIONAL-RESEARCH.md) · [Verified controls](BENCHMARKS.md)

```sh
python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-erdos60.json
python -B -m benchmarks.replay_research
```

The Erdős 60 example certifies a local matching property. The global conjecture remains unresolved by this project.

## ATLAS · Research before proof

**ATLAS is off by default.** Use `HORIZON ATLAS ACTIVATE` for a single request. Map a conjecture into competing routes, check shared lemmas and identify the obstacles left after each investigation. [Build a research map](docs/ATLAS.md) · [Try the example](examples/atlas-network.json)

```sh
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE' - < examples/atlas-network.json
```

## PRISM · Discovering sharp inequalities

PRISM constructs minimal weighted-square certificates, finds negative witnesses and computes optimal directional bounds. [See the derivation and the optional LENS reader](docs/PRISM-THEORY.md).

```sh
python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-sharp.json
```

## One identity for every path

Start at a rational point $(x,y)$. At each step, choose either move.

| Move | Cost before the move |
| --- | --- |
| $(x,y) \mapsto (x+y,y)$ | $y^2$ |
| $(x,y) \mapsto (x,y+x)$ | $x^2$ |

How much did an arbitrary finite path cost? PRISM discovers **$P(x,y)=xy$**. Each move increases this product by exactly its cost. All intermediate products cancel, leaving

$$\text{total cost}=x_{\mathrm{end}}y_{\mathrm{end}}-x_{\mathrm{start}}y_{\mathrm{start}}.$$

AXIOM checks both identities symbolically. The argument covers every ordering and length of the declared moves. [Explore the algorithm and its limits](docs/APEX-PATH-SUM.md).

[Automatic structural selection](docs/ADMISSION.md) covers polynomial invariants, affine path potentials and independent proof obligations. See the verified comparisons with SymPy, Z3 and CP-SAT, including cases where selection costs more.

## Quick start

The optional [PENTASYNTHESIS integration](docs/PENTASYNTHESIS.md) adds bounded Erdős investigations, exact moment obstructions, finite automata, algebra discovery and evolutionary search for polynomial induction proofs to RESEARCH and VERIFY. Install it with `python -m pip install '.[pentasynthesis]'` and run `python -B -m horizon.harness 'HORIZON PENTASYNTHESIS CHECK'`.

Use Python 3.11+ and SymPy 1.12–1.x from the repository root on Linux. In an active virtual environment run `python -m pip install '.[scale]'` for the pinned SCALE operators and integration tests. A core installation with `python -m pip install .` supports the original routes and certificate replay.

```sh
python -B -m horizon.harness 'HORIZON CHECK'
python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-path.json
python -B -m horizon.harness 'HORIZON PRISM CAPABILITIES'
python -B -m benchmarks.path_sum
python -B -m unittest discover -s tests
```

The example returns a full certificate. For a local receipt, omit `detail` and use `HORIZON APEX REPLAY` with the returned receipt ID. [Research workflow](RESEARCH.md) · [Adaptive selection](docs/MRA56-ADAPTIVE.md) · [Open inquiry](docs/FORGE51-OPEN-INQUIRY.md)

### Source integrity

Run `python -B -m frontier.manifest` to identify changed, missing and obsolete digests. On a mismatch in a downloaded copy, compare with a trusted checkout. Never regenerate the manifest just to clear an error.

Contributors should review the tracked hooks and enable them once per clone with `git config --local core.hooksPath .githooks` (integrate with existing hooks if needed). The commit hook checks the index. The push hook checks each outgoing tip. Neither writes a manifest. GitHub Actions checks pushes and pull requests independently. Require the manifest check in branch rules to enforce it at merge time.

After reviewing intentional edits and any new Python files, run the following from the repository root.

```sh
python -B -m frontier.manifest --write
git diff -- manifest.json
git add manifest.json
python -B -m frontier.manifest --staged
python -B -m horizon.harness 'HORIZON CHECK'
```

Stage the reviewed sources alongside the manifest. The generator reads the working tree. Commit and push check Git objects instead. The manifest detects source drift relative to a trusted revision. It cannot authenticate an adversary's replacement of both the verifier and its data.

## Architecture

<p align="center">
  <img src="assets/HORIZON_Architecture.svg" width="560" alt="PRISM and APEX connect ATLAS, VECTOR, LENS, AXIOM and PULSE">
</p>

| Component | Responsibility |
| --- | --- |
| **PRISM** | Mathematical intelligence and discovery |
| **ATLAS** | Mathematical knowledge and reuse of abstractions |
| **VECTOR** | Exact and symbolic computation |
| **LENS** | Research and identification of relevant knowledge |
| **AXIOM** | Mathematical verification and certification |
| **PULSE** | Orchestration, integration and resource management |
| **APEX** | Acceleration and compression of mathematical reasoning |

HORIZON 5.1 RC1 runs locally with a compatible host. It makes no model API calls and starts no agents on its own. Results apply to the supplied mathematical contracts.

[Architecture](ARCHITECTURE.md) · [Migration](MIGRATION.md) · [Changelog](CHANGELOG.md) · [Technical report](docs/REPORT51.md)

## License

HORIZON is open source under the [Apache License, Version 2.0](LICENSE). Historical releases and artifacts retain their original terms. Third-party materials remain subject to their respective licenses.

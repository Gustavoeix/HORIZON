# FRONTIER · Implementation report

**3.0.0-rc.1 • Powered by LOGOS 1.1 • Beyond known mathematics.**

## Architecture

The native adapter, skill, package and storage use FRONTIER. The [dependency graph](dependencies.json) records static imports and the worker boundary. Historical NOUS remains available through a compatibility import, command aliases, read-only source migration and Git history. No legacy policies are trained again. The [architecture](../ARCHITECTURE.md) distinguishes the 21 subsystem responsibilities from executable algorithms.

## Algorithms

The bounded equality engine creates new terms, merges e-classes, extracts low-cost representatives and replays justifications. Sequent exploration supports A*, best-first, beam, iterative deepening and MCTS with saved frontiers. Typed specialization checks antecedents. Discovery adds residue obstructions, polynomial factor candidates and solver-assisted independent sets. Local trajectory learning stores states, prefixes and family outcomes. Strategy promotion requires explicit approval, verified holdout outcomes and lower logical work. This is a restricted research implementation.

## Operational verification

The baseline passed 25 synthetic checks. The candidate passed [39 focused checks](local-checks.txt) on Linux with Python 3.12.14, SymPy 1.14.0 and SciPy 1.17.0. These include continuation under all five searches, certificate tampering, guarded equalities, cache invalidation, migration without overwrite, replay, a rejected redundant plan and a reversible promotion. The promotion example deliberately varies the amount of context to exercise the cost rule. It does not measure a population effect. One development failure exposed a variadic finite-set constructor error. Another exposed an undeclared expectation of improvement when the learned policy already chose the best available route. Both behaviors have regression coverage.

Reproduce from the repository root using the [quick start](../README.md) and python -B -m unittest discover -s tests -v. The archived synthetic-checkpoint.json is historical v2 evidence, not a new training run.

## Open limitations

The [compliance matrix](COMPLIANCE.md) records unsolved scope and environmental limits. In particular higher-order transfer, unrestricted program induction, external formal verification, host-level scientific trials and most optional operator backends remain limited or absent. No new corpus or large model campaign was used. No subagents were started. Real host token counts were unavailable.

GitHub integration permissions blocked administrative changes to the repository name, description and topics. No social image was installed. The [rendered preview](../assets/frontier-social-preview.png) is supplied for repository settings. Proposed description: Adaptive Mathematical Intelligence powered by LOGOS. A native neuro-symbolic discovery harness for Codex and ChatGPT. Suggested topics include mathematical-reasoning, symbolic-computation, program-synthesis and neuro-symbolic-ai.

## Scientific validation

No superiority over the host, prior systems or alternative solvers is asserted. Solving an operational example, replaying a proof or saving search work on a hand-built case does not establish transfer or original discovery. The [evaluation protocol](SCIENTIFIC_VALIDATION.md) requires independent resources before those questions can be answered.

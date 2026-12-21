# FRONTIER 5.1: an extensible discovery loop

This architecture keeps FORGE 1.1. The old path recognized a packet and
ran a solver. The new path retains that compatibility but also allows
the host to enlarge the live mathematical language: new typed names
and definitions are checked and may become inputs of later proposals
without shipping a new solver or editing Python.

```mermaid
flowchart TD
    H[Host: pose or revise a mathematical idea] --> R[Extensible typed representation]
    R --> I[Invent objects and reusable operators]
    I --> S[Synthesize executable mathematical procedures]
    S --> T[Discover and check structural transport]
    T --> V[Replay original typed obligations]
    V --> K[Portable journal of checked results and counterexamples]
    K --> H
    V -->|open or scoped failure| H
```

The arrows are executable but are not a compulsory one-pass pipeline.
The host can choose the next operation based on the feedback. The
`FORGE EXPLORE` JSON step exposes the loop to an external host; the Python
`dialogue52.drive` interface accepts an actual caller-supplied callback.
Neither silently calls a model, starts an agent, nor sends evidence
anywhere. Hand-written test callbacks are not measurements of Astra.

## Review the requested criteria

| Criterion | Reproducible evidence | Boundary of evidence |
|---|---|---|
| Mathematical rigor | Reject source/target-carrier mismatch, altered statements and receipts; separate a refutation from proof; replay every restored admission. | The prose goal is descriptive; it is not a formally verified statement. |
| Algorithmic implementation | Exact typed evaluation, synthesis of finite-dimensional realizations, joint invariant subspaces, symbolic path-law normalization and exact polynomial descent checking. | A bounded typed language, not arbitrary mathematical code synthesis. |
| Architectural simplification | Existing worker and RESEARCH/VERIFY boundary; the new loop uses actual mathematical operations, resumes a portable journal, and keeps the archives and ML off the critical path. | Compatibility modules still exist; this is not a reduction in total source lines. |
| Computational optimization | On a block-structured example, the procedure reduced 10 reachable state coordinates to 2 and preserved all finite-word observations. The local benchmark includes the setup cost separately and compares sparse exact kernels. | A favorable finite family. Compression can be absent and setup can outweigh a shorter workload. |
| Evolutionary discovery | A typed polynomial basis evolves against a concrete mathematical obstruction. Exact replay is separate from search, and ablations report the comparison with no nonlinear terms or recombination. | Finite grammar, degree and budget bounds; search exhaustion is inconclusive. |
| Autonomous mathematical creativity | The system invents rank functions and minimum-dimensional word procedures from input dynamics. Within a session definitions and procedures can feed the next proposal. | These constructions are original to the run, not guaranteed new mathematics or proof of host-independent creative reasoning. |
| Mathematical generalization | A proof transfers across different state presentations and all words, including noncommuting inputs. Typed path identities generalize over all finite carriers of the recorded signatures. | Semantics outside those contracts require additional representations and proofs. |
| Open mathematical synthesis | Working callback and manual CLI paths, extensible declarations, new operator bodies, generated executable procedures and rechecked inter-problem transfer. | No known open conjecture was solved; no scientific evidence of unrestricted open research or a justified 8–9 rating on every criterion. |

## What the audit measured

Five feature-aware cases were committed before checking candidate outputs.
Ten typed recurrence and quotient results were independently replayed, checked
against 100 exact iterates, and 20 altered receipts/contexts were rejected.
The old engine did not recognize those packet types. On the overlapping
absorbing-walk recurrence, old and new both verified in 67 logical work units.
See [fixed input](../benchmarks/architecture51_independent_lock.json) and
[raw results](../benchmarks/architecture51_independent_results.json).

In a separate constructive check the core synthesized the exact time
\(y+7x/6+x²/2+x³/3\) from the transitions themselves, and proved it for every
maximal run on the declared natural states, not just sampled schedules.
A second system transfers observations between a finite-state recognizer and
arithmetic registers for every word; one changed update yields a distinguishing
word, not an equality. The finite relation language also finds the witness for
\(R\subseteq R R^\mathsf{T} R\) and a finite model refuting the converse.

See the individual designs and controls:
[extensible objects](FORGE51-EXTENSIBLE-OBJECTS.md),
[noncommuting programs](FORGE51-OBSERVABLE-PROGRAMS.md),
[structural transfer](OBSERVABLE-TRANSFER.md),
[polynomial discovery](FORGE51-POLYNOMIAL-DISCOVERY.md),
[host protocol](DIALOGUE52.md),
[host loop example](../examples/forge51_host_feedback.py),
and [local kernel costs](../benchmarks/extensible_architecture_results.json).
For repeated word workloads in the latter fixture, evaluated nonzero products
fell from 164,903 to 25,605. The certificate setup was about 87 ms in that run;
the two kernels' median evaluation times were about 212 ms and 34 ms.
On a single-value control, [direct powering was faster](../benchmarks/architecture51_timing_results.json).
These contrasting results are why discovery is not a forced prelude to every calculation.

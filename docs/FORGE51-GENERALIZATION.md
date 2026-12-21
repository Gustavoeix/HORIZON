# FRONTIER 5.1: verified discovery beyond linear models

This update builds on the extensible 5.1 architecture. Version identifiers,
component names, the archive boundary and the release-candidate status remain
unchanged. The new operations are deterministic local math, not training or
additional model calls. The owner's supplied scores indicate priorities;
they are not used as a benchmark or recomputed from test counts.

## A discovery that uses a previous discovery

A native `polynomial_projected_separation` request starts with named total
polynomial maps, a short list of requested observables, and an original
initial and target point. It does not contain the projection or the
conserved quantity. FORGE:

1. Adds pullbacks of observations to discover a closed polynomial representation.
2. Checks the resulting identity for every input and each generating map.
3. Searches the new model for an invariant that separates the projected endpoints.
4. Replays the child certificate and both substitutions against the original
   problem. Composition of the checked identities covers every finite word,
   not only the transitions tested in evaluation.

[Runnable example](../examples/forge51-projected-obstruction.json):
the input supplied only the observation x. The discovery adds x+y² as a
second coordinate, then synthesizes their difference as a conserved
quantity. It proves that the two original points are in different invariant
levels. The direct degree-one search on the source is open; degree two on
the source also verifies, at 156 local units versus 213 for the composed
construction in the development run. The win is automatic change of
representation, not a speedup or a claim of a new theorem.

Other constructions operate in different checked fragments:

* [Nonlinear first integrals](POLYNOMIAL-FIRST-INTEGRALS.md): recover the
  known cubic Markov invariant from the three Vieta involutions, and use it
  to prove a specific nonreachability claim. Failure to find a separator
  never certifies reachability.
* The [generated observation model](POLYNOMIAL_OBSERVATION_MODELS.md) synthesizes polynomial updates for each
  generator. The identities preserve the requested observations for all
  finite words; they do not identify unobserved states.
* [Ranked-tree algebras](FORGE53-TERM-ALGEBRAS.md) can learn an executable minimal
  ground-term evaluator and compare two source interpretations on all
  finite terms, including binary branches. A disagreement is returned as a
  concrete finite term. No associativity assumption or universal claim
  about other algebras is made. In the [tree example](../examples/term53_tree_duality.py),
  independently specified capped matching and vertex-cover evaluators agreed
  on all declared unary/binary trees. Both reduced from 16 supplied states
  to six reachable distinguishable states. The known result is reproduced
  only with this cap and signature.

The live journal can try a previously admitted law under renamed or
permuted coordinates on a new model. Algebraic replay must establish
the identity and any requested separation on the **new** model before
admission. A bounded degree search is a fallback, not a refutation from
failed transfer. The [public dialogue tests](../tests/test_live53.py) include
a transfer with fresh discovery disabled.

## Computational evidence

The [paired exact-kernel measurements](EXACT-KERNEL-EFFICIENCY.md) compare
the same source requests and check identical full outcomes and work counts.
The rotation of trial order and all raw timings are recorded. The sparse
and repeated action workloads benefit more than the dense control.
Through the public worker, a matched synthesis-plus-replay control measured
127.5 → 65.8 ms on the same request. A tiny exhausted-budget control
was slightly slower, 50.2 → 52.0 ms. The independent broader-worker control
also has startup variability. These are machine-local timings,
not provider tokens or proof-quality scores.

For ready-made proposals, `FORGE EXPLORE BATCH` uses one worker and reuses
the checked journal in that worker. In the [seven paired trial receipt](../benchmarks/generalization_batch51_results.json),
the same four proposals produced an identical checkpoint with one instead of
four workers. Median elapsed time was 67.0 ms versus 252.4 ms. This is a
fixed-sequence optimization: it cannot replace interactive host feedback when
the next idea depends on an as-yet-unknown result.

## Independent check

The [independent audit](GENERALIZATION51_INDEPENDENT_AUDIT.md) locked a
feature-aware battery before reading the solver results. The audited public
routes gave four proofs and one counterexample, rejected 13 altered or
incomplete receipts and abstained on the exhausted controls. The audit also
records broader fresh-worker costs; these do not support a blanket speedup.

## Reproduce

```sh
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m frontier.harness 'FRONTIER RESEARCH' - < examples/forge51-projected-obstruction.json
python -B -m benchmarks.generalization_batch51
python -B -m unittest discover -s tests
```

Certificates apply to declared rational-polynomial/finite signatures and
their original guards. Search is bounded by finite grammars, exact arithmetic
size, and work. It does not certify arbitrary dynamical systems, generalize
to arbitrary domains, establish a new open conjecture, or demonstrate an
advantage over the host in a matched inference benchmark.

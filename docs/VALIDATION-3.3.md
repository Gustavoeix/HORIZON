# Reproducible validation for FRONTIER 3.3

This checkpoint tests mathematical mechanisms without conflating them with an advantage on hard, open problems. Runtime host inference calls and host token counts are **not measured**. Portfolio provenance records report the engine that was used; offline replay checks mathematical evidence, not the name of a claimed backend.

## Proof routing and search

The held-family comparison independently replayed four training proofs in the introduction/projection family. Six held-out Boolean fixtures (three true, three false) were run twice in each of six frozen arms. All arms proved 6 of 12 held-out instances across repeats and no invalid certificate was accepted. Total expansions were:

| Search | Tuned classical | Cold neural | Warm neural |
|---|---:|---:|---:|
| A* | 210 | 218 | 210 |
| MCTS | 254 | 284 | 278 |

Warm models saved a median of one expansion on common solved instances compared with their cold counterpart. The tuned classical baselines were faster in these controls. No advantage over a tuned classical method, improvement in research-level closure, or economy of host tokens is established. The cases are fixed and deliberately scoped, not representative of all mathematics. See the proof scheduler lock and results in `benchmarks/`.

The secondary designed distractor controls also distinguish gains over neutral guidance from gains over the existing heuristic. Complete proof replay, not the model score or the number of trained parameters, determines whether a proof was found.

## Calibration and retention

On the fixed attention control, training loss changed from about 0.714 to 0.630. Calibration used four independent records. Of three reserved records, two prediction sets covered the observed outcome and no case elicited a recommendation. The selective error rate is therefore unknown, **not zero**. An obviously novel family abstained. The second continual-learning stage did not improve coverage or cost, so the original checkpoint stayed active. The tests also include a deliberately renamed task and a held-out overlap trap.

## Mathematical certificates and counterexamples

- Complex-to-real transport: 49 exact rational controls and wrong-coordinate, scope and row-space mutations. The operator certificate establishes the projection for every input in the stated real space, not only those controls.
- Guarded affine recursion: 100 parameterized fixtures, 500 independent finite executions and 100 exact high-input predictions. Lexicographic termination and postcondition are distinct claims.
- Formalization: live Lean/Mathlib certified two integer cases and one real case. A false universally quantified sentence was translated faithfully but not certified, and an omitted nonzero cancellation condition produced an explicit clarification request.
- Knowledge and strategy: a verified theorem replayed under *added*, but not removed, premises; independently verified ordering mutations reduce charged work in the designed controls, not in an unseen population.

## Exact backend portfolio

Twelve locked cases, four arms and two repeats produced 96 rows. Each repeat yielded 10 exact checks for fixed and auto, 7 for two-backend quorum, and 8 without composition. Quorum could not close three one-adapter graph cases by design; a scoped negative case remained open and one native backend was absent in the originally recorded benchmark environment. Six mutated certificates and six input transplants were rejected. Estimated median wall difference for auto versus fixed was below one millisecond on common solved pairs, not evidence of a speedup. Native availability can legitimately change this result; the runner reports it.

## Reproduction and interpretation

```bash
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m unittest discover -s tests -v
PYTHONPATH=. python -B -m benchmarks.proof_scheduler_33
PYTHONPATH=. python -B -m benchmarks.scientific_33
PYTHONPATH=. python -B -m benchmarks.attentive_continual
PYTHONPATH=. python -B -m benchmarks.recursive_synthesis_controls
```

The fixed recordings and mathematical checks belong to their pinned environments. Core checker rules were not implicitly replaced by an external solver, a candidate ranking, a formalization string, or an unverified native return value.

A repeat of the unchanged portfolio lock with restored native GAP, PARI/GP and
Singular solved 11 of 12 per repeat for fixed and auto, 7 for quorum-2, and
9 without composition. No false claims were accepted. The additional solved
case is GAP's checked permutation order. The unsupported UNSAT claim remains
open by design. This is a dependency-availability result, not a search-policy
improvement.

## Clean-checkout and native reruns

The cumulative patch was applied to a clean copy of the published 3.2 commit.
The full suite passed 238 tests with Lean 4.35.0, pinned Mathlib, CPU PyTorch,
and restored optional kernels. The separately restored SageMath route then
passed exact public replay, including SageMath/SymPy consensus for a composed
polynomial GCD. The native group containing SageMath, GAP, PARI/GP and Singular
was rerun successfully. Dependency binaries are not bundled.

# HORIZON · Evidence

[Controlled discovery comparison](docs/LABORATORY-RESULTS.md) covers 131 paired targets, a prospective split, 13 ablations, replay, elapsed cost and a separate Erdős 60 pilot.

[Structural admission under equal CPU, wall and memory limits](docs/ADMISSION.md)

## Hidden products and quantified discovery

Run `python -B -m benchmarks.concepts`. Labels are shuffled with seed 42. The input includes the full operation table but no projections or hidden generators. Both algorithms have a cap of one million logical units. The direct evaluator short-circuits formula evaluation on the supplied table. The discovery route must first find and check coordinates. It charges translations, merges, projection checks, term evaluations and type operations. The units are different, so their ratio is not a speedup.

| Order | Recovered factors | Discovery units | Separate replay units | Direct evaluation | Discovery + replay, ms | Direct, ms |
|---:|---|---:|---:|---|---:|---:|
| 15 | 5 × 3 | 7,760 | 8,406 | True | 23 | 123 |
| 35 | 5 × 7 | 58,987 | 46,726 | Cap reached | 138 | 1,573 |
| 45 | 9 × 5 | 176,726 | 137,934 | Cap reached | 416 | 1,584 |
| 63 | 9 × 7 | 390,558 | 171,802 | Cap reached | 537 | 1,485 |

These are illustrative in-process timings from one run. All four discovery results were verified. The direct evaluator completed only the first. These are constructed positive controls from one family, not a blind comparison with the best specialized algorithm. In particular, a short argument by invertibility is available when the generating formulas are known. The tests also exercise false sentences, damaged projections, bad transfers, unproved source lines and 80 comparisons of three semantics on small structures.

Run `python -B -m benchmarks.selector_family` for the independent enumeration. For 16 parameter pairs at each cost 3, 4 and 5 the checks enumerate 576, 9,216 and 230,400 parameter/program combinations respectively, checking all earlier outputs as well. The [general proof](docs/SELECTOR-THEOREM.md) uses a different argument. Run `python -B -m benchmarks.replay_discovery` for the archived [certificates](benchmarks/discovery_receipts.json). These include a quantified proof from a Portuguese source, a finite result and the algebraic family criterion. Source-level novelty has not been assessed.

## Relational reasoning and graph density controls

Replay six stored certificates with `python -B -m benchmarks.replay_research`. Recompute from scratch with `python -B -m benchmarks.relational` and `python -B -m benchmarks.folding`. See [the kernel assumptions](docs/RELATIONAL-RESEARCH.md).

| Control | Checked result |
|---|---|
| Local Erdős 60 matching argument | 9 relevant unit inferences after trimming a 25-line trace. Symmetry and irreflexivity removed. |
| Ramsey R(3,3) | Countermodel on 5 vertices and contradiction at 6 |
| Ramsey R(3,4) | Countermodel on 8 vertices and contradiction at 9 using 39 splits and 3,284 trace entries |
| Even cycles C4, C6, C10 | Certified collapses of lengths 2, 3 and 4 |
| Complete bipartite K3,4 | 12 → 6 → 3 → 2 → 1 edges |
| Hypercube Q4 | 32 → 20 → 12 → 7 → 4 → 2 → 1 edges |
| Path P4 | Certified by the tree entropy rule |
| Four-cycle with a pendant edge | Fold search stayed open. [Tree gluing](docs/TREE-GLUING.md) obtained a proof and repeatable extension. |

The initial binary-only search exhausted one million work units on R(3,4) at order nine. The final search used 329,804 units. Symmetry can increase search work on satisfiable instances. The eight-vertex run used 124,289 units compared with 52,011 during development. These are development observations, not a controlled timing comparison. Unit counts do not include the cost of every permutation check.

These are selected reproductions of known results and local controls. No held-out general intelligence score, mathematical priority or resolution of Erdős 60 follows from them. Tests include exhaustive small relation controls, direct checks of the eight-vertex witness and rejection of modified proofs, models, mappings and folds. Recursive Crossref behavior was tested using simulated records.

## PRISM · Variance identity

Run `python -B -m benchmarks.prism_compression`. Both proofs establish $n\sum x_i^2-(\sum x_i)^2\ge0$ for all real inputs. The reference is the classical sum over all pairs. PRISM receives the matrix only. AXIOM checks both proofs. The benchmark measures one step per positive weighted square, with density and canonical certificate bytes reported separately.

| Variables | Classical steps | PRISM steps | Classical bytes | PRISM bytes |
|---:|---:|---:|---:|---:|
| 4 | 6 | 3 | 332 | 289 |
| 8 | 28 | 7 | 930 | 441 |
| 16 | 120 | 15 | 5150 | 1000 |
| 32 | 496 | 31 | 36438 | 3115 |

At eight variables the coefficient count fell from 56 to 35. Construction plus external replay took a median 285 µs for the reference and 367 µs for PRISM in one local run with 11 timed repetitions after warmup. PRISM also replays during construction and certifies minimality. At 32 variables the same run took 9.22 ms and 8.64 ms respectively. Times vary. These measurements compare proof representations for one family, without a general inference speed or creativity claim.

## ATLAS vs direct search

Run `python -B -m benchmarks.atlas`. Both policies receive 100 logical units, five attempts and patience two per problem. Every final certificate is independently replayed. Results from the 56 development controls follow.

| Family | Cases | Direct work | ATLAS work |
| --- | ---: | ---: | ---: |
| Shifts | 20 | 160 | 160 |
| Contradictory costs | 20 | 220 | 60 |
| Shears | 16 | 160 | 112 |
| Total | 56 | 540 | 332 |

Both solved all 56. Logical work fell by 38.5%. The first adaptive prototype cost 876 units. After observing these controls we avoided one-coordinate decomposition, added a direct conflict witness and limited failed transfers. These are development results, with no held-out improvement claim. Work is a proxy, excluding planning and internal replay complexity. In one in-process run median time on shears rose from 0.745 to 0.966 ms despite less logical work. Timings vary. Both policies use the ATLAS runner, excluding process startup, storage and online retrieval. No gain in general conjecture resolution has been established.

## Polynomial path sums

Run `python -B -m benchmarks.path_sum` from the root. Python 3.12.14, SymPy 1.14.0, budget 10,000 per case. The same [generator](benchmarks/path_sum.py) ran against commit `9a1083f14a6d5c5d07215d42c704fc303d371f2a` plus the supplied adaptive patch and against this candidate.

| Implementation | Verified / 36 | Refuted / 20 | Open | Wrong verdict |
| --- | ---: | ---: | ---: | ---: |
| Adaptive baseline | 0 | 0 | 56 | 0 |
| HORIZON with APEX | 36 | 20 | 0 | 0 |

The baseline lacks the new contract. This is a coverage comparison. The authored controls consist of 20 bidirectional shifts, 16 pairs of shears and 20 duplicated transitions with contradictory costs. They share templates and were available during development. The generator checks replay and expected polarity. No external assessment or global score follows from these counts.

## Other studies


Run `python -B -m horizon.harness 'HORIZON BENCHMARK'` for the local deterministic study. Report exact work counts separately from wall time and do not compare unlike work units. Report host tokens only from comparable measured receipts.

A controlled host study should use the same Astra build, enunciations, admissible tools, limits, and independent proof rubric for A (Astra alone), B (4.0/LOGOS 2.0) and C (5.0/FORGE 1.0). Keep entire mathematical families out of training, freeze policy and library snapshots before evaluation, and separate new proof, partial lemma, finite control, and inconclusive. Equal budgets include setup and replay. Token telemetry, when unavailable, is **unmeasured**, not zero.

Ablate synthesis, verified library reuse and reformulation individually and together. Check proof artifacts, not merely solved flags. Local controls do not establish generalization, research-level superiority, solutions to open Erdős problems or improvement over the same host alone. No extensive host campaign was run.

## Observed RC1 results

| Frozen local evaluation (7 cases, 4 source families) | Exact answers with accepted certificates |
| --- | ---: |
| All mechanisms | 6 |
| Without program synthesis | 4 |
| Without learned library | 6 |
| Without reformulation | 2 |

The remaining full-system case returned a verified interval, not an exact answer. On this same packet, library reuse reduced counted PRISM work from **405 to 222** without changing the 6 exact outcomes. These counts are internal operations, not tokens or FLOPs. The separate common-fragment comparison gave **5/5** exact natural-index polynomial summations for both the pinned 4.0 kernel and cold PRISM; neither won on completions. See [all eight local ablations and per-case replay receipts](benchmarks/forge50_observed.json) and [pinned 4.0 checkout receipt](benchmarks/forge50_pinned_legacy.json).

Run `python -B benchmarks/forge_poset_scope.py` from the checkout to reproduce the restricted-poset coverage census. This is a scope check, not part of the seven-case benchmark or evidence of a host advantage.

## 5.1 baseline reproduction

Before development, the pinned 5.0 tree (`6f37b3c985f859e2602951250cd99151132728c7`) reproduced the frozen packet `b542796e1b239dbfe859c0b971f66c941ff2d76138badaa4dce74a95a8581d77`. It verified 6 exact answers out of 7 both with and without library reuse; logical search work was 222 vs 405 respectively. See the [fresh receipt](benchmarks/forge51_reproduced_baseline.json). These remain internal counts and rule out no end-to-end or host-token overhead.

Rerun the previously shipped suite with `HORIZON BENCHMARK` (default 5.0). Run the new bounded evaluation with `HORIZON BENCHMARK '{"suite":"5.1"}'`. The [Erdős #60 pilot](docs/RESEARCH51-ERDOS60.md) is reported separately, not as a solved or previously unseen benchmark item.

All 183 saved baseline work units came from three affine-fiber cases
(41→11, 76→19 and 134→38). The other four cases were unchanged. Separately,
the development/library acquisition used 90 counted work units, not an
end-to-end time estimate. The aggregate 405→222 does not demonstrate savings
across all four source families.

## 5.1 independent validation

The independent audit froze eleven typed controls before integration:
eight positive tasks, one false inequality, and two expected abstentions.
The complete engine proved **8/8** positive tasks, refuted the false
inequality with a witness, and abstained twice. Independent mathematical
oracles agreed on all accepted certificates.

| Mechanism removed | Positive tasks proved (out of 8) |
|---|---:|
| None | 8 |
| Structural matching (new entry path) | 0 |
| Lemma invention | 7 |
| Program synthesis | 6 |
| Library | 7 |
| Reformulation | 6 |
| Local theory composition | 6 |
| Historical learning route | 7 |

The structural ablation disables the new entry path; it is not a test of
the old engine's ability after manual translation. The historical and
library switches overlap on this packet; their effects are not additive.
Reported work units are not interchangeable across algorithms. See the
[full per-case receipt](benchmarks/forge51_independent_heldout.json).

A separate common-budget corpus/library control gave 1/4 with the empty
library, 1/4 with the previous library, 2/4 with the source-specific route,
and 4/4 with the generalized route. A classical minority-weight solver also
obtained 4/4 and was faster locally. No controlled Astra-alone result or
comparative host-token measurement was made.

## HORIZON 5.1 discovery refactor

See the [independent locked controls](docs/DISCOVERY51-INDEPENDENT-AUDIT.md)
and [report, including the later shortcut and negative results](docs/REPORT51-DISCOVERY.md).
These compare bounded local executable paths, not Astra with and without FORGE.
The original 5.1 evidence remains historical. Corpus validation is now explicit
under `HORIZON PRISM CORPUS AUDIT`, not a regular benchmark side effect.

## Compression across finite structures

Run `python -B -m benchmarks.compression`. Each row reports order, family, direct work, discovery plus replay work, percent saved and median milliseconds for both paths over three runs. The script checks agreement with direct interpretation and requires at least 80% work reduction for each of the twelve full traversal controls. The three early exits are included in the aggregate.

| Control | Order 32 | Order 48 | Order 64 |
| --- | ---: | ---: | ---: |
| Commuting cyclic shifts | 92.80% | 95.44% | 96.66% |
| Transitivity of a linear order | 85.80% | 90.80% | 93.19% |
| Triangle exclusion in bipartite graphs | 84.95% | 92.47% | 95.03% |
| Equivalence classes modulo four | 89.42% | 93.28% | 95.06% |
| Immediate refutation | −100% | −100% | −100% |

Across all 15 inputs, direct interpretation used 2,261,240 units and discovery with replay used 143,908 (93.64% saved by ratio of totals). Running the same input generator against commit a67bc5b gave 1,648,560 units including replay. The earliest refutations take two direct atom checks and four with replay. Input validation and serialization add elapsed time. These synthetic controls were used during development. Generalization to unseen problems requires separate measurement.

For eligible three-variable relational sentences, a short probe precedes a sample of up to 16 relation rows. Repeated rows suggest trying a quotient. Otherwise PRISM packs the innermost variable into a word. Bit i is the truth value under assignment i. Pointwise Boolean operations preserve that interpretation, and testing for a full or nonempty word implements universal or existential quantification respectively. Replay builds words via scalar atom evaluation and shares the Boolean evaluator. Tests compare both paths against ordinary scalar evaluation for all eight quantifier orders. Work charges include sampled entries, mask construction per entry, mask lookups, scalar atoms and nontrivial binary word combinations. Units are internal counters, not CPU instructions.

## Directed research

[Protocol and reproduction](docs/RESEARCH-DIRECTION.md#reproduce-the-controls) · [Script](benchmarks/research_direction.py)

Six scripted rounds of the same boundary problem took 23 logical units in each mode. The final checkpoint and decisions matched exactly. The compact run includes a full export and both runs end in journal verification.

| Payloads in both directions | UTF-8 bytes | o200k_base tokens |
| --- | ---: | ---: |
| Portable journal sent every round | 26,541 | 8,127 |
| Private mission with compact replies | 15,505 | 4,484 |

The 44.8% token reduction concerns JSON traffic on this example. The measurement uses js-tiktoken 1.0.21 and excludes reasoning, preparation, code generation and billing. Both arms use the same research policy. The comparison measures transport only.

In a separate control at 100,000 units, direct first-order search on the sixfold iterate example stayed open. The directed run reused the existing discovery procedure, found two intermediate claims and replayed a proof of surjectivity in 43,902 units including scheduling. A synthetic set of 26 renamed singleton implications reduced to one parked control and zero native searches. These are development checks, with no live-host or open-problem performance claim.

### Autonomous discovery controls

Run `python -B -m unittest discover -s tests -p test_invention.py`. These are development tests with no host callback. With the untyped Erdős 60 example, automatic auxiliary search used 6,480 units of the default 10,000. Replay confirmed the general counting law and two graphs at one edge above the order-six extremum. The global question is open. The tree gluing controls cover one to four leaves attached to one vertex of a four-cycle. The original fold search remained open in each case at 10,000 units. The new procedure solved each case within that limit and instantiated three additional copies without search. The one-counter test compared 648 small systems against explicit reachability and validated a symbolic word with more than 100 million repetitions.

## Metasynthesis

Run `python -B -m benchmarks.metasynthesis` for the [conditional coloring example](docs/METASYNTHESIS.md). Both configurations have a grant of 10,000 logical search units.

| Configuration | Search work used | Proof inferences |
| --- | ---: | ---: |
| Primitive planner alone | 90 | 23 |
| Full comparison, including the primitive planner | 165 | 17 |

The additional 75 units comprise one cut attempt and 74 units of search with the extended basis. The selected derivation uses 15 applications and two inferences to establish the bridge. Removing one separating family leaves the goal open. The residual identifies the missing graph. A fresh asymmetric three-leaf tree replays without calling the planner.

The finite interpretation checks all 64 simple labelled graphs on four vertices paired with all 256 ordered pairs of binary cuts. All 7,108 separating cases gave proper colorings. The other 9,276 cases gave failures. This checks the intended operation on small inputs. Neither this control nor the shorter proof measures improvement on a research problem.

## Correspondence discovery

Run `python -B -m benchmarks.correspondence` to reproduce the [development controls](docs/CORRESPONDENCE.md). Each starting system receives 10,000 logical search units. The two generated systems use the learned construction directly.

| Source | Arity found | Boundary coordinates → sufficient linear coordinates | Work used | Generated system |
| --- | ---: | ---: | ---: | --- |
| a+b=c+d | 2 | 2 → 1 | 147 | 6 coordinates |
| a+b+c=d+e+f | 2 | 2 → 1 | 502 | 9 coordinates |
| Four equations on eight coordinates | 3 | 4 → 2 | 632 | Outside the size limit |

For each of the five systems a separate enumerator checks all solutions, uniformity of fibers, preservation of extension counts and the variance bound. It uses every subset of the cyclic groups of orders 2, 3 and 4 and the four-element group with every nonidentity element of order two. Across 220 cases, 180 gave a strictly stronger lower bound than the density power. These small checks complement the integer identities and moment argument. They include neither a test of originality nor a comparison with a live model.

The schematic analogy between vector families and graphs remains conjectural. The Erdős 60 pilot retains its original open status. Both outputs are included in the report.

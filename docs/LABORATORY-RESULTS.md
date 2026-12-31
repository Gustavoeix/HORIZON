# Controlled discovery comparison

[Protocol](../benchmarks/research_protocol.md) · [Generator](../benchmarks/research_lock.py) · [Locked questions](../benchmarks/research_results.inputs.json) · [Raw runs and certificates](../benchmarks/research_results.json) · [Proof rules](LABORATORY.md)

At 10,000 logical units per question, the earlier version closed **45 of 131** targets. The new version closed **114 of 131**, with 79 proofs or exact optima and 35 refutations. There were 71 gains, 43 shared completions, 2 losses and 15 shared failures. The main evidence favors the new mathematical instruments. The contribution of the priority policy alone is small or absent in these measurements.

## Design and interpretation

The baseline was Git commit `decb0fa5f8445d12c74ba0227fcef8f565c665c0`. Commit `13c3673` recorded the protocol and generator before implementation. The engines and runner were frozen at `f5d8e1985d64f5a26ff54ea979cb727885bffa29`. The tree was `614173023403e98c1042b9ec1492a341a6694c50`, yielding seed 7008008948465002892. The 80 prospective rows were generated after this freeze. The generator and the five contract families were visible during development. The split tests fresh instances of familiar distributions. There was no independent external holdout or literature novelty review.

Each mode ran serially in its own interpreter using the corresponding Git archive. No subagents, model calls, cross-case learning or stored solutions were used. Both versions received identical problem packets. The baseline ran its historical code, with its original replay. A separate audit rechecked both sets of accepted certificates using the new public checker. Only replay on the exact target counted. A typed theorem for a restricted family earns no credit on a broader informal conjecture.

| Questions | Earlier proofs | Earlier refutations | New proofs | New refutations | Gains | Losses |
|---|---:|---:|---:|---:|---:|---:|
| Development, 51 | 23 | 3 | 35 | 11 | 21 | 1 |
| Prospective, 80 | 17 | 2 | 44 | 24 | 50 | 1 |
| Total | 40 | 5 | 79 | 35 | 71 | 2 |

| Target | Rows | Earlier proofs / refutations | New proofs / refutations | Prospective earlier → new |
|---|---:|---:|---:|---:|
| Additive density | 26 | 2 / 0 | 14 / 11 | 0 → 16 |
| Avoidance density | 26 | 2 / 0 | 19 / 0 | 0 → 12 |
| Graph homomorphism density | 27 | 12 / 0 | 21 / 0 | 4 → 11 |
| Infinite avoidance | 26 | 13 / 2 | 14 / 11 | 7 → 15 |
| Uniform reachability | 26 | 11 / 3 | 11 / 13 | 7 → 14 |

All 131 input JSON objects were distinct. Two pairs of development rows repeated a mathematical question under dilation, `packing0/packing2` and `color0/color2`. Retaining the first representative gives **44 → 112 of 129**. The supported equivalence checks found no other duplicates. Dependence between generated instances limits statistical interpretation.

### Failures and costs

The original solver closed `crown5` and `path1`, where the new allocation failed. The graph solver's internal split depends on the full grant, so even its reported work at success does not predict success at a smaller grant. The native path solver used 8,329 units on `path1` and received 3,333 under the new policy. These losses remain in the frozen results. The older route is available through `ablate: ["laboratory"]`.

Other open rows were `add7`, `packing6`, `packing7`, `packing9`, `offset0`, `offset4`, `offset7`, `offset13`, `bipartite0`, `bipartite2`, `bipartite4`, `bipartite6`, `bipartite11`, `word4` and `path3`. The interval [37/56, 80/121] on `packing6` illustrates why a small gap receives no completion credit.

Python 3.12.14, SymPy 1.14.0 and SciPy 1.17.0 were used. Timings below are sums of per-case elapsed durations including search and a second explicit replay in a warmed interpreter. They exclude process startup, JSON transport to the interpreter and report rendering. Every accepted primary result also met the recorded 250 ms per-case criterion, on both runs. This is an observed cutoff. It is not a time guarantee.

| Work cap | Earlier / new closed | Earlier total ms, two runs | New total ms, two runs | Earlier / new logical work |
|---|---:|---:|---:|---:|
| 10,000 | 45 / 114 | 423, 416 | 963, 894 | 381,646 / 243,912 |
| 1,000 | 36 / 102 | 122, 128 | 201, 194 | 69,607 / 41,948 |

At 1,000 units the prospective count was 13 → 59. The smaller-budget losses were `cycle14` and `path9`. No conflicting accepted polarities or density values occurred in any comparison. At an exploratory 10 ms per-case cutoff the two primary runs yielded 43 and 44 earlier completions against 107 and 108 new completions. The new system used **more elapsed time overall**. Logical operations vary in cost. No host-token saving was measured. The primary certificates together occupied approximately 14 KB earlier and 34 KB now as compact JSON. Diagnostics add output. Use compact summaries when presenting results to a host.

### Ablations

Each row changes one setting at the primary budget. Differences can interact. For example, removing the sparse window route also removes its branch strengthening. The raw runner uses `without_fixed_allocation` and `without_uniform_quanta` as labels for passing those ablation flags, which select fixed policies.

| Setting | Development | Prospective | Total |
|---|---:|---:|---:|
| Full | 46 | 68 | 114 |
| Fixed half probe and equal work | 46 | 67 | 113 |
| Same probe, equal work across continuations | 46 | 68 | 114 |
| No original probe | 42 | 66 | 108 |
| No kernel substitution | 43 | 61 | 104 |
| No rooted separation | 46 | 66 | 112 |
| No fiber identity | 42 | 60 | 102 |
| No cyclic counterexample search | 43 | 60 | 103 |
| No sparse windows | 46 | 67 | 113 |
| No cyclic projections | 41 | 55 | 96 |
| No correlation elimination | 45 | 67 | 112 |
| No abstraction refinement | 46 | 64 | 110 |
| No modular invariant | 45 | 67 | 112 |
| No accelerated paths | 45 | 68 | 113 |

### Selection and transfer

At 800 shared units, the selection exercise tested all 24 permutations of four development questions. The adaptive policy closed 32 targets over these runs, equal rotation closed 32 and declared order closed 16. There were respectively 0, 4 and 12 orders yielding no result. Equal rotation completed both accessible questions more often. The sample covers a single small pool.

In a separate transfer test the source was a verified bound for the complete bipartite graph with shores of size three. The target was a nine-variable additive system. A fresh integral correspondence closed it in 35 units when the source was supplied. Cold search remained open at 100 units. Obtaining the source cost 336 units, so a one-off total saving does not follow. The source and the target are stored under `controls.transfer`.

### Independent checks and the open problem

Direct enumeration reconstructed all 11 additive refutations. For positive additive outcomes, 392 small cyclic subset tests searched for contradictions. Additional tests cover small distance graphs, mass-bounded transition systems, deliberately damaged receipts and repeated obligations. These exercises test implementation errors. The general arguments rely on the mathematical lemmas documented separately.

On the same [Erdős 60 example](../examples/inquiry54_erdos60.json), the baseline derived an auxiliary identity. The new version also found explicit constant and threshold certificates for a [restricted supersaturation theorem](ERDOS60-ENVELOPE.md). Both left the original text open. This pilot is separate from the 131 rows. The graph reduction was developed during implementation. Its arithmetic consequences are searched and checked by code. A separate [finite control](../benchmarks/deficit_results.json) tested the graph inequalities on all 352,716 labelled graphs of order seven with ten edges, including 11,340 clean odd neighborhoods. This is below the theorem threshold.

## Reproduce

Use the repository with its Git history and the optional SciPy dependency for the full comparison. Run the first command on an unpacked release to audit the saved certificates without solving the problems again.

```sh
python -B -m benchmarks.replay_laboratory
python -B -m benchmarks.deficit_oracle
python -B -m unittest discover -s tests -p test_laboratory.py
python -B -m benchmarks.research_compare f5d8e1985d64f5a26ff54ea979cb727885bffa29 /tmp/horizon-compare.json
```

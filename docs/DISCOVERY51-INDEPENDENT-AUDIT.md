# Independent audit of the FRONTIER 5.1 refactor

## Design and attribution

The auditor locked eight typed challenges and negative tests before inspecting the new solvers' outputs, not before seeing their intended mathematical contracts. This small, deliberately targeted study measures concrete functions, not research-level ability. The fixed input file is [discovery51_holdout_lock.json](../benchmarks/discovery51_holdout_lock.json), SHA-256 `f04bc7f1fb9cd8b009307f76015b56f9603e012126ace7164c880031227ed587`. Each trial allowed 4,096 logical work units and used the public RESEARCH and VERIFY commands in evaluation mode. The old comparison tree is `0ff5c4e7cb68ecc9212b5dd6992366b7bc465869`. Raw local times and results: [JSON](../benchmarks/discovery51_independent_results.json). Running code locally does not call Astra and does not measure host tokens.

| Outcome | Published 5.1 | Refactor | Refactor with targeted features withheld |
|---|---:|---:|---:|
| Termination proofs, three terminating word systems | 0/3 | 3/3 | 0/3 |
| False termination proofs, two cyclic controls | 0/2 | 0/2 | 0/2 |
| Exact finite marginal tables, three factor systems | 0/3 | 3/3 | 3/3 |
| Original-goal or certificate mutations rejected | n/a: no certificates | 18/18 | 9/9 |

For words, the ablation disables the order-sensitive invention route; for factor systems, it disables discovery of smaller/separable boundary functions but **not** the underlying variable elimination. The old version did not support this factor-packet interface. Thus the table does not say that old FRONTIER (or a human with a counting algorithm) could not have answered verbal versions. The new word proofs hold for every surrounding context, not just enumerated examples: the independent oracle expands the decrease as a sum of nonnegative products of context subsequence counts and verifies a strictly positive constant term. Exact brute-force coloring/assignment enumeration independently agrees with each factor output (729, 729 and 32 complete assignments, respectively).

**Two negative findings matter.** The old word solver abstains cheaply on the inverse-rule cycle (90 work); the updated fallback initially exhausted 4,096 units without proving termination. The very existence of that cycle is an independent reason never to claim termination, not an achievement of the ranking search. Also, smaller-boundary discovery costs more on *all three* held-out factor tasks than uncompressed variable elimination: 3,239 vs 2,801; 1,778 vs 1,553; 322 vs 272. These units measure the module's own instrumented operations, not universal computational costs. This evidence favors not paying for that optimization on small tasks absent a predicted return.

## Independent soundness checks

- Three altered items per positive candidate: change original goal/rules or data, and mutate the proof's invented computation/intermediate summary and final output. All rejected in this sample.
- 96 independently seeded five-atom Horn theories compared with all 32 valuations: 58 entailments and 38 countermodels agreed. Removing an originally assumed fact in 72 cases and resuming from the old checkpoint also agreed with exhaustive truth evaluation. A countermodel cannot serve as a positive lemma. The truth guarantee concerns the supplied theory; mathematical meaning of user-assigned propositional names or external truth of supplied implications is not inferred.
- Every two-distinct-rule subsystem among the 16 length-two binary word replacements (120 systems) was checked for actual cycles among the 16 length-four words. All 76 cyclic controls received no termination certificate. Of the remaining 44 systems, 26 received a certificate; for 18 the check was inconclusive. No cycle at length four proves nothing by itself about longer words.

## Runtime path and unsupported claims

A fresh interpreter opening the existing cross-domain rational comparison used to load the compressed source archive and `frontier.forge.learning51`. With the refactor, the independently instrumented query returned the same result, at the same 16 logical units, without opening that archive or importing any monitored ML package. This cold-kernel probe is neither a whole-repository I/O guarantee nor a whole-platform speed comparison.

No isolated three-way Astra / Astra + old harness / Astra + new harness run with matched inference budgets and provider-reported per-trial usage was available in this environment. Six development agents are not benchmark arms. Do not infer tokens saved, general mathematical amplification, resolution of an open Erdős problem, or independent scientific novelty from the deterministic results.

To reproduce with an unchanged old Git checkout:

```sh
python -B benchmarks/discovery51_independent.py --baseline /path/to/0ff5c4e7 --output /tmp/discovery-audit.json
python -B -m unittest discover -s tests -p test_discovery51_independent_truth.py
```

The integrity lock is checked on entry, both independent mathematical outcome checks use only the Python standard library, and no third-party network calls are made. Local elapsed times vary between runs.

## Post-audit regression, on exposed cases

Kept the pre-tuning JSON unchanged. After adding whole-word cycle replay,
the same two cyclic cases now give independently checked refutations in
four and two logical units. The six positive certificates still replay;
20/20 altered goals/certificates were rejected, counting two new cycle
receipt mutations. See [post-tuning receipt](../benchmarks/discovery51_post_tuning_results.json).
This is a regression on already inspected cases, not independent evidence
of the shortcut's performance distribution.

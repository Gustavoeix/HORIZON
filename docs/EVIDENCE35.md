# FRONTIER 3.5 finite combinatorics acceptance

**Scope:** exact orbit counts for specified finite graph actions. This is a
balanced-budget, CPU-local proof regression, not a host-model benchmark or an
open-problem solve. No training or provider inference is part of the run. The
explicit instances do not occur in the retained square/rotation method unit
tests. No claim is made that they are unavailable in a model's pretraining.

## Design and replay

```sh
PYTHONDONTWRITEBYTECODE=1 python benchmarks/research35_controls.py --protocol
PYTHONDONTWRITEBYTECODE=1 python benchmarks/research35_controls.py > research35-controls.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_research35_controls.py'
```

The protocol fixes the graph inputs, eligible verdict, budgets, arms and
repetitions, with digest
`8209652fac51cd379cd90861e6d79078ee9f07abe807a4e881502d1f92110c4c`.
It is a checked source lock, not an external preregistration. The direct
baseline enumerates legal labelings and explicitly grows each orbit under the
given generators, independently of Burnside's lemma. It also serves as an
exact reference run at a higher limit. The FRONTIER arm calls the public
`FRONTIER MATHEMATICAL METHODS` route. It compiles each permutation to a
fixed-point quotient and emits the Burnside certificate. A separate public
`FRONTIER VERIFY` call replays that certificate on the original labeled
graph, checking the generated action and all fixed counts. A numeric answer
without valid replay does not count as a FRONTIER success.

Both arms see the same submitted graph and conduct two repetitions at 4,096
and 65,536 work units, alternating order. A counted event is one submitted
candidate assignment or generator application. This is an operational
limit, not a claim that the algorithms have equal per-event cost. The
FRONTIER solver wall time includes its built-in replay; a further replay is
timed separately rather than counted in the discovery arm. Trusted metric:
actual local wall time, which can vary. The optional POSIX watchdog bounds
each solve/replay to four seconds in this benchmark. The disclosed benchmark
does not compare Astra/Baseline or report estimated model tokens.

## Recorded run

| Exact finite graph instance | Orbit count |
| --- | ---: |
| Independent sets with quota, dihedral 9-cycle | 3 |
| Proper colorings with quota, dihedral 8-cycle | 5 |
| Proper colorings, wreath action on three disjoint edges | 10 |
| Independent sets, 3-cube isometry group | 6 |
| Independent sets with quota, dihedral square grid | 3 |
| Proper colorings, independent part permutations of K3,3 | 18 |
| Three proper colors, wheel with an odd rim | 0 |
| Proper colorings of a path, up to reflection | 192 |
| Independent sets of a ladder with quota | 5 |

| Work cap | Direct orbits accepted | FRONTIER accepted | Direct median wall | FRONTIER median wall |
| ---: | ---: | ---: | ---: | ---: |
| 4,096 | 12/18 | 12/18 | 0.5790 ms | 2.3729 ms |
| 65,536 | 18/18 | 18/18 | 0.5701 ms | 3.4911 ms |

The high-budget median of the additional FRONTIER replay was 1.2628 ms.
There were no false verdicts or timeouts. The invalid-action fixture yielded
an exact edge-image obstruction, not a theorem verdict. A separate case
generated the full S5 action: the direct oracle found six orbits, while
FRONTIER correctly returned `open` when exceeding its supported group bound.
Substituting a different quota or mutating an orbit count invalidated the
original certificate. These bounded and invalid controls are outside the
comparative success denominators.

The procedure adds a genuinely checkable combinatorial capability. It does
not show an efficiency advantage over the specialized baseline; in this
recorded local run the baseline solved the same comparison cases faster.
Neither the result nor the nine fixtures justify generalization to novel
mathematical research, claims of improved search policy, or proof of any
Erdős conjecture.

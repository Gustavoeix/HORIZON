# PAIDEIA 3.5: verified continuation learning

This bounded research pilot learns **what to try next** on exact directed-reachability instances. It does not prove an arbitrary graph theorem, solve an open conjecture, or update a host LLM. All data used here are generated finite controls, not anonymous historical trajectories or external corpora.

## Training and replay contracts

- `FRONTIER PAIDEIA TRACE`: submit `instance` (finite simple directed graph with `n`, `source`, `target`, and `edges`), optional `mode` (forward, backward, balance) and `budget`. It returns the trace and its replay receipt.
- `FRONTIER PAIDEIA TRACE REPLAY`: submit the same instance, the exact `trace`, and its original budget. Separate verifier code recomputes each frontier's legal progress from the beginning. A meeting certificate must use only scanned edges; a negative result requires an independently checked closed set reconstructed from a sealed boundary. A prefix, budget exhaustion, or invalid trace does not refute anything. Every unit charges one edge scan or one exhausted-vertex seal. Independent proof replay and candidate ranking are not part of charged search work.
- `FRONTIER RESEARCH LEARN`: submit bounded `records` (each has `family`, `instance`, and optionally `trajectories`), plus optional `budget`, `epochs` and same-grant `base` weights. When `trajectories` are present, each entry is `{position,mode,trace}`. Replay must authenticate the full endpoint before the action gets credit; the declared continuation mode must agree with every actual step after the specified position. No caller-provided correctness labels are accepted. Absent supplied trajectories, it explicitly runs equivalent finite generated controls. Their origins are independently counted. Records outside this scope are rejected; there is no corpus auto-import, automatic learning or checkpoint deployment.
- `FRONTIER RESEARCH EVAL`: submit `base`, `support`, and independently decided `holdout` fixtures and a shared budget. Family tags and an anonymous directed-graph fingerprint are checked for overlap. Fingerprints are a conservative notation filter, not a semantic decontamination proof. Borrowed motifs can still occur; these designed sizes and structural variants are not a scientific independent benchmark.

The mechanism is a **semi-Markov continuation-value learner** over whole options: take a side's frontier forward, backward, or by the simpler balanced work estimate. For generated examples it tests all three continuations from the initial state and, where possible, again from the same four-step prefix. Those are actual replayed counterfactual branches, not labels inferred from the eventual proof. A terminal path/cut earns discounted credit by budgeted work remaining to closure; a full exhausted continuation earns zero operator utility without becoming a negative theorem. The learned choice is reranked at four-step windows using current frontier sizes, queued edge work, accumulated reached vertices and remaining grant. A recorded crossing arc invalidates closing the current boundary prematurely; processing it changes the next decision state. “Warm replan” arms use additional, separated support observations, frozen through evaluation.

## Fixed development evidence

```sh
python -B -m unittest tests.test_research_paideia35 -v
python -B - <<'PY'
import json
from tests.test_research_paideia35 import fixtures
from logos.research_paideia import compare
print(json.dumps(compare(*fixtures()),sort_keys=True))
PY
```

Base training replayed 72 complete continuations: 66 yielded exact terminal certificates, and 6 exhausted their grants. Support replayed another 48: 32 terminal certificates and 16 exhausted grants. Across the two splits, 60 continuations began after a previously verified four-step prefix. The fixed heldout contains 12 finite cases; every arm has 36 logical units per case.

| Arm | Exact certificates | Charged work | Declared mode switches |
|---|---:|---:|---:|
| Fixed forward | 6/12 | 282 | 0 |
| Fixed balanced | 12/12 | 132 | 0 |
| Cold, choose only once | 12/12 | 132 | 0 |
| Cold, replan | 12/12 | 132 | 0 |
| Warm, replan | 12/12 | 132 | 5 |

A learned continuation state can switch strategy and retain exact proof evidence, but this controlled test shows **no advantage over the simple balanced heuristic**. No result here establishes a gain on open or difficult theorems, mathematical transfer, autonomous conjecture solving, or token efficiency.

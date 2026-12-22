# ATLAS · A research map for one conjecture

For local citation graphs linked to first-order proof obligations and conditional Crossref lookup, see [recursive discovery](DISCOVERY.md).

**Explicit activation only.** `HORIZON ATLAS ACTIVATE` runs one request and leaves ATLAS off afterward. Supply the packet as JSON on stdin using the trailing dash shown below. The previous unguarded commands are disabled. PLAN, READ, LITERATURE, SHOW, STATUS and ROLLBACK require the same activation prefix. Normal PRISM and APEX commands never launch this workflow. Direct internal Python functions are available for development and tests.

[Read source mathematics, generate auxiliary models and discover sharp inequalities](PRISM-THEORY.md).

Begin with the precise statement, its domain and quantifiers. Preserve the original wording while revising individual routes. A typed target is optional. Without a target the host can organize evidence and test lemmas, but the conjecture stays open.

For structured proof arguments, cross-domain transfer and recursive DOI traversal, see [relational research](RELATIONAL-RESEARCH.md). The example uses explicitly formalized articles. A positive source audit alone cannot establish a target lemma.

## First investigation

```sh
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE PLAN' '{"conjecture":"Does the cost depend only on the endpoints?"}'
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE' - < examples/atlas-network.json
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE' - < examples/atlas-path.json
```

The [network](../examples/atlas-network.json) has two competing reductions and a shared gap. The linear candidate fails, making the cheapest remaining route **more** expensive (2 to 5). The quadratic result then reduces it to 1. The observed one-step examples leave the bridge unverified. The [typed version](../examples/atlas-path.json) specifies the full polynomial problem, so a certificate can be checked directly on both moves.

## LENS and the literature

PLAN creates an offline reading agenda for uncovered facets. It includes prior proofs and failed approaches, equivalents, four types of reformulation, invariants, applicable theorems, special cases, generalizations, counterexamples, cross-field links and obstacles. It runs zero mathematical searches.

Only the separate LITERATURE command sends the supplied public query strings to Crossref. Use up to six strings and 50 results per string. Keep private conjectures local.

```sh
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE LITERATURE' '{"queries":["polynomial invariants dynamical systems"],"limit":5}'
```

Copy the returned records into the request's `catalog` array or use the Python interface.

```python
from horizon.harness import invoke
import json
from pathlib import Path
q = json.loads(Path("examples/atlas-network.json").read_text())
papers = invoke("ATLAS ACTIVATE LITERATURE", {"queries":["polynomial invariants dynamical systems"]})
q["catalog"] = papers["records"]
plan = invoke("ATLAS ACTIVATE PLAN", q)
print(plan["literature"]["leads"])
```

LENS ranks title overlap and retains up to 20 distinct leads. Records can include referenced DOIs. A failed query is reported separately. Check the full paper, identify the theorem number, exact assumptions and gaps before adding a source note. Each source has a URL or locator, facet, note and linked IDs. Only links to declared routes, generated restrictions or the target survive filtering. Coverage counts annotations, never completeness of the literature. No automatic reading of full papers or guarantee of novelty.

## Contract and evidence

- Supply up to 512 hypotheses with unique IDs, up to 256 alternative routes and up to 500 source notes. Each route needs every listed ID. Earlier IDs in `requires` must be proved before search. Reuse the same ID for a shared lemma. These edges control scheduling only.
- A hypothesis may have a native `problem`, a statement, a facet, an estimated positive integer `cost` and a heuristic success percentage `chance` from 1 to 100. Defaults are 1 and 50. Use `target` for an independently checkable end goal. The host specifies how its prose maps to mathematical contracts.
- `proved` and `refuted` require native replay. `experimental` means a supplied positive report with protocol and observations. It is unverified. Other claims remain `conjectural`. A rejected witness, timeout or incomplete search provides no negative evidence. Even a ready conditional route leaves a prose question open.
- For polynomial path sums, ATLAS looks for pairs of identical transitions with incompatible costs. It also generates branch and degree restrictions for multivariate, multi-branch problems. Degree growth bounds remove implausible trials. Every candidate transfer requires replay on the whole target. One failed transfer triggers direct fallback. For `all_of`, distinct child contracts are scheduled once and their positive certificates must pass conjunction replay. Other native problems can be supplied as jobs. General-purpose invention of lemmas from prose remains host-assisted.
- The logical budget counts scheduler dispatches, reported constructor work, conservatively forfeited grants and explicit replay or conflict checks. It excludes planning, retrieval, internal verifier operations, I/O and process startup. Defaults are 10,000 units, 1,000 per search, 12 attempts and 20 worker seconds. The native packet limit of 256,000 bytes can bind before the item counts. Use smaller batches for large certificates.

## What changed after each check?

ATLAS removes refuted paths, subtracts verified obligations, drops supersets of cheaper residual paths and recomputes the intersection of remaining paths. The cheapest residual cost is a planning proxy. A missing path has undefined cost. The trace shows changes, including negative ones, and actual logical work charged. For pure target searches consult the terminal verdict and work instead of route costs.

For an eligible lemma the priority is the estimated success probability times the decrease in cheapest residual cost if proved, plus the estimated failure probability times the fraction of routes eliminated if refuted, divided by cost. The implementation scales this by 100. These weights are heuristic. Cached certificates and exact conflict checks have priority. Generated trials use success weight divided by trial cost. After three steps without a cheaper route or fewer paths, the default policy falls back to the target or stops. Set `patience`, `attempts`, `budget`, `per_check`, `seconds` and `direct_cost` to control the tradeoff. Compare `policy: "gain"` with `"direct"` for a typed target or `"declared"` for input ordering.

## Reuse

The default is stateless. Supply a previous report's `evidence` map to replay certificates by canonical contract digest. With `learn: true`, the local SQLite store under `.frontier` saves a snapshot and offers the last report's certificates on the same statement and target. Resubmit the current graph and notes. Only evidence used in the new report carries forward. Use `HORIZON ATLAS ACTIVATE SHOW` with the returned `snapshot` ID for historical inspection. Evaluation forbids learning and bypasses the local store. For clean controls omit caller-supplied evidence too.

[Paired measurements](../BENCHMARKS.md) · [Implementation](../horizon/atlas.py) · [Regression tests](../tests/test_atlas.py)

# PENTASYNTHESIS in HORIZON

[PENTASYNTHESIS](https://github.com/Gustavoeix/PENTASYNTHESIS) is a separate
Python package. The optional extra pins the reviewed 0.3.0 revision. Core
HORIZON commands work without the package. Use a Python 3.11+ environment
with Git available for the optional install.

```sh
python -m pip install '.[pentasynthesis]'
python -B -m horizon.harness 'HORIZON CHECK'
python -B -m horizon.harness 'HORIZON PENTASYNTHESIS CHECK'
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/pentasynthesis.json
```

Use a separate typed request for a finite subproblem of a directed inquiry.
Select the engine explicitly. The adapter uses the existing bounded worker,
accepts an optional seconds limit of 1 to 120 (default 30), and leaves
inquiry checkpoints, learning, ATLAS and network access untouched. A missing
installation produces unavailable. A timeout cannot exclude any case.

## Replay against the original statement of the finite question

```python
from horizon.harness import invoke

request = {
    "engine": "pentasynthesis",
    "problem": {"kind": "erdos261", "origin": 42, "horizon": 100}
}
report = invoke("HORIZON RESEARCH", request)
if report["status"] != "finite_result":
    raise RuntimeError(report)
certificate = report["certificate"]
audit = invoke("HORIZON VERIFY", {**request, "certificate": certificate})
assert audit["accepted"] is True
assert certificate["result"]["steps"] == 100
assert report["text_status"] == "open"
```

The direct aliases HORIZON PENTASYNTHESIS and HORIZON PENTASYNTHESIS VERIFY
take the same packets and permit omitting engine. Supply the original problem
independently, never by trusting a proposed certificate. The same certificate
works with the standalone verifier. Inspect direction.obstacle before deciding
how to lift any result back to the research question.

## Available finite tasks

| Kind | Input | Meaning |
|---|---|---|
| erdos261 | origin, horizon | Shortest representation or exclusion within that horizon |
| erdos647 | origins, costs | Sampled divisor violations in up to eight positions |
| moments | support, costs | Minimal weighted moment order, two opposing laws when positive, and a sufficient formula |
| automaton | transitions, start, accept | Minimal quotient, reachability and shortest word |

For the [example](../examples/pentasynthesis.json), inspecting one individual row
requires two coordinates to identify zero. For arbitrary distributions on the
declared support, single-coordinate means suffice. Check the returned
obstruction and support before inferring anything about a larger domain.

The [independent input contracts](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/38187aae584e83af67c8e9399c001f29eff6b0f0/README.md)
specify the bounds and [proof arguments](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/38187aae584e83af67c8e9399c001f29eff6b0f0/docs/RESULTADOS.md).
A finite packet is never a PRISM proof of the enclosing conjecture.

## Experimental discovery for binary recurrences

The [discovery example](../examples/pentasynthesis-discovery.json) requests a
composition law for counting ordered 01 subsequences, then an exact averaging
plan for 31 independently selectable bits. A direct certificate gives a
minimal associative rational algebra with linear readout for all binary words
of the supplied recurrence. A lifted certificate changes the observable.
Its algebra and dimension claim refer to the exponent only. The parent
conjecture remains open in both cases.

```python
from pathlib import Path
from horizon.harness import invoke
import json

request = json.loads(Path("examples/pentasynthesis-discovery.json").read_text())
result = invoke("HORIZON RESEARCH", request)
assert result["status"] == "recurrence_result"
assert result["text_status"] == "open"
assert result["interaction"]["degree"] == 2
assert len(result["plan"]["masks"]) == 32
request.pop("search")
replay = dict(request, certificate=result["certificate"], plan=result["plan"])
assert invoke("HORIZON VERIFY", replay)["accepted"]
```

Optional search settings are seed, rounds and reuse (a previous direct
program). They control proposals only. Omit them when verifying. The default
seed is random and returned in search_trace. An open search has no proof.
Use edits to request the exact interaction profile over arbitrary contexts
and repetitions of those pairs. Add width to request an averaging plan.
A nonzero stable space proves unbounded interaction order over that family.
A plan is optional and applies only after verification against the intended
edits and width. To check the recurrence alone, send only problem, certificate
and engine. Never apply a law for an exponent to the raw observable.

Read the [full algorithm and limits](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/38187aae584e83af67c8e9399c001f29eff6b0f0/docs/DESCOBERTA.md)
for common identities, plan execution and proofs.

## Evolutionary search for polynomial induction

Use [the prefix example](../examples/pentasynthesis-swarm.json) to test
discovery and independent replay in the optional worker.

```sh
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/pentasynthesis-swarm.json
```

```python
from horizon.harness import invoke
from pathlib import Path
import json

request = json.loads(Path("examples/pentasynthesis-swarm.json").read_text())
response = invoke("HORIZON RESEARCH", request)
assert response["status"] == "swarm_result"
assert response["outcome"] == "proved"
assert response["text_status"] == "open"
task = {"engine": "pentasynthesis", "problem": request["problem"]}
audit = invoke("HORIZON VERIFY", dict(task, certificate=response["certificate"]))
assert audit["accepted"]
```

The result covers the encoded identity for every integer parameter assignment
and finite transition sequence. In this case the proof discovers a = n + k.
The representation question still requires existence of a suitable word.
A refuted outcome supplies a replayable counterexample to the typed claim.
An open response carries no proof. A verified refutation is still a refutation.

Search accepts steps, active, budget, fuel, seed, exhaustive, economy, scripts,
resume and with_state. The brief budget counts bytes in compact JSON only.
Keep the certificate outside the model context when the host can verify it
directly. The full trace is available in the standalone package. An explicit
with_state request returns a bounded checkpoint when it fits in the worker
envelope. Pass that object as search.resume with the same problem to continue
in a new batch. The bridge does not persist mission state.

For transfer, replace the search field with a top-level method produced by
the standalone distill command. For example, the prefix program
`{"order":0,"moves":[[0,0]]}` regenerates one auxiliary invariant by a
residual calculation. A failed method leaves the new research question open.
In every case, VERIFY takes the original typed problem and the resulting
certificate without any search or method fields.

See the pinned [guide](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/38187aae584e83af67c8e9399c001f29eff6b0f0/docs/SWARM.md),
[proof argument](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/38187aae584e83af67c8e9399c001f29eff6b0f0/docs/INDUCTION.md)
and [experiments](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/38187aae584e83af67c8e9399c001f29eff6b0f0/docs/EXPERIMENTS.md).

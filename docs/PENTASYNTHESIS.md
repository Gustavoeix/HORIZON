# PENTASYNTHESIS in HORIZON

[PENTASYNTHESIS](https://github.com/Gustavoeix/PENTASYNTHESIS) is a separate
Python package. The optional extra pins the reviewed 0.1.0 revision. Core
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

The [independent input contracts](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/7e08aa8655ebe2c19e0d46a0a6b8745c8206f487/README.md)
specify the bounds and [proof arguments](https://github.com/Gustavoeix/PENTASYNTHESIS/blob/7e08aa8655ebe2c19e0d46a0a6b8745c8206f487/docs/RESULTADOS.md).
A finite packet is never a PRISM proof of the enclosing conjecture.

"""Development controls for witness construction. No host or library access."""
import json
from itertools import combinations, product
from pathlib import Path

from frontier.forge import engine, metasynthesis
from horizon.harness import invoke


def finite_control(operator):
    # Independently interpret just the returned coloring operator.
    parameter, = operator["parameters"]
    def interpret(t, v, family):
        if t == parameter:
            return family
        name, arg = t
        value = interpret(arg, v, family)
        if name == "membership":
            return [int(bool(cut & (1 << v))) for cut in value]
        if name == "binaryIndex":
            return int("".join(map(str, value)), 2)
        raise ValueError("unexpected operator")
    edges = list(combinations(range(4), 2))
    valid = invalid = 0
    for cuts in product(range(16), repeat=2):
        colors = [interpret(operator["expression"], v, cuts) for v in range(4)]
        if any(not 0 <= c < 4 for c in colors):
            raise ValueError("out of palette")
        for mask in range(64):
            graph = [edge for j,edge in enumerate(edges) if mask & (1 << j)]
            separates = all(any(((cut >> x) ^ (cut >> y)) & 1 for cut in cuts) for x,y in graph)
            proper = all(colors[x] != colors[y] for x,y in graph)
            if separates != proper:
                raise AssertionError("unexpected coloring")
            valid += int(separates)
            invalid += int(not separates)
    return dict(separating=valid, nonseparating=invalid, disagreements=0)


def report():
    root = Path(__file__).resolve().parents[1]
    request = json.loads((root / "examples/prism-metasynthesis.json").read_text())
    p = request["prism"]
    r = invoke("HORIZON RESEARCH", request)
    cert = r["certificate"]
    replay = invoke("HORIZON VERIFY", dict(prism=p, certificate=cert))
    if not replay["accepted"]:
        raise AssertionError("replay failed")
    plain = engine.research(p, budget=request["budget"], evaluation=True, ablate={"synthesis"})
    missing = dict(p, facts=p["facts"][:-1])
    open_result = engine.research(missing, budget=request["budget"], evaluation=True)
    fresh = dict(p, facts=[["separates", x, "cuts"+x, "d"] for x in "ABC"],
                 goal=["colors", ["union","A",["union","B","C"]], ["pow2","d"], "?answer"])
    fold = metasynthesis.fold(p, cert["receipt"], fresh, [[0], [[1],[2]]])
    verdict = metasynthesis.verify(fresh, fold)
    if not verdict["accepted"] or open_result["status"] != "open":
        raise AssertionError("control failed")
    return dict(input=request, certificate=cert, replay=replay,
                costs={k:r[k] for k in ("work","construction_work","primitive_work","trial_work")},
                without_synthesis=dict(work=plain["work"], steps=plain["replay"]["checked_steps"]),
                withheld_fact=dict(status=open_result["status"], residual=open_result["residual"]),
                transfer=dict(problem=fresh, receipt=fold, replay=verdict),
                finite_control=finite_control(replay["theory"]["operators"][0]))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, ensure_ascii=False))

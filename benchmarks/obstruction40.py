"""Bounded obstruction search and positive certificate."""

from itertools import combinations
from tempfile import TemporaryDirectory
from frontier.harness import invoke
import json


def obstruct(n, s):
    # Translation and bipartition let us root every cycle at left zero.
    edges = [{(i + x) % n + n for x in s} for i in range(n)] + [
        {(i - x) % n for x in s} for i in range(n)
    ]

    def extend(path):
        if len(path) in (4, 8) and 0 in edges[path[-1]]:
            return True
        return len(path) < 8 and any(
            extend(path + [j]) for j in edges[path[-1]] - set(path)
        )

    return not extend([0])


def run():
    out = {}
    with TemporaryDirectory() as root:
        for reuse, guidance in [(False, False), (True, False), (True, True)]:
            x = invoke(
                "THEORY",
                dict(steps=500, full=True, reuse=reuse, guidance=guidance),
                root,
            )
            r = x.pop("run")
            x["reused_nodes"] = sum(e.get("reused", False) for e in r["events"])
            out[str((reuse, guidance))] = x
            if not reuse:
                invoke("ADMIT THEORY", dict(checkpoint=x["checkpoint"]), root)
                cert = dict(proof=r["proof"], lengths=r["lengths"])
    for n in range(3, 31):
        for a, b in combinations(range(1, n), 2):
            if obstruct(n, [0, a, b]):
                out["obstruction"] = invoke(
                    "SPECIALIZE THEORY", dict(cert, order=n, shifts=[0, a, b])
                )
                out["shifts"] = [0, a, b]
                graph = out["obstruction"]["graph"]
                edges = [tuple(e) for e in graph["edges"]]
                directed = edges + [(v, u) for u, v in edges]
                transitions = {
                    e: [g for g in directed if e[1] == g[0] and e[0] != g[1]]
                    for e in directed
                }
                from collections import Counter

                traces = {4: 0, 8: 0, 16: 0}
                for start in directed:
                    counts = Counter([start])
                    for k in range(1, 17):
                        next_counts = Counter()
                        for e, c in counts.items():
                            for g in transitions[e]:
                                next_counts[g] += c
                        counts = next_counts
                        if k in traces:
                            traces[k] += counts[start]
                if traces[4] or traces[8]:
                    raise ArithmeticError
                out["nonbacktracking_traces"] = traces
                return out
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

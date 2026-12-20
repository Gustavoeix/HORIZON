"""Generate restricted scoring functions. Evaluate on historical pairs of observed routes."""

from .store import require, sha
from .hive import jobs

BASE = dict(weights=1, prompt="Return evidence with scope.")


def source(p):
    w = p["weights"]
    require(type(w) == int and 0 <= w <= 8)
    return f"def priority(base,rate,cost):\n    return (base + {w} * rate) / cost\n"


def evaluate(s):
    rows = []
    for k, j in sorted(jobs(s).items(), key=lambda p: p[1].get("order", 0)):
        if j["state"] != "COMPLETED":
            continue
        d = j["spec"]
        row = s["m:" + j["result"]]
        if row:
            rows.append((d, j["spent"], row["status"] in ("verified", "audited")))
    old = s["policy"]
    new = dict(
        weights=old["weights"] % 8 + 1,
        prompt="Include hypotheses, replay and first obstruction.",
    )
    tests = []
    history = {}
    for d, c, ok in rows:
        key = (d["role"], d["domain"], d["strategy"])
        a, b = history.get(key, (0, 0))
        tests.append(
            (
                [
                    d.get("relevance", 1) + d.get("closure", 1) + d.get("progress", 0),
                    (a + 1) / (b + 2),
                    d["cost"] * (1 + d.get("overlap", 0)),
                ],
                int(ok) / max(1, c),
                d["domain"],
            )
        )
        history[key] = (a + ok, b + 1)

    def run(p):
        ns = {}
        exec(source(p), {"__builtins__": {}}, ns)
        f = ns["priority"]
        require(f(1, 1, 1) > f(1, 1, 2) and f(2, 0, 1) > f(1, 0, 1))
        return sum(
            (f(*a) - f(*b)) * (u - v) > 0
            for i, (a, u, t) in enumerate(tests)
            for b, v, r in tests[:i]
            if r == t and u != v
        )

    scores = [run(old), run(new)]
    report = dict(
        old=old,
        new=new,
        code=source(new),
        regression=tests,
        scores=scores,
        decision="review" if scores[1] > scores[0] else "rejected",
        failures={x: s[x] for x in s if x.startswith("fail:")},
    )
    key = sha(report)
    report = s.setdefault("candidate:" + key, report)
    return dict(id=key, **report)

"""Independent restricted audit. From repository root: python -B -m benchmarks.audit_horn_search

Before execution the reviewer fixed 100 seeded acyclic Boolean Horn tasks, width 2,
and 16 node expansions. This is not an unseen research problem or host benchmark.
"""
import json
from collections import Counter
from itertools import product
from random import Random
from types import SimpleNamespace
from logos.search import explore, check

def val(t, truth):
    if type(t) is str:
        return truth[t]
    op, a, b = t
    if op == "and":
        return val(a, truth) and val(b, truth)
    if op == "implies":
        return not val(a, truth) or val(b, truth)
    raise ValueError(t)

def data(seed):
    rng = Random(20270101 + seed)
    vs = tuple("v"+str(i) for i in range(9))
    rules = []
    for _ in range(14):
        j = rng.randrange(1,9)
        a = rng.choice(vs[:j])
        if j > 1 and rng.random() < .45:
            a = ("and", a, rng.choice(vs[:j]))
        rules.append(("implies", a, vs[j]))
    ctx = tuple(dict.fromkeys((vs[0], *rules)))
    entailed = all(not all(val(c, dict(zip(vs,m))) for c in ctx) or m[-1]
                   for m in product([False,True], repeat=9))
    return SimpleNamespace(gamma=ctx, G=(vs[-1],)), entailed

def audit():
    counts = Counter()
    for i in range(100):
        s, truth = data(i)
        hits = []
        for h in ["legacy","structural"]:
            r = explore(s, {"algorithm":"beam", "width":2, "search_heuristic":h},16)
            hit = check(s,r)
            if ("path" in r) != hit or (hit and not truth):
                raise AssertionError((i,h))
            hits.append(hit)
        counts[(truth, *hits)] += 1
    return {"family":"synthetic acyclic Boolean rules, single generator, untrained",
            "first_seed":20270101, "cases":100, "atoms":9, "rule_draws":14,
            "beam_width":2, "max_expansions":16, "truth_oracle":"Boolean assignments",
            "outcomes":[{"entailed":t,"legacy_closed":a,"structural_closed":b,
                         "count":n} for (t,a,b),n in sorted(counts.items())],
            "limitations":["same grammar as tested search","uncontrolled CPU/token cost",
                           "not evidence on open mathematics or host usefulness"]}
if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))

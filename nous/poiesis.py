"""Predicate invention and exact inductive strengthening over finite systems."""

from collections import Counter

from .logic import nodes, subst, term


def concepts(problem):
    l, r = term(problem["lhs"]), term(problem["rhs"])
    counts = Counter(t for root in (l, r) for _, t in nodes(root))
    common = [t for t, n in counts.items() if n > 1 and isinstance(t, tuple)]
    name = "Aux"
    while name in counts:
        name += "_"
    if not common:
        return {}
    best = max(common, key=lambda t: (counts[t] - 1) * (sum(1 for _ in nodes(t)) - 1))

    def compress(x):
        if x == best:
            return name
        return tuple(map(compress, x)) if isinstance(x, tuple) else x

    forms = list(map(compress, (l, r)))
    if [subst(t, {name: best}) for t in forms] != [l, r]:
        raise ArithmeticError()
    return dict(definition={name: best}, forms=forms)


def induction(states, edges, initial, safe):
    # states are feature maps with integer coordinates. IDs are strings.
    universe = set(states)
    init = set(initial)
    safe = set(safe)
    if (
        not init
        or not init <= universe
        or not safe <= universe
        or any(a not in universe or b not in universe for a, b in edges)
    ):
        raise ValueError("system")
    candidates = {"goal": safe}
    keys = sorted(states[next(iter(init))])
    for k in keys:
        vals = [states[i][k] for i in init]
        for op, value in [("min", min(vals)), ("max", max(vals))]:
            candidates[f"{k}:{op}:{value}"] = {
                i
                for i, s in states.items()
                if (s[k] >= value if op == "min" else s[k] <= value)
            }
        for j in keys:
            if j == k:
                continue
            candidates[f"{k}<={j}"] = {i for i, s in states.items() if s[k] <= s[j]}
            delta = states[next(iter(init))][k] - states[next(iter(init))][j]
            candidates[f"{k}-{j}={delta}"] = {
                i for i, s in states.items() if s[k] - s[j] == delta
            }
    candidates = {k: v for k, v in candidates.items() if init <= v and v != universe}
    rejected = {}
    while True:
        inv = universe.intersection(*candidates.values())
        bad = {b for a, b in edges if a in inv and b not in inv}
        if not bad:
            break
        for k, v in list(candidates.items()):
            if bad - v:
                rejected[k] = sorted(bad - v)
                del candidates[k]
    reachable = {i: [i] for i in init}
    while True:
        n = len(reachable)
        for a, b in edges:
            if a in reachable and b not in reachable:
                reachable[b] = reachable[a] + [b]
        if len(reachable) == n:
            break
    witness = next((path for i, path in reachable.items() if i not in safe), None)
    # Greedy deletion preserves closure and the actual goal.
    if inv <= safe:
        for k in list(candidates):
            trial = universe.intersection(*(v for j, v in candidates.items() if j != k))
            if trial <= safe and all(a not in trial or b in trial for a, b in edges):
                del candidates[k]
                inv = trial
    else:
        inv = set(reachable)
        candidates = {}
    return dict(
        status="refuted" if witness else "proved",
        invariant=sorted(inv),
        lemmas=sorted(candidates),
        rejected=rejected,
        counterexample=witness,
        method="inductive" if candidates else "reachability",
    )


def validate_finite(p, r):
    inv = set(r["invariant"])
    if r["status"] == "proved":
        return set(p["initial"]) <= inv <= set(p["safe"]) and all(
            a not in inv or b in inv for a, b in p["edges"]
        )
    path = r["counterexample"]
    return (
        path[0] in p["initial"]
        and path[-1] not in p["safe"]
        and all([a, b] in p["edges"] for a, b in zip(path, path[1:]))
    )

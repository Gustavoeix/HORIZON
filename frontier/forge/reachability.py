"""Uniform existence of a finite path to zero under guarded translations.

A word enabled at e_i lifts to e_i+z with exactly the same residual z.
Learn words replacing each unit by a multiset of earlier units. This
well-founded order applies to chosen words, not arbitrary individual moves.
"""
from collections import deque

from .logic import Fuel, Limit, need

MAX_WORD = 32
MAX_STATES = 4096
SCOPE = "For every vector in N^d there exists a finite enabled path to zero."


def _parse(problem):
    need(set(problem) == {"kind", "moves"} and problem["kind"] == "uniform_reachability",
         "expected guarded translations with target zero")
    moves = problem["moves"]
    need(type(moves) is list and 1 <= len(moves) <= 32, "provide 1..32 moves")
    rules = []
    for m in moves:
        need(type(m) is dict and set(m) == {"guard", "delta"}, "explicit guard and delta required")
        g, step = m["guard"], m["delta"]
        need(type(g) is list and type(step) is list and 1 <= len(g) == len(step) <= 8,
             "expected vectors of dimension 1..8")
        need(not rules or len(g) == len(rules[0][0]), "inconsistent dimension")
        need(all(type(x) is int and x.bit_length() <= 32 for x in g + step), "exact bounded integers required")
        need(all(a >= 0 and a + b >= 0 for a, b in zip(g, step)), "move leaves the nonnegative orthant")
        rules.append((tuple(g), tuple(step)))
    return len(rules[0][0]), rules


def _unit(d, i):
    return tuple(int(i == j) for j in range(d))


def _trap(d, rules, fuel):
    # Remove coordinates that cannot belong to any persistent support.
    live = set(range(d))
    while live:
        for g, delta in rules:
            fuel.take()
            if any(g[i] for i in live) and not any(g[i] + delta[i] for i in live):
                live -= {i for i in live if g[i]}
                break
        else:
            return sorted(live)


def _macro(d, pending, rules, fuel):
    # Interleave the searches: one unbounded ascending branch must not
    # starve a short replacement for a different coordinate.
    seen = {i: {_unit(d, i)} for i in pending}
    queue = deque((i, _unit(d, i), []) for i in sorted(pending))
    while queue:
        i, x, path = queue.popleft()
        for j, (guard, step) in enumerate(rules):
            fuel.take()
            if not all(a >= b for a, b in zip(x, guard)):
                continue
            y = tuple(a + b for a, b in zip(x, step))
            if not any(y[k] for k in pending):
                return {"axis": i, "word": path + [j]}
            if len(path) + 1 < MAX_WORD and len(seen[i]) < MAX_STATES and y not in seen[i]:
                seen[i].add(y)
                queue.append((i, y, path + [j]))


def _counter(rules, fuel):
    """After the support check, some move drains b units at guard b."""
    fuel.take(len(rules))
    steps = [d[0] for g, d in rules]
    for i, (g, d) in enumerate(rules):
        if g[0] == 1 and d[0] == -1:
            return dict(kind="counter_runs", runs=[[i, 1]])
    pump = next((i for i, (g,d) in enumerate(rules) if g[0] <= 1 and d[0] > 0), None)
    if pump is None:
        return dict(kind="fixed_unit")
    drain = next(i for i, (g,d) in enumerate(rules) if g[0] and g[0] == -d[0])
    b = -steps[drain]
    # Maintain a representation of the gcd modulo b. Euclidean division
    # reduces both coefficient rows modulo b, including for negative moves.
    h, coeff = b, [0]*len(rules)
    for i, delta in enumerate(steps):
        t = delta % b
        row = [int(j == i) for j in range(len(rules))]
        while t:
            fuel.take()
            q, rem = divmod(h, t)
            coeff, row = row, [(x-q*y) % b for x,y in zip(coeff,row)]
            h, t = t, rem
    if h > 1:
        return dict(kind="invariant_modulus", modulus=h)
    counts = [(-v) % b for v in coeff]
    # Lift above every guard and all negative costs, preserving residue.
    height = max(g[0] for g, _ in rules) + sum(max(0, -d)*n for d,n in zip(steps, counts))
    total = steps[pump]*b
    repetitions = b*((height+total-1)//total)
    end = 1 + repetitions*steps[pump] + sum(n*d for n,d in zip(counts,steps))
    runs = [[pump, repetitions]] + [[i,n] for i,n in enumerate(counts) if n] + [[drain, end//b]]
    return dict(kind="counter_runs", runs=runs)


def _check_counter(rules, c):
    if c["kind"] == "fixed_unit":
        need(set(c) == {"kind"} and all(g[0] > 1 or d[0] == 0 for g,d in rules))
        return dict(accepted=True, polarity="refutation", scope=SCOPE, counterexample=[1])
    if c["kind"] == "invariant_modulus":
        m = c["modulus"]
        need(set(c) == {"kind", "modulus"} and type(m) is int and 1 < m < 2**32
             and all(d[0] % m == 0 for _,d in rules))
        return dict(accepted=True, polarity="refutation", scope=SCOPE, counterexample=[1])
    need(set(c) == {"kind", "runs"} and type(c["runs"]) is list and 1 <= len(c["runs"]) <= 34)
    x = 1
    for run in c["runs"]:
        need(type(run) is list and len(run) == 2)
        i, n = run
        need(type(i) is int and 0 <= i < len(rules) and type(n) is int and 0 < n < 2**128)
        g, delta = rules[i]
        need(min(x, x + (n-1)*delta[0]) >= g[0], "disabled move in run")
        x += n*delta[0]
    need(x == 0, "the unit was not drained")
    return dict(accepted=True, polarity="proof", scope=SCOPE)


def discover(problem, *, budget):
    fuel = Fuel(budget)
    pending = set()
    macros = []
    try:
        d, rules = _parse(problem)
        pending.update(range(d))
        trap = _trap(d, rules, fuel)
        if trap:
            return dict(work=fuel.used, certificate=dict(kind="persistent_support", trap=trap))
        if d == 1:
            cert = _counter(rules, fuel)
            return dict(work=fuel.used, certificate=cert)
        while pending:
            m = _macro(d, pending, rules, fuel)
            if m is None:
                raise Limit("no descending word found within the word and state bounds")
            macros.append(m)
            pending.remove(m["axis"])
        return dict(work=fuel.used, certificate=dict(kind="unit_reductions", macros=macros))
    except (ValueError, KeyError, TypeError) as exc:
        return dict(work=fuel.used, certificate=None, reason=str(exc)[:180],
                    unresolved_axes=sorted(pending))


def verify(problem, c):
    """Replay words and guards directly. No search result or claimed rank is trusted."""
    d, rules = _parse(problem)
    need(type(c) is dict, "missing certificate")
    if d == 1 and c.get("kind") in ("counter_runs", "fixed_unit", "invariant_modulus"):
        return _check_counter(rules, c)
    if c.get("kind") == "persistent_support":
        need(set(c) == {"kind", "trap"}, "invalid support")
        trap = c["trap"]
        need(type(trap) is list and 1 <= len(trap) <= d and
             all(type(i) is int and 0 <= i < d for i in trap) and trap == sorted(set(trap)),
             "invalid support")
        for g, step in rules:
            # Minimum output support mass when the input mass is positive.
            # If the guard has zero mass, at least one extra unit is present.
            need(max(1, sum(g[i] for i in trap)) + sum(step[i] for i in trap) >= 1,
                 "support can vanish")
        return dict(accepted=True, polarity="refutation", scope=SCOPE,
                    counterexample=list(_unit(d, trap[0])))
    need(set(c) == {"kind", "macros"} and c["kind"] == "unit_reductions", "wrong proof rule")
    need(type(c["macros"]) is list and len(c["macros"]) == d, "cover every coordinate")
    earlier = set()
    for m in c["macros"]:
        need(type(m) is dict and set(m) == {"axis", "word"}, "invalid replacement")
        i, word = m["axis"], m["word"]
        need(type(i) is int and 0 <= i < d and i not in earlier, "missing or duplicate axis")
        need(type(word) is list and 1 <= len(word) <= MAX_WORD, "invalid word length")
        x = list(_unit(d, i))
        for index in word:
            need(type(index) is int and 0 <= index < len(rules), "invalid move index")
            guard, step = rules[index]
            for j in range(d):
                need(x[j] >= guard[j], "disabled move in word")
                x[j] += step[j]
        need(all(v == 0 or j in earlier for j, v in enumerate(x)), "cyclic or nondecreasing word")
        earlier.add(i)
    return dict(accepted=True, polarity="proof", scope=SCOPE)

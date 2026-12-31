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

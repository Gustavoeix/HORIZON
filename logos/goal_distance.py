"""Bounded relaxed cost of a sequent. A ranking signal, never a proof rule."""
from functools import lru_cache

_UNKNOWN = 65
_MAX_FORMS = 96
_MAX_PASSES = 8


def _estimate(context, goal):
    if isinstance(goal, tuple) and goal[0] == "not" and goal not in context:
        distance = _estimate(tuple(dict.fromkeys(context + (goal[1],))), ("false",))
        if distance < _UNKNOWN:
            return 1 + distance
    if goal in context or goal == ("true",) or (
        isinstance(goal, tuple) and goal[0] == "eq" and goal[1] == goal[2]
    ):
        return 0
    if len(context) >= _MAX_FORMS:
        return _UNKNOWN
    known = set(context)
    if ("false",) in known or any(("not", x) in known for x in known):
        return 0
    stack = [goal, *context]
    seen = set()
    rules = []
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        if len(seen) > _MAX_FORMS:
            return _UNKNOWN
        if not isinstance(x, tuple) or x[0] not in ("and", "or", "implies"):
            continue
        op, a, b = x
        stack.extend((a, b))
        if op == "and":
            rules += [((x,), a), ((x,), b), ((a, b), x)]
        elif op == "implies":
            rules.append(((x, a), b))
        else:
            rules += [((a,), x), ((b,), x)]
    # Relaxed parallel depth: prerequisites can be prepared independently.
    # A bounded estimate can miss an actual derivation. Never prune with it.
    costs = {x: 0 for x in known}
    for _ in range(_MAX_PASSES):
        nxt = costs.copy()
        for deps, out in rules:
            w = 1 + max(costs.get(v, _UNKNOWN) for v in deps)
            if w < nxt.get(out, _UNKNOWN):
                nxt[out] = w
        # A supported literal and its negation support contradiction; keep
        # the exact proof goal for the transition generator and checker.
        for x in nxt:
            if isinstance(x, tuple) and x[0] == "not" and x[1] in nxt:
                return min(nxt.get(goal, _UNKNOWN), 1 + max(nxt[x], nxt[x[1]]))
        if ("false",) in nxt:
            return min(nxt.get(goal, _UNKNOWN), nxt[("false",)])
        if nxt == costs or goal in nxt:
            costs = nxt
            break
        costs = nxt
    return costs.get(goal, _UNKNOWN)


def scorer():
    # Per search; no cross-mission mutable state, no persisted score authority.
    estimate = lru_cache(maxsize=512)(_estimate)

    def score(state):
        values = [estimate(c, g) for c, g in state]
        return sum(x == _UNKNOWN for x in values), sum(values)

    return score

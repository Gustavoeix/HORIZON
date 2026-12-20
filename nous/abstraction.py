"""Infer the weakest term-shape requirements of a fixed proof trace."""

from itertools import count

from .logic import RULES, abstract, replace, replay, subst


def infer(trace, domain):
    ids = count()
    env = {}

    def fresh():
        return "?v" + str(next(ids))

    def resolve(x):
        if isinstance(x, tuple):
            return tuple(map(resolve, x))
        if x not in env:
            return x
        env[x] = resolve(env[x])
        return env[x]

    def occurs(x, t):
        return x == t or (isinstance(t, tuple) and any(occurs(x, y) for y in t))

    def unify(x, y):
        x, y = resolve(x), resolve(y)
        if x == y:
            return
        if isinstance(x, str) and x != "e":
            if occurs(x, y):
                raise ValueError("cyclic pattern")
            env[x] = y
        elif isinstance(y, str) and y != "e":
            unify(y, x)
        elif isinstance(x, tuple) and isinstance(y, tuple):
            for a, b in zip(x, y):
                unify(a, b)
        else:
            raise ValueError("incompatible shapes")

    root = current = fresh()
    for name, path in trace:
        target = current
        for i in path:
            unify(target, (fresh(), fresh()))
            target = resolve(target)[i]
        left, right = RULES[name]
        rename = {x: fresh() for x in ("?x", "?y", "?z")}
        unify(target, subst(left, rename))
        current = replace(resolve(current), path, resolve(subst(right, rename)))
    m = {}
    a = abstract(resolve(root), m)
    b = abstract(resolve(current), m)
    if replay(a, domain, trace) != b:
        raise ArithmeticError("schema")
    return a, b

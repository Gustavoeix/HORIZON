"""Independent certificate checker with explicit instances of each law."""

from .logic import DOMAINS, term


def reduce_at(x, path, law):
    if path:
        i = path[0]
        if type(i) != int or i not in (0, 1) or isinstance(x, str):
            raise ValueError("invalid address")
        y = list(x)
        y[i] = reduce_at(y[i], path[1:], law)
        return tuple(y)
    if isinstance(x, str):
        raise ValueError("atom")
    a, b = x
    if law == "swap":
        return (b, a)
    if law == "assoc" and isinstance(a, tuple):
        return (a[0], (a[1], b))
    if law == "idem" and a == b:
        return a
    if law == "left" and a == "e":
        return b
    if law == "right" and b == "e":
        return a
    raise ValueError("bad axiom instance")


def check_proof(p, cert):
    if not isinstance(cert, (list, tuple)) or len(cert) != 2:
        return False
    ends = []
    for side, steps in zip(("lhs", "rhs"), cert):
        x = term(p[side])
        if not isinstance(steps, (list, tuple)):
            return False
        for rule, path in steps:
            if rule not in DOMAINS[p["domain"]].split() or not isinstance(
                path, (list, tuple)
            ):
                return False
            x = reduce_at(x, path, rule)
        ends.append(x)
    return ends[0] == ends[1]


def check_witness(p, env):
    """Check a concrete model independently of the searcher's chosen assignment."""
    from .logic import evaluate, nodes

    d = p["domain"]
    a, b = term(p["lhs"]), term(p["rhs"])
    names = {v for x in (a, b) for _, v in nodes(x) if isinstance(v, str)}
    if not isinstance(env, dict) or not names - {"e"} <= env.keys():
        return False
    env = dict(env)
    if d == "words":
        if any(
            not isinstance(x, (tuple, list)) or not all(isinstance(i, str) for i in x)
            for x in env.values()
        ):
            return False
        env = {k: tuple(v) for k, v in env.items()}
    elif any(type(v) != int or v < 0 for v in env.values()):
        return False
    unit = {"words": (), "product": 1, "sum": 0, "max": 0, "union": 0}[d]
    if env.setdefault("e", unit) != unit:
        return False
    return evaluate(a, d, env) != evaluate(b, d, env)

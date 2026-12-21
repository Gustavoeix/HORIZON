"""Counterexample refinement over a finite grammar of integer terms."""

from .aporia import evaluate
from .morphe import term, wire


def synth(d, budget):
    pairs = d["examples"]
    if d.get("grammar") == "guarded_affine":
        from .guard_synthesis import guarded_fit

        return guarded_fit(pairs, budget, d.get("max_pieces", 3))
    if not pairs or any(len(p) != 2 or any(type(v) != int for v in p) for p in pairs):
        raise ValueError("integer pairs")

    def value(t, i):
        return evaluate(t, {"x": pairs[i][0]}, {})

    from .procedure import compile_function

    used = 0
    if d.get("templates"):
        from itertools import product
        from .morphe import subst

        for pattern in d["templates"]:
            for a, b in product(("x", 0, 1, -1, ("sub", 0, "x")), repeat=2):
                if used >= budget:
                    return dict(spent=used)
                used += 1
                t = compile_function(subst(subst(term(pattern), "A", a), "B", b))
                if all(value(t, i) == p[1] for i, p in enumerate(pairs)):
                    return dict(program=t, spent=used, template=pattern)
    tests = [0]
    while used < budget:
        seen = {}
        pool = ["x", 0, 1, -1]
        while pool and used < budget:
            t = pool.pop(0)
            used += 1
            sig = tuple(value(t, i) for i in tests)
            if sig in seen:
                continue
            if sig == tuple(pairs[i][1] for i in tests):
                bad = next(
                    (i for i, p in enumerate(pairs) if value(t, i) != p[1]), None
                )
                if bad is None:
                    classes = {}
                    for x, y in pairs:
                        classes.setdefault(str(y), []).append(x)
                    return dict(
                        program=t, refinements=tests, fibers=classes, spent=used
                    )
                tests.append(bad)
                break
            seen[sig] = t
            for u in seen.values():
                if len(pool) >= budget - used:
                    break
                pool.extend(
                    [("add", t, u), ("mul", t, u), ("sub", u, t), ("sub", t, u)]
                )
        else:
            break
    return dict(spent=used, refinements=tests)


def induction(s, d):
    from .morphe import subst

    name = d["induct"]
    if d["objects"][name] != "Z":
        raise ValueError("integer variable")
    g = s.G[0]
    return dict(
        base=subst(g, name, 0),
        step=("implies", ("and", ("le", 0, name), g), subst(g, name, ("add", name, 1))),
        negative=("implies", ("lt", name, 0), g),
    )


def compose(programs, examples, limit):
    from .morphe import subst
    from itertools import product, islice

    for a, b in islice(product(programs, repeat=2), limit):
        p = subst(term(a), "x", term(b))
        if all(evaluate(p, {"x": i}, {}) == v for i, v in examples):
            return dict(program=p, parents=[a, b])
    return {}

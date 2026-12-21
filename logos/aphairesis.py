"""First order typed generalization. No binder crossing."""

from .morphe import sort, binders


def generalize(a, b, env, sig):
    holes = {}

    def visit(x, y):
        s = sort(x, env, sig)
        if s != sort(y, env, sig):
            raise ValueError("different carriers")
        if x == y:
            return x
        if (
            isinstance(x, tuple)
            and isinstance(y, tuple)
            and x[0] == y[0]
            and x[0] not in binders
        ):
            return (x[0], *(visit(i, j) for i, j in zip(x[1:], y[1:], strict=True)))
        return holes.setdefault((x, y), ("?", len(holes), s))

    return visit(a, b)


def match(pattern, t, env, sig):
    answers = {}

    def walk(p, v):
        if isinstance(p, tuple) and p[0] == "?":
            return sort(v, env, sig) == p[2] and answers.setdefault(p[1], v) == v
        if isinstance(p, tuple):
            return (
                isinstance(v, tuple)
                and len(p) == len(v)
                and p[0] == v[0]
                and all(walk(x, y) for x, y in zip(p[1:], v[1:]))
            )
        return p == v

    return answers if walk(pattern, t) else None

"""Finite semantics. Integers never silently receive a bounded universe."""

from itertools import product, islice
from math import prod
from operator import add, sub, mul, eq, lt, le
from .morphe import free

ops = dict(
    add=add, sub=sub, mul=mul, eq=eq, lt=lt, le=le, implies=lambda a, b: not a or b
)
ops.update(
    {
        "true": lambda: True,
        "false": lambda: False,
        "not": lambda x: not x,
        "and": lambda x, y: x and y,
        "or": lambda x, y: x or y,
    }
)


from .exact import OPS

ops.update(OPS)
ops["if"] = lambda cond, a, b: a if cond else b


def carrier(s, d):
    if s == "Bool":
        return [False, True]
    if s in ("Z", "N", "Q", "R"):
        raise ValueError("unbounded arithmetic carrier")
    values = d["domains"][s]
    if type(values) is not list or not values or any(type(v) is not str for v in values):
        raise ValueError("finite carrier")
    return values


def evaluate(t, m, d):
    if type(t) == int:
        return t
    if type(t) == str:
        return m[t]
    op, *a = t
    if op in ("forall", "exists"):
        x, s, b = a
        return (all if op == "forall" else any)(
            evaluate(b, {**m, x: v}, d) for v in carrier(s, d)
        )
    return ops[op](*(evaluate(x, m, d) for x in a))


def counterexample(s, d, witness, kind):
    """Check this assignment's sort membership and semantics, not its search rank."""
    objects = d.get("objects", {})
    names = set().union(*(free(t) for t in s.G + s.gamma))
    if type(witness) is not dict or set(witness) != names:
        return False
    try:
        for name in names:
            value, sort = witness[name], objects[name]
            if kind == "integer":
                valid = sort == "Z" and type(value) is int and value.bit_length() < 512
            elif kind == "boolean" or sort == "Bool":
                valid = sort == "Bool" and type(value) is bool
            else:
                valid = kind == "finite" and type(value) is str and value in carrier(sort, d)
            if not valid:
                return False
        return (all(evaluate(h, witness, d) is True for h in s.gamma)
                and evaluate(s.G[0], witness, d) is False)
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return False


def space(s, d, start=0):
    names = sorted(set.union(free(s.G[0]), *(free(t) for t in s.gamma)))
    domains = [carrier(d["objects"][n], d) for n in names]
    n = prod(map(len, domains))

    def models():
        for index in range(start, n):
            m = {}
            for name, values in reversed(list(zip(names, domains))):
                index, j = divmod(index, len(values))
                m[name] = values[j]
            yield m

    return n, models()


def search(s, d, budget, start=0):
    size, models = space(s, d, start)
    seen = False
    used = 0
    for m in islice(models, budget):
        used += 1
        if all(evaluate(h, m, d) for h in s.gamma):
            if not evaluate(s.G[0], m, d):
                return dict(witness=m, spent=used)
            seen = True
    if start + used < size:
        return dict(cursor=start + used, spent=used)
    out = dict(size=size, spent=used)
    if start == 0 and not seen:
        core = list(s.gamma)
        for h in s.gamma:
            trial = core.copy()
            trial.remove(h)
            if not any(all(evaluate(x, m, d) for x in trial) for m in space(s, d)[1]):
                core = trial
        out["inconsistent"] = core
    return out


def refute(s, d, budget):
    from itertools import count

    names = sorted(set.union(free(s.G[0]), *(free(t) for t in s.gamma)))
    used = 0
    for radius in count():
        for point in product(range(-radius, radius + 1), repeat=len(names)):
            if max(map(abs, point), default=0) != radius:
                continue
            env = dict(zip(names, point))
            used += 1
            if all(evaluate(t, env, d) for t in s.gamma) and not evaluate(
                s.G[0], env, d
            ):
                return dict(witness=env, spent=used)
            if used >= budget or not names:
                return dict(spent=used)


def sat_witness(s):
    """SAT is a candidate source. A negative solver response closes no goal."""
    import sympy as sp
    from sympy.logic.inference import satisfiable

    names = sorted(set.union(*(free(t) for t in s.gamma + s.G)))
    symbols = {v: sp.Dummy(v) for v in names}

    def encode(t):
        if type(t) == str:
            return symbols[t]
        op, *a = t
        if op in ("true", "false"):
            return op == "true"
        return {
            "not": sp.Not,
            "and": sp.And,
            "or": sp.Or,
            "implies": sp.Implies,
            "eq": sp.Equivalent,
        }[op](*(encode(x) for x in a))

    assignment = satisfiable(
        sp.And(*(encode(t) for t in s.gamma), sp.Not(encode(s.G[0]))), algorithm="dpll2"
    )
    if assignment is False:
        return dict(unverified_unsat=True)
    return dict(witness={v: bool(assignment.get(x, False)) for v, x in symbols.items()})


def repairs(s, d, budget):
    """Enumerate minimal sufficient subsets of supplied guards without vacuity."""
    from itertools import combinations
    from .morphe import read

    augmented = read(dict(d, context=d.get("context", []) + d["guards"]))
    guards = augmented.gamma[len(s.gamma) :]
    if len(guards) > 12:
        raise ValueError("at most 12 guards")
    n, models = space(augmented, d)
    if n > budget:
        return dict(space=n, spent=1, reason="insufficient finite budget")
    feasible = []
    for m in models:
        if all(evaluate(h, m, d) for h in s.gamma):
            feasible.append(
                (
                    set(i for i, h in enumerate(guards) if evaluate(h, m, d)),
                    evaluate(s.G[0], m, d),
                )
            )
    minimal = []
    spent = n
    for k in range(len(guards) + 1):
        for j in combinations(range(len(guards)), k):
            if any(prev <= set(j) for prev in minimal):
                continue
            if spent >= budget:
                return dict(
                    spent=spent,
                    hypotheses=[[guards[i] for i in sorted(g)] for g in minimal],
                    complete=False,
                )
            spent += 1
            results = [goal for active, goal in feasible if set(j) <= active]
            if results and all(results):
                minimal.append(set(j))
    return dict(
        spent=spent,
        hypotheses=[[guards[i] for i in sorted(g)] for g in minimal],
        complete=True,
    )

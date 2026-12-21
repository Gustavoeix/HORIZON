"""Constructive dependent random choice and exact grid interpolation."""

from itertools import combinations, product
from math import comb, prod
from fractions import Fraction


def choice(d):
    rows, n, r, m, t = (
        d[k] for k in ("neighbors", "right", "arity", "minimum", "draws")
    )
    if not all(type(i) == int for i in (n, r, m, t)) or not (
        1 <= m <= n <= 256
        and 1 <= t <= 32
        and 2 <= r <= len(rows) <= 256
        and comb(len(rows), r) * n * t <= 3000000
    ):
        raise ValueError("DRC budget")
    if any(
        type(row) != list or any(type(x) != int or not 0 <= x < n for x in row)
        for row in rows
    ):
        raise ValueError("right vertices")
    sets = list(map(set, rows))

    def common(a):
        return set.intersection(*(sets[i] for i in a))

    universe = set(range(len(rows)))
    bad = {a for a in combinations(sorted(universe), r) if len(common(a)) < m}

    # Conditional expectation times n**remaining.
    def potential(u, k):
        return sum(len(sets[i]) ** k for i in u) - sum(
            len(common(a)) ** k for a in bad if u.issuperset(a)
        )

    p = potential(universe, t)
    lower = -(-p // n**t)
    trace = []
    for k in reversed(range(t)):
        options = [{i for i in universe if j in sets[i]} for j in range(n)]
        j = max(range(n), key=lambda j: potential(options[j], k))
        universe = options[j]
        trace.append(j)
    for a in sorted(bad):
        if universe.issuperset(a):
            universe.remove(a[0])
    if len(universe) < lower or any(
        len(common(a)) < m for a in combinations(universe, r)
    ):
        raise ArithmeticError
    return dict(
        left=sorted(universe), draws=trace, lower=lower, bad=len(bad), status="witness"
    )


def grid(d):
    axes, terms = d["axes"], d["terms"]
    if (
        not 1 <= len(axes) <= 10
        or not 1 <= len(terms) <= 1000
        or any(
            not 1 <= len(a) <= 32
            or any(type(v) != int or abs(v) > 10000 for v in a)
            or len(set(a)) != len(a)
            for a in axes
        )
    ):
        raise ValueError("integer axes")
    degree = [len(a) - 1 for a in axes]
    if prod(map(len, axes)) * len(terms) > 100000:
        raise ValueError("grid budget")
    for c, e in terms:
        if (
            type(c) != int
            or len(e) != len(axes)
            or any(type(i) != int or i < 0 for i in e)
            or sum(e) > sum(degree)
        ):
            raise ValueError("degree bound")
    target = sum(c for c, e in terms if list(e) == degree)
    s = Fraction()
    witness = None
    for x in product(*axes):
        y = sum(c * prod(t**i for t, i in zip(x, e)) for c, e in terms)
        if y:
            witness = list(x)
            s += Fraction(y, prod(t - u for t, a in zip(x, axes) for u in a if u != t))
    if s != target:
        raise ArithmeticError
    return dict(
        coefficient=target, nonzero_point=witness, via_top_coefficient=bool(target)
    )


def transfer(d):
    """Interpret a universal proof on a finite cyclic incidence graph."""
    from .collision_check import verify
    from .power_cycle_witness import verify as check, SCHEMA, _read

    n = d["order"]
    a, b, c = d["shifts"]
    if (
        type(n) != int
        or not 3 <= n <= 30
        or any(type(v) != int for v in (a, b, c))
        or len({a % n, b % n, c % n}) != 3
    ):
        raise ValueError("distinct shifts modulo order")
    if not verify(d["lengths"], d["proof"]) or any(x & (x - 1) for x in d["lengths"]):
        raise ValueError("power-cycle theory required")
    from .morphe import key

    rows = []
    while True:
        w = d["proof"][key(rows)]
        x = y = 0
        seen = {}
        for i, o in enumerate(w):
            v = (x * (b - a) + y * (c - a) + (a if i % 2 else 0)) % n + n * (i % 2)
            if v in seen:
                h, k = seen[v]
                rows = sorted(rows + [list(max((x - h, y - k), (h - x, k - y)))])
                break
            seen[v] = (x, y)
            x += (-1) ** i * (o == 1)
            y += (-1) ** i * (o == 2)
        else:
            graph = dict(
                vertices=2 * n,
                min_degree=3,
                edges=[[i, n + (i + s) % n] for i in range(n) for s in (a, b, c)],
            )
            cert = dict(schema=SCHEMA, scope=_read(graph)[1], cycle=list(seen))
            if check(graph, cert) != "proved":
                raise ArithmeticError
            return dict(certificate=cert, graph=graph, relations=rows)


def action(d):
    """Transfer from an additive quotient to an orbit of two commuting permutations."""
    from .collision_check import verify
    from .morphe import key

    p, q = d["permutations"]
    n = len(p)
    if not 3 <= n <= 100000 or any(
        len(r) != n or any(type(x) != int for x in r) or sorted(r) != list(range(n))
        for r in (p, q)
    ):
        raise ValueError("permutations")
    if any(p[q[i]] != q[p[i]] or len({i, p[i], q[i]}) != 3 for i in range(n)):
        raise ValueError("commuting and disjoint matchings required")
    if not verify(d["lengths"], d["proof"]):
        raise ValueError("theory")
    forward = [range(n), p, q]
    backward = [range(n), [0] * n, [0] * n]
    for i in range(n):
        backward[1][p[i]] = i
        backward[2][q[i]] = i
    rows = []
    while True:
        v = x = y = 0
        seen = {}
        word = d["proof"][key(rows)]
        for i, s in enumerate(word):
            node = v + (i % 2) * n
            if node in seen:
                h, k = seen[node]
                rows = sorted(rows + [list(max((x - h, y - k), (h - x, k - y)))])
                break
            seen[node] = (x, y)
            v = (backward if i % 2 else forward)[s][v]
            x += (-1) ** i * (s == 1)
            y += (-1) ** i * (s == 2)
        else:
            cycle = list(seen)
            if len(cycle) not in d["lengths"] or any(
                cycle[j] - n not in {r[cycle[k]] for r in forward}
                for j in range(1, len(cycle), 2)
                for k in (j - 1, (j + 1) % len(cycle))
            ):
                raise ArithmeticError
            return dict(cycle=cycle, relations=rows)


def uniformity(d):
    """U² and a constructive large-difference level set on cyclic groups."""
    f = d["values"]
    n = len(f)
    if not 1 <= n <= 256 or any(type(x) != int or abs(x) > 1000000 for x in f):
        raise ValueError("integer function")
    corr = [sum(x * f[(i + h) % n] for i, x in enumerate(f)) for h in range(n)]
    conv = [sum(x * f[(h - i) % n] for i, x in enumerate(f)) for h in range(n)]
    e = sum(x * x for x in corr)
    if e != sum(x * x for x in conv):
        raise ArithmeticError
    out = dict(
        energy=e, u2_fourth=str(Fraction(e, n**3)), convolution=conv, correlation=corr
    )
    if set(f) <= {0, 1} and sum(f):
        m = sum(f)
        popular = [i for i, x in enumerate(corr) if 2 * m * m * x >= e]
        if 2 * m * m * len(popular) < e:
            raise ArithmeticError
        out.update(popular=popular, lower=str(Fraction(e, 2 * m * m)))
    return out

"""Exact algebra over Z, with Q as coefficient field for elimination."""

from itertools import combinations_with_replacement
from math import prod, gcd


def expr(t, x):
    if type(t) == int:
        return t
    if type(t) == str:
        return x[t]
    op, l, r = t
    a = expr(l, x)
    b = expr(r, x)
    if op == "add":
        return a + b
    if op == "sub":
        return a - b
    if op == "mul":
        return a * b
    raise ValueError("polynomial expected")


def variables(d):
    import sympy as sp

    return {
        k: sp.Symbol(k) for k, v in sorted(d.get("objects", {}).items()) if v == "Z"
    }


def difference(t, x):
    op, a, b = t
    if op != "eq":
        raise ValueError("equality required")
    return expr(a, x) - expr(b, x)


def ideal(s, d):
    import sympy as sp

    x = variables(d)
    g = difference(s.G[0], x)
    hs = [difference(t, x) for t in s.gamma]
    if not x:
        return dict(constant=g)
    q, r = (
        sp.reduced(g, hs, *x.values(), domain=sp.QQ)
        if hs and all(sp.expand(h) != 0 for h in hs)
        else ([], sp.expand(g))
    )
    if r != 0 and hs:
        basis = sp.groebner(hs, *x.values(), domain=sp.QQ)
        r = basis.reduce(sp.sympify(g))[1]
        return dict(remainder=str(r), basis=list(map(str, basis)))
    return dict(remainder=str(r), quotients=list(map(str, q)))


def system(d):
    from .morphe import term

    x = variables(d)
    if not x or not d["maps"]:
        raise ValueError("integer transitions")
    maps = []
    for f in d["maps"]:
        if set(f) != set(x):
            raise ValueError("transition shape")
        maps.append({x[k]: expr(term(v), x) for k, v in f.items()})
    return list(x.values()), maps


def invariant(d, budget):
    import sympy as sp

    X, F = system(d)
    basis = []
    degree = d.get("degree", 2)
    if type(degree) != int or not 1 <= degree <= 6:
        raise ValueError("degree")
    for n in range(1, degree + 1):
        for idx in combinations_with_replacement(range(len(X)), n):
            if len(basis) >= budget:
                break
            basis.append(idx)
    M = [prod(X[i] for i in b) for b in basis]
    rows = []
    for f in F:
        deltas = [sp.Poly(p.xreplace(f) - p, *X) for p in M]
        for e in sorted(set().union(*(a.monoms() for a in deltas))):
            rows.append([a.coeff_monomial(e) for a in deltas])
    vectors = []
    for v in sp.Matrix(rows).nullspace():
        w = v * sp.ilcm(1, 1, *(int(z.q) for z in v))
        vectors.append(list(map(int, w)))
    extras = []
    for i, x in enumerate(X):
        changes = [sp.Poly(f[x] - x, *X) for f in F]
        mod = gcd(*(int(c) for h in changes for c in h.coeffs()))
        if mod > 1:
            extras.append(dict(index=i, modulus=mod))
        if all(h.total_degree() == 0 and h.as_expr() < 0 for h in changes):
            extras.append(dict(index=i, requires="lower bound"))
    ratios = []
    for i in range(len(X)):
        for j in range(i):
            if all(
                sp.expand(f[X[i]] * X[j] - f[X[j]] * X[i]) == 0
                and sp.expand(f[X[j]]) != 0
                for f in F
            ):
                ratios.append(
                    dict(
                        numerator=i,
                        denominator=j,
                        requires=["denominator nonzero before and after"],
                    )
                )
    norm = sum(x * x for x in X)
    changes = [sp.Poly(sp.expand(norm.xreplace(f) - norm), *X) for f in F]
    energy = all(
        all(c <= 0 and all(e % 2 == 0 for e in powers) for powers, c in p.terms())
        for p in changes
    )
    return dict(
        variables=list(map(str, X)),
        basis=basis,
        vectors=vectors,
        extra=extras,
        ratios=ratios,
        squared_norm_nonincreasing=energy,
        spent=len(M),
    )


def recurrence(samples):
    import sympy as sp

    if not all(type(i) == int for i in samples):
        raise ValueError("integer sequence")
    for k in range(1, len(samples) // 2 + 1):
        m = sp.Matrix(
            [samples[i - k : i] + [-samples[i]] for i in range(k, len(samples))]
        )
        for v in m.nullspace():
            if v[-1]:
                return dict(coefficients=[str(z / v[-1]) for z in v[:-1]], order=k)
    return {}


def graph(d, budget):
    """Independent-set extremum and automorphism witnesses on small simple graphs."""
    from itertools import combinations, permutations, islice

    g = d["graph"]
    n = g["vertices"]
    if type(n) != int or not 1 <= n <= 32:
        raise ValueError("graph size")
    E = set()
    for a, b in g["edges"]:
        if (
            type(a) != int
            or type(b) != int
            or a == b
            or not 0 <= min(a, b) <= max(a, b) < n
        ):
            raise ValueError("edge")
        E.add(tuple(sorted((a, b))))
    orbit = []
    for p in islice(permutations(range(n)), min(128, budget)):
        if all(tuple(sorted((p[a], p[b]))) in E for a, b in E):
            orbit.append(p)
    used = 0
    for k in range(n, 0, -1):
        for v in combinations(range(n), k):
            used += 1
            if all(pair not in E for pair in combinations(v, 2)):
                return dict(independent=v, symmetries=orbit, spent=used)
            if used >= budget:
                return dict(symmetries=orbit, spent=used)


def modular(s, d, budget):
    """A missing residue class solution obstructs simultaneous integer equalities."""
    from itertools import product
    from .aporia import evaluate
    from .morphe import free

    names = sorted(set().union(*(free(t) for t in s.gamma)))
    spent = 0
    tested = {}
    for n in (2, 3, 4, 5, 7, 8, 9):
        if n ** len(names) > budget - spent:
            break
        for v in product(range(n), repeat=len(names)):
            spent += 1
            m = dict(zip(names, v))
            if all(
                (evaluate(a, m, d) - evaluate(b, m, d)) % n == 0 for _, a, b in s.gamma
            ):
                tested[str(n)] = v
                break
        else:
            return dict(modulus=n, spent=spent)
    return dict(residues=tested, spent=spent)


def factors(s, d):
    import sympy as sp

    x = variables(d)
    p = sp.expand(difference(s.G[0], x))
    if p == 0 or not p.free_symbols:
        return {}
    c, parts = sp.factor_list(p, *x.values())
    return dict(
        content=int(c),
        factors=[(str(a), e) for a, e in parts],
        conditions=[str(a) + " = 0" for a, e in parts],
    )


def independent_hint(d):
    """SciPy proposes an incumbent only. Integer edges are checked afterwards."""
    import numpy as np
    from scipy.optimize import milp, Bounds, LinearConstraint

    g = d["graph"]
    n = g["vertices"]
    if type(n) != int or not 1 <= n <= 32:
        raise ValueError("vertices")
    rows = []
    for a, b in g["edges"]:
        if any(type(i) != int or not 0 <= i < n for i in (a, b)) or a == b:
            raise ValueError("edge")
        row = np.zeros(n)
        row[[a, b]] = 1
        rows.append(row)
    constraints = LinearConstraint(rows, -np.inf, 1) if rows else None
    result = milp(
        -np.ones(n),
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        constraints=constraints,
        options={"time_limit": 1},
    )
    if result.x is None:
        return {}
    return dict(
        independent=[i for i, z in enumerate(result.x) if z > 0.5], backend="scipy"
    )

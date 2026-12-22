"""Synthesize a common discrete potential over Q for polynomial transitions."""
from fractions import Fraction
from itertools import product
from math import prod

from .ir import digest

KIND = "polynomial_path_sum"


def require(condition):
    if not condition:
        raise ValueError("invalid bounded polynomial path contract or witness")


def parse(p):
    require(type(p) is dict and set(p) == {"kind", "degree", "branches"} and p["kind"] == KIND)
    d, branches = p["degree"], p["branches"]
    require(type(d) is int and 1 <= d <= 5 and type(branches) is list and 1 <= len(branches) <= 4)
    n = None
    for b in branches:
        require(type(b) is dict and set(b) == {"next", "cost"} and type(b["next"]) is list)
        if n is None:
            n = len(b["next"])
        require(1 <= n <= 3 and len(b["next"]) == n)
        for i, terms in enumerate(b["next"] + [b["cost"]]):
            require(type(terms) is list and len(terms) <= 16)
            for t in terms:
                require(type(t) is list and len(t) == n+1 and all(type(a) is int for a in t))
                require(abs(t[0]) <= (10000 if i < n else 2**31-1) and min(t[1:]) >= 0 and sum(t[1:]) <= (2 if i < n else 10))
    return n, d, branches


def basis(n, d):
    return sorted((a for a in product(range(d+1), repeat=n) if 0 < sum(a) <= d),
                  key=lambda a: (sum(a), a))


def add(out, key, value):
    out[key] = out.get(key, 0) + value
    if not out[key]:
        del out[key]


def multiply(a, b):
    result = {}
    for u, c in a.items():
        for v, f in b.items():
            add(result, tuple(x+y for x, y in zip(u, v)), c*f)
    return result


def sparse(terms):
    out = {}
    for c, *a in terms:
        add(out, tuple(a), c)
    return out


def discover(problem, *, budget):
    used = 0
    try:
        n, d, branches = parse(problem)
        # Each pivot retains its expansion in the original monomial columns.
        pivots = {}
        residual = {(i, a): Fraction(c) for i, b in enumerate(branches)
                    for a, c in sparse(b["cost"]).items()}
        solution = {}
        maps = [[sparse(t) for t in b["next"]] for b in branches]
        for a in basis(n, d):
            if not residual:
                break
            if used + len(branches) > budget:
                raise ValueError("branch-column budget exhausted")
            used += len(branches)
            col, weights = {}, {a: Fraction(1)}
            for i, mapping in enumerate(maps):
                poly = {(0,)*n: 1}
                for f, k in zip(mapping, a):
                    for _ in range(k):
                        poly = multiply(poly, f)
                add(poly, a, -1)
                col.update({(i, e): Fraction(c) for e, c in poly.items()})
            for key, (v, w) in pivots.items():
                if key in col:
                    scale = -col[key]
                    for target, source in ((col, v), (weights, w)):
                        for j, c in source.items():
                            add(target, j, scale*c)
            if not col:
                continue
            key = min(col)
            scale = col[key]
            for vector in (col, weights):
                for j in vector:
                    vector[j] /= scale
            pivots[key] = col, weights
            scale = residual.get(key, 0)
            if scale:
                for j, c in col.items():
                    add(residual, j, -scale*c)
                for j, c in weights.items():
                    add(solution, j, scale*c)
        if residual:
            # Pull a nonzero residual coordinate back through the projections
            # in reverse order. It annihilates the whole column space.
            dual = {min(residual): Fraction(1)}
            for key, (v, _) in reversed(pivots.items()):
                add(dual, key, -sum(c*v.get(j, 0) for j, c in dual.items()))
            rows = [[i, c.numerator, c.denominator, *a] for (i, a), c in sorted(dual.items())]
            return {"work": used, "certificate": {"contract": digest(problem), "obstruction": rows}}
        terms = [[c.numerator, c.denominator, *a] for a, c in sorted(solution.items())]
        return {"work": used, "certificate": {"contract": digest(problem), "potential": terms}}
    except (TypeError, ValueError, KeyError) as exc:
        return {"work": used, "certificate": None, "reason": str(exc)}


def verify(problem, certificate):
    """Replay by independent symbolic substitution, without column elimination."""
    try:
        n, d, branches = parse(problem)
        if type(certificate) is dict and set(certificate) == {"contract", "obstruction"}:
            require(certificate["contract"] == digest(problem))
            return verify_obstruction(n, d, branches, certificate["obstruction"])
        require(type(certificate) is dict and set(certificate) == {"contract", "potential"}
                and certificate["contract"] == digest(problem))
        terms = certificate["potential"]
        require(type(terms) is list and len(terms) <= len(basis(n, d)))
        for row in terms:
            require(type(row) is list and len(row) == n+2
                    and all(type(k) is int and k.bit_length() <= 4096 for k in row))
            require(row[1] > 0 and min(row[2:]) >= 0 and sum(row[2:]) <= d)
        from sympy import Rational, symbols, expand
        x = symbols(f"x0:{n}")

        def monomial(values, powers):
            return prod(v**k for v, k in zip(values, powers))

        def potential(values):
            return sum(Rational(num, den)*monomial(values, a) for num, den, *a in terms)

        def read(rows):
            return sum(c*monomial(x, a) for c, *a in rows)

        before = potential(x)
        for b in branches:
            after = potential(list(map(read, b["next"])))
            require(expand(after - before - read(b["cost"])) == 0)
        return {"accepted": True, "polarity": "proof", "work": len(branches),
                "scope": "sum of pre-step costs equals P(end) - P(start) on every finite declared path over Q"}
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return {"accepted": False}


def verify_obstruction(n, d, branches, rows):
    """Check a separating linear functional on every generator and the cost."""
    from sympy import Poly, Rational, symbols
    x = symbols(f"x0:{n}")
    powers = basis(n, d)
    require(type(rows) is list and 1 <= len(rows) <= len(powers)+1)
    weights = {}
    for row in rows:
        require(type(row) is list and len(row) == n+3
                and all(type(k) is int and k.bit_length() <= 4096 for k in row))
        i, num, den, *a = row
        require(0 <= i < len(branches) and den > 0 and min(a) >= 0 and sum(a) <= 10)
        weights.setdefault(i, []).append((tuple(a), Rational(num, den)))

    def mono(values, a):
        return prod(v**k for v, k in zip(values, a))

    def read(terms):
        return Poly(sum(c*mono(x, a) for c, *a in terms), *x)

    def project(i, poly):
        return sum(c*poly.coeff_monomial(a) for a, c in weights[i])

    require(sum(project(i, read(branches[i]["cost"])) for i in weights) != 0)
    maps = {i: list(map(read, branches[i]["next"])) for i in weights}
    for a in powers:
        old = Poly(mono(x, a), *x)
        require(sum(project(i, mono(mapping, a)-old) for i, mapping in maps.items()) == 0)
    return {"accepted": True, "polarity": "refutation", "work": len(powers)*len(weights),
            "scope": f"No common rational polynomial potential of total degree at most {d} for these branches."}

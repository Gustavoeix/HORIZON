"""Induce conditional symmetry actions from polynomial level sets."""

from collections import Counter, defaultdict
from functools import reduce
from math import gcd
from .ground_mining import OUT, store, read
from .core import digest
from .semantic import parse


def polynomial(term, variables):
    import sympy as sp

    tag = term[0]
    if tag == "var":
        return variables.setdefault(term[1], sp.Symbol("x" + str(len(variables))))
    if tag == "int":
        return sp.Integer(term[1])
    if tag == "neg":
        return -polynomial(term[1], variables)
    if tag not in ("Add", "Sub", "Mult"):
        raise ValueError("outside polynomial fragment")
    a, b = [polynomial(t, variables) for t in term[1:]]
    if tag == "Add":
        return a + b
    if tag == "Sub":
        return a - b
    return a * b


def induce(text):
    import sympy as sp

    terms, _ = parse(text)
    if len(terms) != 2:
        raise ValueError("binary relation")
    symbols = {}
    residual = polynomial(terms[0], symbols) - polynomial(terms[1], symbols)
    if len(symbols) < 2 or len(symbols) > 8 or text.count("*") > 8:
        return
    basis = list(symbols.values())
    poly = sp.Poly(residual, *basis)
    if not poly.total_degree():
        return
    # Coefficient matrix of the formal directional derivative.
    derivatives = [sp.Poly(residual.diff(v), *basis).as_dict() for v in basis]
    monomials = sorted(set().union(*derivatives))
    rows = [[int(d.get(m, 0)) for d in derivatives] for m in monomials]
    directions = []
    for vector in sp.Matrix(rows).nullspace():
        scale = sp.ilcm(*(x.q for x in vector))
        direction = [int(scale * x) for x in vector]
        if sum(bool(x) for x in direction) > 1:
            directions.append(direction)
    terms = [[list(power), int(c)] for power, c in poly.terms()]
    common = reduce(gcd, [abs(c) for powers, c in terms if any(powers)], 0)
    congruence = None
    if common > 1:
        congruence = dict(modulus=common, residue=int(poly.TC()) % common)
    return dict(
        coordinates=list(symbols),
        functional=terms,
        level=["fiber", 0],
        translations=directions,
        congruence=congruence,
        conditions=[
            "scalar commutative characteristic-zero field",
            "typed polynomial interpretation",
            "common binder scope",
        ],
        open=[
            "identify each coordinate in source",
            "establish initial level",
            "show proposed action preserves domain",
            "justify action in original investigation",
            "establish preservation on the relevant state space",
        ],
        congruence_domain="integer coordinates only",
        status="hypothetical action",
    )


def derive():
    cache = {}
    groups = defaultdict(list)
    totals = Counter()
    for file in sorted(OUT.glob("constraints-*.json.gz")):
        projections = {}
        for j, r in read(file.name).items():
            for pos, kind, rel, _, x, y in r["relations"]:
                if kind != "relation" or rel != "eq":
                    continue
                expr = x + "=" + y
                if expr not in cache:
                    try:
                        cache[expr] = induce(expr)
                    except (KeyError, ValueError, SyntaxError, RecursionError):
                        cache[expr] = None
                d = cache[expr]
                if not d:
                    continue
                signature = digest(d["functional"])
                groups[signature].append([int(j), pos])
                projections.setdefault(j, []).append(
                    dict(offset=pos, signature=signature, **d)
                )
                totals["functionals"] += 1
                totals["directions"] += len(d["translations"])
                totals["congruences"] += int(bool(d["congruence"]))
        if projections:
            store(file.name.replace("constraints", "polynomials"), projections)
    store("symmetries.json.gz", dict(groups=groups, counts=totals))
    print(totals, len(groups))


if __name__ == "__main__":
    derive()

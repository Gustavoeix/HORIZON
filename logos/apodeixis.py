"""Replay evidence against the original goal, never trust a supplied status."""

from .morphe import key, term, alpha
from .aporia import counterexample, evaluate, space


def replay(s, r):
    nodes = r["nodes"]
    done = set()
    active = set()

    def check(c, g):
        k = key([c, g])
        if k in done:
            return True
        if k in active or k not in nodes:
            return False
        active.add(k)
        n = nodes[k]
        refs = n["refs"]
        op = n["rule"]
        if key([n["context"], n["goal"]]) != k:
            return False
        if op == "given":
            valid = any(alpha(g) == alpha(h) for h in c) and not refs
        elif op == "refl":
            valid = (
                g == ("true",) or isinstance(g, tuple) and g[0] == "eq" and g[1] == g[2]
            ) and not refs
        else:
            if op == "intro" and isinstance(g, tuple) and g[0] == "implies":
                deps = [(c + (g[1],), g[2])]
            elif op == "pair" and isinstance(g, tuple) and g[0] == "and":
                deps = [(c, g[1]), (c, g[2])]
            elif op in ("mp", "project") and refs:
                h = term(nodes[refs[0]]["goal"])
                if not isinstance(h, tuple):
                    return False
                if op == "mp" and h[0] == "implies" and h[2] == g:
                    deps = [(c, h), (c, h[1])]
                elif op == "project" and h[0] == "and" and g in h[1:]:
                    deps = [(c, h)]
                else:
                    return False
            else:
                return False
            valid = refs == [key([a, b]) for a, b in deps] and all(
                check(a, b) for a, b in deps
            )
        active.remove(k)
        if valid:
            done.add(k)
        return valid

    return r["root"] == key([s.gamma, s.G[0]]) and check(s.gamma, s.G[0])


def audit(op, s, d, r, limit):
    if op == "specialize" and "specialization" in r:
        from .morphe import subst, sort

        a = r["specialization"]
        h = s.gamma[a["source"]]
        if isinstance(h, tuple) and h[0] == "forall":
            v = term(a["witness"])
            if sort(v, d.get("objects", {}), d.get("signature", {})) == h[2]:
                instance = subst(h[3], h[1], v)
                if instance == term(a["instance"]) and (
                    instance == s.G[0]
                    or isinstance(instance, tuple)
                    and instance[0] == "implies"
                    and instance[1] in s.gamma
                    and instance[2] == s.G[0]
                ):
                    return "proved", "E4"
    elif op == "modular" and "modulus" in r:
        from .heuresis import variables, difference
        from itertools import product
        from .morphe import free

        n = r["modulus"]
        x = variables(d)

        def integer_polynomial(t):
            if type(t) is int:
                return True
            if type(t) is str:
                return t in x
            return (isinstance(t, tuple) and len(t) == 3
                    and t[0] in ("add", "sub", "mul")
                    and all(map(integer_polynomial, t[1:])))

        if s.G[0] != ("false",) or not s.gamma or any(
            not isinstance(h, tuple) or len(h) != 3 or h[0] != "eq"
            or not all(map(integer_polynomial, h[1:])) for h in s.gamma
        ):
            return "open", "E0"
        names = sorted(set().union(*(free(t) for t in s.gamma)))
        if type(n) != int or n not in (2, 3, 4, 5, 7, 8, 9) or n ** len(names) > limit:
            return "open", "E0"
        import sympy as sp

        polys = [sp.expand(difference(h, x)) for h in s.gamma]
        if all(
            any(p.subs(dict(zip([x[k] for k in names], v))) % n != 0 for p in polys)
            for v in product(range(n), repeat=len(names))
        ):
            return "proved", "E2"
    elif op == "search":
        from .search import check

        if check(s, r):
            return "proved", "E4"
    elif op == "egraph":
        from .egraph import check

        if check(s, d, r):
            return "proved", "E4"
    elif op in ("deduce", "reverse"):
        if replay(s, r):
            return "proved", "E4"
    elif op == "congruence":
        if equality_trace(s, r, d):
            return "proved", "E4"
    elif op in ("refute", "sat") and "witness" in r:
        if counterexample(s, d, r["witness"], "integer" if op == "refute" else "boolean"):
            return "refuted", "E2"
    elif op in ("graph", "scipy_graph") and "independent" in r:
        return audit_graph(d, r, limit)
    elif op == "finite":
        if "witness" in r:
            if counterexample(s, d, r["witness"], "finite"):
                return "refuted", "E2"
            return "open", "E0"
        n, models = space(s, d)
        if (
            type(r.get("size")) is int and n == r["size"]
            and n <= limit
            and all(
                not all(evaluate(h, m, d) for h in s.gamma) or evaluate(s.G[0], m, d)
                for m in models
            )
        ):
            return "proved", "E2"
    elif op == "ideal":
        from .heuresis import variables, difference
        import sympy as sp

        x = variables(d)
        v = sp.expand(difference(s.G[0], x))
        if v == 0:
            return "proved", "E2"
        if (
            x
            and s.gamma
            and sp.groebner(
                [difference(t, x) for t in s.gamma],
                *x.values(),
                domain=sp.QQ,
                order="grlex",
            ).reduce(v)[1]
            == 0
        ):
            return "proved", "E2"
    elif op == "invariant":
        if audit_invariant(d, r, limit):
            return "identity", "E2"
    elif op in ("synth", "reuse") and "program" in r:
        if all(
            evaluate(term(r["program"]), {"x": i}, {}) == v for i, v in d["examples"]
        ):
            return "sample_fit", "E1"
    elif op == "recurrence" and "order" in r:
        from fractions import Fraction

        a = d["samples"]
        k = r["order"]
        c = list(map(Fraction, r["coefficients"]))
        if all(
            sum(x * y for x, y in zip(c, a[i - k : i], strict=True)) == a[i]
            for i in range(k, len(a))
        ):
            return "sample_fit", "E1"
    return "open", "E3" if r.get("cuts") else "E0"


def audit_graph(d, r, limit):
    from itertools import combinations

    try:
        n, edges = d["graph"]["vertices"], d["graph"]["edges"]
        if type(n) is not int or not 1 <= n <= 32 or not isinstance(edges, (tuple, list)):
            return "open", "E0"

        def vertex(i):
            return type(i) is int and 0 <= i < n

        E = set()
        for p in edges:
            if (not isinstance(p, (tuple, list)) or len(p) != 2
                    or not all(map(vertex, p)) or p[0] == p[1]):
                return "open", "E0"
            E.add(tuple(sorted(p)))

        def independent(v):
            return not any(e in E for e in combinations(sorted(v), 2))

        v = r["independent"]
        if (not isinstance(v, (tuple, list)) or not all(map(vertex, v))
                or len(set(v)) != len(v) or not independent(v)):
            return "open", "E0"
        for p in r.get("symmetries", ()):
            if (not isinstance(p, (tuple, list)) or len(p) != n
                    or not all(map(vertex, p)) or len(set(p)) != n
                    or any(tuple(sorted((p[a], p[b]))) not in E for a,b in E)):
                return "open", "E0"
        for i, u in enumerate(combinations(range(n), len(v) + 1)):
            if i >= limit or independent(u):
                return "open", "E1"
        return "maximum", "E2"
    except (KeyError, TypeError, ValueError):
        return "open", "E0"


def audit_invariant(d, r, limit):
    from .heuresis import system
    from math import prod
    import sympy as sp

    try:
        X, F = system(d)

        def index(i):
            return type(i) is int and 0 <= i < len(X)

        seq = (tuple, list)
        basis, vectors, extra, ratios = (r[k] for k in ("basis", "vectors", "extra", "ratios"))
        norm = r["squared_norm_nonincreasing"]
        if (r["variables"] != list(map(str, X)) or type(norm) is not bool
                or not all(isinstance(v, seq) for v in (basis, vectors, extra, ratios))
                or not (vectors or extra or ratios or norm) or len(basis) > limit):
            return False
        for row in basis:
            if not isinstance(row, seq) or not 1 <= len(row) <= 6 or not all(map(index, row)):
                return False
        for q in ratios:
            i, j = q["numerator"], q["denominator"]
            if (set(q) != {"numerator", "denominator", "requires"}
                    or q["requires"] != ["denominator nonzero before and after"]
                    or not index(i) or not index(j) or i == j):
                return False
            x,y = X[i],X[j]
            if any(sp.expand(f[y]) == 0 or sp.expand(f[x]*y-x*f[y]) != 0 for f in F):
                return False
        if norm:
            for f in F:
                p = sp.Poly(sum(x*x - f[x]**2 for x in X), *X)
                if any(c < 0 or any(e % 2 for e in powers) for powers,c in p.terms()):
                    return False
        for v in vectors:
            if (not isinstance(v, seq) or len(v) != len(basis)
                    or any(type(c) is not int for c in v)):
                return False
            p = sp.expand(sum(c*prod(X[j] for j in b) for c,b in zip(v,basis,strict=True)))
            if not p.free_symbols or any(sp.expand(p.subs(f, simultaneous=True)-p) != 0 for f in F):
                return False
        for e in extra:
            i = e["index"]
            if not index(i):
                return False
            if set(e) == {"index", "modulus"}:
                k = e["modulus"]
                if type(k) is not int or k <= 1:
                    return False
                if any(any(c % k for c in sp.Poly(f[X[i]]-X[i], *X).coeffs()) for f in F):
                    return False
            elif set(e) == {"index", "requires"} and e["requires"] == "lower bound":
                for f in F:
                    delta = sp.Poly(f[X[i]]-X[i], *X)
                    if delta.total_degree() or delta.as_expr() >= 0:
                        return False
            else:
                return False
        return True
    except (KeyError, TypeError, ValueError, IndexError):
        return False


def equality_trace(s, r, d):
    from .morphe import binders, sort

    classes = {}

    def group(t):
        return classes.get(t, {t})

    for a, b, reason in r["trace"]:
        x, y = term(a), term(b)
        if reason == "given":
            if ("eq", x, y) not in s.gamma:
                return False
        elif reason == "congruence":
            if (
                not isinstance(x, tuple)
                or not isinstance(y, tuple)
                or x[0] != y[0]
                or x[0] in binders
            ):
                return False
            if sort(x, d.get("objects", {}), d.get("signature", {})) != sort(
                y, d.get("objects", {}), d.get("signature", {})
            ):
                return False
            if any(j not in group(i) for i, j in zip(x[1:], y[1:], strict=True)):
                return False
        else:
            return False
        merged = group(x) | group(y)
        for v in merged:
            classes[v] = merged
    return s.G[0][2] in group(s.G[0][1])

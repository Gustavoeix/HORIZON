"""Replay evidence against the original goal, never trust a supplied status."""

from .morphe import key, term, alpha
from .aporia import evaluate, space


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
        names = sorted(set().union(*(free(t) for t in s.gamma)))
        if type(n) != int or n not in (2, 3, 4, 5, 7, 8, 9) or n ** len(names) > limit:
            return "open", "E0"
        import sympy as sp

        polys = [sp.expand(difference(h, x)) for h in s.gamma]
        if all(
            any(int(p.subs(dict(zip([x[k] for k in names], v)))) % n for p in polys)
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
        from .morphe import free

        m = r["witness"]
        if (
            set(m) == set.union(*(free(t) for t in s.G + s.gamma))
            and all(type(v) is (int if op == "refute" else bool) for v in m.values())
            and all(evaluate(t, m, d) for t in s.gamma)
            and not evaluate(s.G[0], m, d)
        ):
            return "refuted", "E2"
    elif op in ("graph", "scipy_graph") and "independent" in r:
        from itertools import combinations, islice

        v = r["independent"]
        n = d["graph"]["vertices"]
        edges = d["graph"]["edges"]

        def independent(a):
            return not any(x in a and y in a for x, y in edges)

        if len(set(v)) == len(v) and set(v) <= set(range(n)) and independent(v):
            for i, u in enumerate(combinations(range(n), len(v) + 1)):
                if i >= limit or independent(u):
                    return "open", "E1"
            return "maximum", "E2"
    elif op == "finite":
        n, models = space(s, d)
        if "witness" in r:
            m = r["witness"]
            if (
                any(
                    key(z) == key(m)
                    for z in __import__("itertools").islice(models, limit)
                )
                and all(evaluate(h, m, d) for h in s.gamma)
                and not evaluate(s.G[0], m, d)
            ):
                return "refuted", "E2"
        elif (
            n == r.get("size")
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
        from .heuresis import system
        from math import prod
        import sympy as sp

        X, F = system(d)
        if not (
            r["vectors"] or r["extra"] or r["ratios"] or r["squared_norm_nonincreasing"]
        ):
            return "open", "E0"
        for q in r["ratios"]:
            x = X[q["numerator"]]
            y = X[q["denominator"]]
            if any(sp.expand(f[x] * y - x * f[y]) != 0 for f in F):
                raise ValueError("ratio")
        if r["squared_norm_nonincreasing"]:
            for f in F:
                p = sp.Poly(sum(x * x - f[x] ** 2 for x in X), *X)
                if any(c < 0 or any(e % 2 for e in powers) for powers, c in p.terms()):
                    raise ValueError("norm")
        for v in r["vectors"]:
            p = sp.expand(
                sum(
                    c * prod(X[j] for j in b)
                    for c, b in zip(v, r["basis"], strict=True)
                )
            )
            if not p.free_symbols or any(
                sp.expand(p.subs(f, simultaneous=True) - p) != 0 for f in F
            ):
                raise ValueError("invariant")
        for e in r["extra"]:
            x = X[e["index"]]
            for f in F:
                delta = sp.Poly(f[x] - x, *X)
                if "modulus" in e:
                    if e["modulus"] <= 1 or any(
                        c % e["modulus"] for c in delta.coeffs()
                    ):
                        raise ValueError("modulus")
                elif delta.total_degree() or delta.as_expr() >= 0:
                    raise ValueError("descent")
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

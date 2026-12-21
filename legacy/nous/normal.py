"""Constructive change of representation into right-associated lists."""

from .logic import DOMAINS, step, term, verify


def normalize(t, d):
    trace = []

    def apply(name, p):
        nonlocal t
        t = step(t, d, (name, p))
        trace.append((name, p))

    def at(p):
        x = t
        for i in p:
            x = x[i]
        return x

    def flatten(p):
        x = at(p)
        if isinstance(x, str):
            return
        while isinstance(at(p)[0], tuple):
            apply("assoc", p)
        flatten(p + (1,))
        x = at(p)
        if x[0] == "e":
            apply("left", p)
        elif x[1] == "e":
            apply("right", p)

    flatten(())
    if "swap" in DOMAINS[d]:
        # Swap the leading pair of a suffix using only forward associativity:
        # a*(b*c) -> (b*c)*a -> b*(c*a) -> b*(a*c).
        while True:
            p = ()
            x = t
            while isinstance(x, tuple):
                a, y = x
                b = y[0] if isinstance(y, tuple) else y
                if a > b or (a == b and "idem" in DOMAINS[d]):
                    break
                p += (1,)
                x = y
            else:
                break
            if isinstance(y, tuple):
                if a == b:
                    # a*(a*c) -> (a*c)*a -> (c*a)*a -> c*(a*a) -> c*a -> a*c
                    for n, q in [
                        ("swap", ()),
                        ("swap", (0,)),
                        ("assoc", ()),
                        ("idem", (1,)),
                        ("swap", ()),
                    ]:
                        apply(n, p + q)
                else:
                    for n, q in [("swap", ()), ("assoc", ()), ("swap", (1,))]:
                        apply(n, p + q)
            else:
                apply("idem" if a == b else "swap", p)
    return t, trace


def reconstruct(p):
    d = p["domain"]
    l, a = normalize(term(p["lhs"]), d)
    r, b = normalize(term(p["rhs"]), d)
    if l != r:
        return None
    if not verify(p, (a, b)):
        raise ArithmeticError()
    return a, b

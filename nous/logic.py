"""APODEIXIS / ANALOGIA. Free terms, binary operation, neutral element e."""

from functools import lru_cache

X, Y, Z = "?x", "?y", "?z"
RULES = {
    "assoc": (((X, Y), Z), (X, (Y, Z))),
    "swap": ((X, Y), (Y, X)),
    "left": (("e", X), X),
    "right": ((X, "e"), X),
    "idem": ((X, X), X),
}
DOMAINS = {
    "words": "assoc left right",
    "sum": "assoc left right swap",
    "product": "assoc left right swap",
    "union": "assoc left right swap idem",
    "max": "assoc left right swap idem",
}


def term(t):
    if isinstance(t, str) and t.isidentifier():
        return t
    if isinstance(t, (list, tuple)) and len(t) == 2:
        return tuple(map(term, t))
    raise ValueError("expected identifier or binary term")


def nodes(t, p=()):
    yield p, t
    if isinstance(t, tuple):
        for i, v in enumerate(t):
            yield from nodes(v, p + (i,))


def bind(t, pattern, d):
    if isinstance(pattern, str):
        return t == pattern if pattern == "e" else d.setdefault(pattern, t) == t
    return isinstance(t, tuple) and all(bind(a, b, d) for a, b in zip(t, pattern))


def subst(t, d):
    return tuple(subst(x, d) for x in t) if isinstance(t, tuple) else d.get(t, t)


def replace(t, p, v):
    if not p:
        return v
    if not isinstance(t, tuple) or p[0] not in (0, 1):
        raise ValueError("path")
    a = list(t)
    a[p[0]] = replace(a[p[0]], p[1:], v)
    return tuple(a)


def step(t, domain, action):
    name, path = action
    if name not in DOMAINS[domain].split():
        raise ValueError("missing axiom")
    a, b = RULES[name]
    d = {}
    sub = dict(nodes(t)).get(tuple(path))
    if sub is None or not bind(sub, a, d):
        raise ValueError("inapplicable")
    return replace(t, path, subst(b, d))


def replay(t, domain, trace):
    for action in trace:
        t = step(t, domain, action)
    return t


def verify(problem, certificate):
    from .kernel import check_proof

    return check_proof(problem, certificate)


@lru_cache(8192)
def signature(t, domain):
    seq = tuple(x for _, x in nodes(t) if isinstance(x, str) and x != "e")
    if domain == "words":
        return seq
    return tuple(sorted(set(seq) if domain in ("union", "max") else seq))


def evaluate(t, d, env):
    if isinstance(t, str):
        return env[t]
    a, b = (evaluate(x, d, env) for x in t)
    return {
        "words": lambda: a + b,
        "sum": lambda: a + b,
        "product": lambda: a * b,
        "union": lambda: a | b,
        "max": lambda: max(a, b),
    }[d]()


def counterexample(l, r, d):
    # Isolate a differing generator. Words require a free alphabet.
    a, b = signature(l, d), signature(r, d)
    if a == b:
        return
    names = sorted(set(a + b))
    for key in names:
        env = {
            n: {
                "words": () if n == "e" else (n,),
                "sum": int(n == key),
                "max": int(n == key),
                "product": 1 + int(n == key),
                "union": int(n == key),
            }[d]
            for n in names + ["e"]
        }
        if evaluate(l, d, env) != evaluate(r, d, env):
            return env


def abstract(t, m):
    if isinstance(t, tuple):
        return tuple(abstract(x, m) for x in t)
    return t if t == "e" else m.setdefault(t, "?" + str(len(m)))


def decompose(problem, cert):
    if not verify(problem, cert):
        raise ValueError("unclosed proof")
    d = problem["domain"]
    graph = []
    ends = []
    for side, trace in zip(("lhs", "rhs"), cert):
        t = term(problem[side])
        parent = None
        for name, path in trace:
            v = step(t, d, (name, path))
            graph.append(
                dict(
                    id=len(graph),
                    side=side,
                    parent=parent,
                    axiom=name,
                    path=path,
                    before=t,
                    after=v,
                    invariant=signature(v, d),
                )
            )
            parent = len(graph) - 1
            t = v
        ends.append(parent)
    return dict(nodes=graph, join=ends, hypotheses=sorted({n["axiom"] for n in graph}))


def compile_pattern(t, trace, domain):
    # Replay with fresh metavariables. Only axioms actually used are required.
    from .abstraction import infer

    a, b = infer(trace, domain)
    env = {}
    if not bind(t, a, env) or replay(t, domain, trace) != subst(b, env):
        raise ValueError("instance")
    if a == b:
        return
    return dict(
        pattern=a,
        result=b,
        requires=sorted({n for n, p in trace}),
        trace=trace,
        source=domain,
    )


def extract(problem, cert):
    graph = decompose(problem, cert)
    for side in ("lhs", "rhs"):
        chain = [x for x in graph["nodes"] if x["side"] == side]
        for i, start in enumerate(chain):
            for j in range(i + 2, len(chain) + 1):
                block = chain[i:j]
                paths = [tuple(x["path"]) for x in block]
                prefix = paths[0]
                while any(p[: len(prefix)] != prefix for p in paths):
                    prefix = prefix[:-1]
                op = compile_pattern(
                    dict(nodes(start["before"]))[prefix],
                    [(x["axiom"], x["path"][len(prefix) :]) for x in block],
                    problem["domain"],
                )
                if op:
                    yield op


def freeze(x):
    return tuple(map(freeze, x)) if isinstance(x, (list, tuple)) else x


@lru_cache(4096)
def moves(t, d, library):
    out = []
    for p, x in nodes(t):
        for name in DOMAINS[d].split():
            if bind(x, RULES[name][0], {}):
                tr = ((name, p),)
                v = replay(t, d, tr)
                if v != t:
                    out.append((name, v, tr))
        for key, a, b, req, trace in library:
            env = {}
            if set(req) <= set(DOMAINS[d].split()) and bind(x, a, env):
                tr = tuple((n, p + q) for n, q in trace)
                v = replay(t, d, tr)
                if v != replace(t, p, subst(b, env)):
                    raise ValueError("invalid macro")
                if v != t:
                    out.append((key, v, tr))
    return out

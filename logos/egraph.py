"""Ground e-graph with bounded arithmetic rewriting and replayable merges."""

from .morphe import sort, term, binders
from .exact import exact_fold, encode_literal


MAX_TERMS = 4096
MAX_TRACE = 8192


def rules(t, s="Z"):
    """Only typed identities are permitted. Each merge is replayable."""
    if not isinstance(t, tuple):
        return
    folded = exact_fold(t, s)
    if folded is not None and folded != t:
        yield folded
    if t[0] == "if":
        if t[1] == ("true",):
            yield t[2]
        if t[1] == ("false",):
            yield t[3]
        return
    if s not in ("N", "Z", "Q", "R") or t[0] not in ("add", "sub", "mul"):
        return
    op, x, y = t
    zero = encode_literal(0, s)
    one = encode_literal(1, s)
    if op in ("add", "mul"):
        yield (op, y, x)
    if y == zero and op in ("add", "sub"):
        yield x
    if op == "sub" and x == y:
        yield zero
    if op == "mul":
        if y == one:
            yield x
        if y == zero:
            yield zero
        if isinstance(y, tuple) and y[0] == "add":
            yield ("add", ("mul", x, y[1]), ("mul", x, y[2]))
    if op in ("add", "mul") and isinstance(x, tuple) and x[0] == op:
        yield (op, x[1], (op, x[2], y))


def children(t):
    return t[1:] if isinstance(t, tuple) and t[0] not in binders else ()


class Graph:
    def __init__(self):
        self.parent = {}
        self.trace = []

    def add(self, t):
        if t in self.parent:
            return
        for x in children(t):
            self.add(x)
        self.parent[t] = t

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def merge(self, x, y, why):
        self.add(x)
        self.add(y)
        a, b = self.find(x), self.find(y)
        if a != b:
            self.parent[b] = a
            self.trace.append((x, y, why))

    def extract(self, t):
        costs = {}
        for _ in range(len(self.parent)):
            changed = False
            for x in self.parent:
                ids = [self.find(a) for a in children(x)]
                if not all(i in costs for i in ids):
                    continue
                k = self.find(x)
                v = 1 + sum(costs[i][0] for i in ids)
                if k not in costs or costs[k][0] > v:
                    costs[k] = (v, (x[0], *(costs[i][1] for i in ids)) if ids else x)
                    changed = True
            if not changed:
                break
        return costs[self.find(t)]


def saturate(s, d, budget):
    g = Graph()
    _, a, b = s.G[0]
    g.add(a)
    g.add(b)
    if len(g.parent) > MAX_TERMS:
        return dict(trace=[], spent=0, reason="e-graph term cap")
    for h in s.gamma:
        if isinstance(h, tuple) and h[0] == "eq":
            g.merge(*h[1:], "given")
        if (
            isinstance(h, tuple)
            and h[0] == "implies"
            and h[1] in s.gamma
            and isinstance(h[2], tuple)
            and h[2][0] == "eq"
        ):
            g.merge(*h[2][1:], "conditional")
        if len(g.parent) > MAX_TERMS:
            return dict(trace=[], spent=0, reason="e-graph term cap")
    env, sig = d.get("objects", {}), d.get("signature", {})
    spent = 0
    changed = True
    while changed and spent < budget and len(g.parent) < MAX_TERMS and g.find(a) != g.find(b):
        before = (len(g.trace), len(g.parent))
        table = {}
        literal = {}
        scanned = list(g.parent)
        for x in scanned:
            if (
                type(x) == int or isinstance(x, tuple)
                and x[0] in ("true", "false", "nat", "rat", "real")
            ):
                literal.setdefault(g.find(x), x)
        for x in scanned:
            if spent >= budget or len(g.parent) >= MAX_TERMS:
                break
            spent += 1
            if not children(x):
                continue
            k = (x[0], *(g.find(v) for v in children(x)))
            g.merge(x, table.setdefault(k, x), "congruence")
            sx = sort(x, env, sig)
            # Rebuild one congruent numeric operator with literal children.
            # This lets a parent use an exact fold discovered in its child
            # without introducing synthesis or an unverified evaluation rule.
            if x[0] in ("add", "sub", "mul", "if"):
                args = tuple(literal.get(g.find(v), v) for v in children(x))
                if args != children(x):
                    candidate = (x[0], *args)
                    try:
                        candidate = term(candidate)
                    except ValueError:
                        continue
                    if sort(candidate, env, sig) == sx:
                        g.merge(x, candidate, "congruence")
            for v in rules(x, sx):
                # Do not insert terms longer than the external MIR permits.
                try:
                    v = term(v)
                except ValueError:
                    continue
                if sort(v, env, sig) != sx:
                    raise AssertionError("e-graph rewrite changed sort")
                g.merge(x, v, "rewrite")
        changed = before != (len(g.trace), len(g.parent))
    return dict(
        trace=g.trace,
        minimum=g.extract(a),
        spent=spent,
        classes=len({g.find(t) for t in g.parent}),
    )


def check(s, d, r):
    """Validate two well-typed endpoints for every proposed merge."""
    from .apodeixis import equality_trace

    try:
        return _check(s, d, r, equality_trace)
    except (TypeError, ValueError, KeyError, IndexError, RecursionError):
        return False


def _check(s, d, r, equality_trace):
    rows = r["trace"]
    if not isinstance(rows, (list, tuple)) or len(rows) > MAX_TRACE:
        return False
    env, sig = d.get("objects", {}), d.get("signature", {})
    extra = []
    for a, b, why in rows:
        x, y = term(a), term(b)
        sx = sort(x, env, sig)
        if sort(y, env, sig) != sx:
            return False
        if why == "rewrite":
            if y not in rules(x, sx):
                return False
        elif why == "conditional":
            if not any(
                isinstance(h, tuple)
                and h[0] == "implies"
                and h[1] in s.gamma
                and h[2] == ("eq", x, y)
                for h in s.gamma
            ):
                return False
        elif why not in ("given", "congruence"):
            return False
        if why in ("rewrite", "conditional"):
            extra.append(("eq", x, y))
    from dataclasses import replace

    return equality_trace(
        replace(s, gamma=s.gamma + tuple(extra)),
        dict(
            trace=[
                (x, y, "given" if w in ("rewrite", "conditional") else w)
                for x, y, w in r["trace"]
            ]
        ),
        d,
    )

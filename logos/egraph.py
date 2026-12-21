"""Ground e-graph with bounded arithmetic rewriting and replayable merges."""

from .morphe import sort, term, binders, wire


def rules(t):
    if not isinstance(t, tuple) or t[0] not in ("add", "sub", "mul"):
        return
    op, x, y = t
    if op in ("add", "mul"):
        yield (op, y, x)
    if y == 0 and op in ("add", "sub"):
        yield x
    if op == "sub" and x == y:
        yield 0
    if op == "mul":
        if y == 1:
            yield x
        if y == 0:
            yield 0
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
    spent = 0
    changed = True
    while changed and spent < budget and g.find(a) != g.find(b):
        before = (len(g.trace), len(g.parent))
        table = {}
        for x in list(g.parent):
            if spent >= budget:
                break
            spent += 1
            if not children(x):
                continue
            k = (x[0], *(g.find(v) for v in children(x)))
            g.merge(x, table.setdefault(k, x), "congruence")
            if sort(x, d.get("objects", {}), d.get("signature", {})) == "Z":
                for v in rules(x):
                    g.merge(x, v, "rewrite")
        changed = before != (len(g.trace), len(g.parent))
    return dict(
        trace=g.trace,
        minimum=g.extract(a),
        spent=spent,
        classes=len({g.find(t) for t in g.parent}),
    )


def check(s, d, r):
    from .apodeixis import equality_trace

    extra = []
    for a, b, why in r["trace"]:
        x, y = term(a), term(b)
        if why == "rewrite":
            if sort(
                x, d.get("objects", {}), d.get("signature", {})
            ) != "Z" or y not in rules(x):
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

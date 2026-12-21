"""Proof-state graph. Each node is a conjunction of local sequents."""

from .morphe import key, term, alpha
from math import log, sqrt
from random import Random


def moves(state):
    c, g = state[0]
    tail = state[1:]

    def emit(reason, *pairs):
        return reason, tuple(dict.fromkeys(pairs + tail))

    if (
        any(alpha(x) == alpha(g) for x in c)
        or g == ("true",)
        or isinstance(g, tuple)
        and g[0] == "eq"
        and g[1] == g[2]
    ):
        yield emit("given/refl")
        return
    if ("false",) in c or any(("not", p) in c for p in c):
        yield emit("contradiction")
        return
    if isinstance(g, tuple):
        if g[0] == "and":
            yield emit("split", (c, g[1]), (c, g[2]))
        if g[0] == "or":
            for v in g[1:]:
                yield emit("choose", (c, v))
        if g[0] == "implies":
            yield emit("intro", (c + (g[1],), g[2]))
    for i, h in enumerate(c):
        if not isinstance(h, tuple):
            continue

        def extend(*xs):
            return tuple(dict.fromkeys(c + xs))

        if h[0] == "implies":
            if h[2] == g:
                yield emit(["back", i], (c, h[1]))
            if h[1] in c and h[2] not in c:
                yield emit(["forward", i], (extend(h[2]), g))
        if h[0] == "and" and not set(h[1:]) <= set(c):
            yield emit(["project", i], (extend(*h[1:]), g))
        if h[0] == "or" and all(v not in c for v in h[1:]):
            yield emit(["cases", i], (extend(h[1]), g), (extend(h[2]), g))
        if h[0] == "or":
            for a, b in (h[1:], h[1:][::-1]):
                if ("not", a) in c and b not in c:
                    yield emit(["resolve", i], (extend(b), g))


def decode(x):
    return tuple((tuple(map(term, c)), term(g)) for c, g in x)


def check(s, r):
    current = ((s.gamma, s.G[0]),)
    for why, nxt in r.get("path", []):
        if not current:
            return False
        pair = why, decode(nxt)
        if pair not in moves(current):
            return False
        current = pair[1]
    return not current


def explore(s, d, limit, checkpoint=None):
    root = ((s.gamma, s.G[0]),)
    base = key(root)
    method = d.get("algorithm", "astar" if len(s.gamma) < 6 else "beam")
    if method not in ("astar", "beam", "best", "iddfs", "mcts"):
        raise ValueError("algorithm")
    width = d.get("width", 8)
    if type(width) != int or not 1 <= width <= 256:
        raise ValueError("width")

    def init():
        return {
            base: dict(state=root, depth=0, parent=None, visits=0, value=0, children=[])
        }

    z = checkpoint or dict(nodes=init(), front=[base], bound=1, steps=0, pruned=0)
    nodes = z["nodes"]
    front = z["front"]
    spent = 0

    def finish(k):
        path = []
        while nodes[k]["parent"] is not None:
            v = nodes[k]
            path.append((v["rule"], v["state"]))
            k = v["parent"]
        return dict(
            path=path[::-1],
            spent=spent,
            algorithm=method,
            visited=len(nodes),
            pruned=z["pruned"],
        )

    def score(k):
        v = nodes[k]
        n = len(v["state"])
        if method == "astar":
            return (v["depth"] + int(n > 0), n)
        return (n, v["depth"])

    while spent < limit and len(nodes) < 2048:
        if method == "mcts":
            k = base
            while True:
                v = nodes[k]
                ch = v["children"]
                if "todo" not in v:
                    v["todo"] = list(moves(decode(v["state"])))
                if v["todo"] and len(ch) < 1 + int(sqrt(v["visits"])):
                    break
                if not ch:
                    break
                k = max(
                    ch,
                    key=lambda a: (
                        nodes[a]["value"] / max(1, nodes[a]["visits"])
                        + sqrt(2 * log(v["visits"] + 2) / max(1, nodes[a]["visits"]))
                    ),
                )
            candidates = v["todo"][:1]
            del v["todo"][:1]
        else:
            if not front:
                if method != "iddfs" or z["bound"] >= 64:
                    break
                nodes = z["nodes"] = init()
                z["bound"] += 1
                front.append(base)
            k = front.pop() if method == "iddfs" else min(front, key=score)
            if method != "iddfs":
                front.remove(k)
            v = nodes[k]
            if not v["state"]:
                return finish(k)
            if method == "iddfs" and v["depth"] >= z["bound"]:
                continue
            candidates = moves(decode(v["state"]))
        spent += 1
        z["steps"] += 1
        reward = 0
        for why, t in candidates:
            t = decode(t)
            h = key(t)
            if h in nodes and (method == "mcts" or nodes[h]["depth"] <= v["depth"] + 1):
                continue
            nodes[h] = dict(
                state=t,
                depth=v["depth"] + 1,
                parent=k,
                rule=why,
                visits=0,
                value=0,
                children=[],
            )
            if not t:
                return finish(h)
            if method == "mcts":
                v["children"].append(h)
                k = h
                rng = Random(z["steps"])
                for _ in range(6):
                    choices = list(moves(t))
                    if not choices:
                        break
                    _, t = rng.choice(choices)
                    if not t:
                        reward = 1
                        break
                if not reward:
                    reward = 0.2 / (1 + len(t))
            elif h not in front:
                front.append(h)
        if method == "mcts":
            while k is not None:
                n = nodes[k]
                n["visits"] += 1
                n["value"] += reward
                k = n["parent"]
        if method == "beam" and len(front) > width:
            z["pruned"] += len(front) - width
            front[:] = sorted(front, key=score)[:width]
    return dict(
        spent=spent,
        algorithm=method,
        visited=len(nodes),
        pruned=z["pruned"],
        **({"cursor": z} if (front or method == "iddfs") and len(nodes) < 2048 else {}),
    )

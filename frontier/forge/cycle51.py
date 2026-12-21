"""Produce a complete nontermination witness when declared rule sides form a cycle.

Vertices here are entire words occurring as rule sides. This subgraph of the
contextual rewrite graph is finite even when the latter is infinite. Exhausting
it gives no negative evidence about other possible contextual cycles.
"""
from .creative import _word_source


def find(problem, budget):
    try:
        _, _, raw = _word_source(problem)
    except (ValueError, TypeError, KeyError, IndexError):
        return {"work": 0, "certificate": None}
    if budget < len(raw):
        return {"work": 0, "certificate": None}
    adj = {}
    for a, b in raw:
        adj.setdefault(tuple(a), []).append(tuple(b))
    work = len(raw)
    past = set()
    for start in adj:
        if start in past:
            continue
        depth = {start: 0}
        path, stack = [start], [iter(adj[start])]
        while stack:
            node = next(stack[-1], None)
            if node is None:
                past.add(path[-1])
                depth.pop(path.pop())
                stack.pop()
                continue
            if work >= budget:
                return {"work": work, "certificate": None}
            work += 1
            if node in depth:
                loop = path[depth[node]:] + [node]
                return {"work": work, "certificate": {
                    "kind": "whole_word_cycle", "walk": [list(w) for w in loop]}}
            if node not in past and node in adj:
                depth[node] = len(path)
                path.append(node)
                stack.append(iter(adj[node]))
    return {"work": work, "certificate": None}


def verify(problem, certificate):
    try:
        _, _, raw = _word_source(problem)
        if set(certificate) != {"kind", "walk"} or certificate["kind"] != "whole_word_cycle":
            return False
        walk = certificate["walk"]
        if (type(walk) is not list or not 2 <= len(walk) <= len(raw) + 1
                or not all(type(w) is list and all(type(s) is str for s in w) for w in walk)
                or walk[0] != walk[-1]):
            return False
        legal = {(tuple(a), tuple(b)) for a, b in raw}
        return all((tuple(a), tuple(b)) in legal for a, b in zip(walk, walk[1:]))
    except (ValueError, TypeError, IndexError, KeyError):
        return False

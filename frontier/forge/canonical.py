"""Bounded exact canonical forms for finite relations, for scheduling only."""
from collections import defaultdict
from .logic import Fuel


def canonical(rows, *, fuel=None):
    """Rows are (label, unordered, arguments). Only vertices may be renamed.

    Refinement is a branching heuristic. Equality always compares complete
    labelled relations. An unfinished minimum must never escape this function.
    """
    if fuel is None:
        fuel = Fuel(250_000)

    def row(label, unordered, args):
        return label, unordered, tuple(sorted(args)) if unordered else tuple(args)

    rows = {row(*r) for r in rows}
    incident = defaultdict(set)
    for r in rows:
        for x in r[2]:
            incident[x].add(r)

    def component(facts, vertices):
        def encode(indices):
            return tuple(sorted(row(k, u, (indices[x] for x in args)) for k, u, args in facts))

        def twins(x, y):
            # An actual transposition preserving every affected row.
            swap = {x: y, y: x}
            affected = incident[x] | incident[y]
            fuel.take(len(affected))
            return all(row(k, u, (swap.get(v, v) for v in args)) in facts for k, u, args in affected)

        def visit(parts):
            while True:
                fuel.take(len(facts) + len(vertices))
                colors = {x: i for i, cell in enumerate(parts) for x in cell}
                signatures = defaultdict(list)
                for k, u, args in facts:
                    values = tuple(colors[v] for v in args)
                    if u:
                        values = tuple(sorted(values))
                    for pos, v in enumerate(args):
                        signatures[v].append((k, u, -1 if u else pos, values))
                refined = []
                for cell in parts:
                    groups = defaultdict(list)
                    for v in cell:
                        groups[tuple(sorted(signatures[v]))].append(v)
                    refined.extend(groups[k] for k in sorted(groups))
                if len(refined) == len(parts):
                    break
                parts = refined
            choices = [(len(c), i) for i, c in enumerate(parts) if len(c) > 1]
            if not choices:
                return encode(colors)
            _, i = min(choices)
            cell = parts[i]
            best, tried = None, []
            for x in cell:
                if any(twins(x, y) for y in tried):
                    continue
                tried.append(x)
                branch = [[x], [v for v in cell if v != x]]
                code = visit(parts[:i] + branch + parts[i+1:])
                if best is None or code < best:
                    best = code
            return best

        return visit([list(vertices)])

    remaining = set(incident)
    pieces = []
    while remaining:
        stack, vertices, facts = [remaining.pop()], set(), set()
        while stack:
            v = stack.pop()
            vertices.add(v)
            for r in incident[v] - facts:
                facts.add(r)
                for x in r[2]:
                    if x in remaining:
                        remaining.remove(x)
                        stack.append(x)
        pieces.append(component(facts, vertices))
    return tuple(sorted(r for r in rows if not r[2])), tuple(sorted(pieces))

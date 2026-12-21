"""Finite typed procedure grammar. Compilation produces data, never Python."""

from .morphe import term, subst, sort, key


def compile_function(raw):
    p = term(raw)
    fuel = 512

    def expand(t):
        nonlocal fuel
        fuel -= 1
        if fuel < 0:
            raise ValueError("expression budget")
        if not isinstance(t, tuple):
            return t
        op, *args = t
        if op in ("compose", "iterate"):
            a, b = args
            if op == "compose":
                return expand(subst(a, "x", b))
            if type(a) != int or not 0 <= a <= 12:
                raise ValueError("iteration bound")
            result = "x"
            for _ in range(a):
                result = expand(subst(b, "x", result))
            return result
        if op not in ("if", "le", "lt", "eq", "add", "sub", "mul"):
            raise ValueError("integer grammar")
        return (op, *map(expand, args))

    t = expand(p)
    if sort(t, {"x": "Z"}, {}) != "Z":
        raise ValueError("integer output required")
    return t


def strategy(p, d):
    from .core import registry

    def visit(node):
        if isinstance(node, str) and node in registry:
            return [node]
        if not isinstance(node, list) or not node:
            raise ValueError("strategy")
        op, *args = node
        if op == "then" and args:
            return [a for v in args for a in visit(v)]
        if (
            op == "when"
            and len(args) == 3
            and args[0]
            in ("context", "guards", "maps", "goal", "examples", "samples", "graph")
        ):
            a, b = map(visit, args[1:])
            return a if d.get(args[0]) else b
        raise ValueError("unknown instruction")

    actions = visit(p)
    if len(actions) > 32:
        raise ValueError("strategy budget")
    return list(dict.fromkeys(actions))


def candidates(events):
    """Mutate successful schedules by deleting unproductive prefixes."""
    if not events or not events[-1]["reward"]:
        return []
    ops = [e["action"] for e in events]
    proposals = [ops, ops[-1:], ops[::-1]]
    return list({key(v): ["then", *v] for v in proposals}.values())

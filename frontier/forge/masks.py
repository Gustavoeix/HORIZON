"""Evaluate a relational prefix by packing the last variable into one word."""
from .logic import Reader, atomic, need


def plan(form):
    prefix = []
    while form[0] in ("forall", "exists"):
        prefix.append(form[:2])
        form = form[2]
    if len(prefix) != 3:
        return None

    def relational(node):
        if node[0] == "atom":
            return len(node[2]) <= 2 and all(type(x) is int for x in node[2])
        return node[0] in ("!", "&", "|", "->") and all(relational(child) for child in node[1:])

    if relational(form):
        return prefix, form


def repeated_rows(model, sentence, fuel):
    """Estimate whether a relational quotient is worth constructing."""
    reader = Reader()
    reader.read(sentence)
    n = model["order"]
    for name, (_, arity) in reader.signature.items():
        if arity == 2:
            table = model["symbols"][name]["table"]
            seen = set()
            for start in range(0, min(n, 16)*n, n):
                fuel.take(n)
                row = tuple(table[start:start+n])
                if row in seen:
                    return True
                seen.add(row)
    return False


def evaluate(model, prepared, fuel, replay=False):
    need(prepared is not None)
    prefix, body = prepared
    n = model["order"]
    full = (1 << n) - 1
    inner = prefix[-1][1]
    env = {}
    cache = {}

    def compile_node(node):
        op = node[0]
        if op == "atom":
            _, name, args = node
            if inner not in args:
                def scalar():
                    fuel.take()
                    return full if atomic(name, args, model, env) else 0
                return scalar
            pattern = (name, tuple(x == inner for x in args))
            others = [x for x in args if x != inner]

            def mask():
                outer = env[others[0]] if others else None
                key = (pattern, outer)
                fuel.take()
                if key not in cache:
                    fuel.take(n)
                    if replay:
                        bits = 0
                        for i in range(n):
                            env[inner] = i
                            if atomic(name, args, model, env):
                                bits |= 1 << i
                    elif name == "=":
                        bits = full if outer is None else 1 << outer
                    else:
                        table = model["symbols"][name]["table"]
                        if len(args) == 1:
                            values = table
                        elif outer is None:
                            values = table[::n+1]
                        elif args[0] == inner:
                            values = table[outer::n]
                        else:
                            values = table[outer*n:(outer+1)*n]
                        bits = sum(v << i for i,v in enumerate(values))
                    cache[key] = bits
                return cache[key]
            return mask
        # Curry a conjunctive premise so a false scalar guard skips both masks.
        if op == "->" and node[1][0] == "&":
            _, guard, premise = node[1]
            return compile_node(("->", guard, ("->", premise, node[2])))
        left = compile_node(node[1])
        if op == "!":
            return lambda: full ^ left()
        right = compile_node(node[2])

        def combine():
            a = left()
            if a == 0:
                return 0 if op == "&" else full if op == "->" else right()
            if a == full:
                return full if op == "|" else right()
            fuel.take()
            if op == "&":
                return a & right()
            if op == "->":
                a ^= full
            return a | right()
        return combine

    matrix = compile_node(body)

    def visit(level):
        op, variable = prefix[level]
        if level == 2:
            bits = matrix()
            return bits == full if op == "forall" else bool(bits)
        for value in range(n):
            env[variable] = value
            if visit(level+1) == (op == "exists"):
                return op == "exists"
        return op == "forall"

    return visit(0)

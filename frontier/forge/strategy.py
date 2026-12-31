"""Exact reductions for scheduling. These keys are never evidence."""
from itertools import permutations, product
from math import gcd, lcm

from .ir import digest
from .logic import Reader, need, prenex


def _clause(literals):
    # Universally quantified, function-free clauses. Canonicalize bound
    # variables irrespective of binder order, equality orientation and
    # disjunct order. Predicate vocabulary remains part of the signature.
    names = sorted({x for _, _, args in literals for x in args})
    need(len(names) <= 5 and len(literals) <= 32)
    def encode(order):
        indices = dict(zip(order, range(len(order))))
        row = set()
        for sign, name, args in literals:
            values = tuple(indices[x] for x in args)
            row.add((sign, name, tuple(sorted(values)) if name == "=" else values))
        return tuple(sorted(row))
    return min(map(encode, permutations(names)))


def _formula(text):
    prefix, body = prenex(Reader().read(text))
    need(all(universal for universal, _ in prefix))

    def flatten(node):
        if node[0] == "|":
            yield from flatten(node[1])
            yield from flatten(node[2])
        else:
            need(node[0] == "lit" and all(type(a) is int for a in node[3]))
            yield (node[1], node[2], node[3])
    return _clause(list(flatten(body)))


def _logical(p):
    if p["kind"] == "relational_consequence":
        from .relational import parse
        _, axioms, goal, _ = parse(p)
        def normalize(row):
            return _clause([(s > 0, "=" if k == "eq" else k, a) for s, k, a in row])
    else:
        from .first_order import parse
        parse(p)
        axioms, goal = p["axioms"], p["goal"]
        normalize = _formula
    assumptions = tuple(sorted(set(map(normalize, axioms))))
    return ["universal_clauses", assumptions, normalize(goal)]


def _sign(p):
    if p["kind"] == "quadratic_nonnegative":
        from .quadratic import matrix
        a = matrix(p)
        need(len(a) == 2)
        # q(x,y)=y²p(x/y). The missing y=0 line follows by continuity.
        row, domain = [a[1][1], 2*a[0][1], a[0][0]], "R"
    else:
        from .signs import reduce_problem
        row, domain = reduce_problem(p)
    scale = lcm(*(x.denominator for x in row))
    values = [int(x*scale) for x in row]
    while len(values) > 1 and values[-1] == 0:
        values.pop()
    divisor = gcd(*values) or 1
    return ["nonnegative", domain, [v//divisor for v in values]]


def _graph(test):
    if test["kind"] == "motif_count_identity":
        from .motif import _parse
        adj = _parse(test)
        goal = "injective_count"
    else:
        from .folding import parse
        adj = parse(test)
        goal = "hom_density"
    # Isolated vertices cancel only for homomorphism densities. The
    # injective counting parser rejects them. Avoid factorial work above 7.
    active = [v for v, row in enumerate(adj) if row]
    need(len(active) <= 7)
    groups = {}
    for v in active:
        groups.setdefault(len(adj[v]), []).append(v)
    orders = product(*(permutations(groups[k]) for k in sorted(groups)))
    def adjacency(parts):
        order = [v for row in parts for v in row]
        return tuple(int(x in adj[y]) for i,x in enumerate(order) for y in order[:i])
    features = {(goal, len(adj[v]), tuple(sorted(len(adj[w]) for w in adj[v]))) for v in active}
    return digest([goal, len(active), min(map(adjacency, orders))]), features


def profile(test, audit):
    """Conservative fallback to the existing interpreted or exact key."""
    kind = test.get("kind")
    try:
        if kind in ("graph_density_bound", "motif_count_identity"):
            return _graph(test)
        if kind in ("global_polynomial_sign", "quadratic_nonnegative"):
            form = _sign(test)
            features = {"domain/" + form[1]}
            features.update(("power", i, v > 0) for i,v in enumerate(form[2]) if v)
            return digest(form), features
        if kind in ("first_order_consequence", "relational_consequence"):
            form = _logical(test)
            features = {("goal", sign, symbol, args) for sign, symbol, args in form[2]}
            features.update(("premise", row) for row in form[1])
            return digest(form), features
        if kind == "uniform_reachability":
            from .reachability import _parse
            _, rules = _parse(test)
            return digest(["guarded_translations", sorted(set(rules))]), set(rules)
    except (KeyError, ValueError, TypeError, IndexError, RecursionError, ArithmeticError):
        pass
    key = audit.get("effective_key") or digest(test)
    return key, {key}


def semantic_key(test, audit):
    return profile(test, audit)[0]


def prediction(p):
    return digest([" ".join(p[x].casefold().split()) for x in ("bridge", "discriminator")])


def plan_key(p, question, plans):
    # Premises are a conjunction of earlier predictions. Use their proof
    # structure recursively, never a host-supplied family name or a route ID.
    parents = sorted({plans[i] for i in p.get("via", [])})
    return digest([p["gap"], question, p.get("expect", "proof"), parents])

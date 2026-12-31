"""Exact reductions for scheduling. These keys are never evidence."""
from collections import defaultdict
from math import gcd, lcm

from .canonical import canonical
from .ir import digest
from .logic import Fuel, Reader, need, prenex


def _clause(literals, fuel):
    # Preserve argument order, nested terms and shared variables. An equality
    # alone has an unordered pair of endpoints. Function nodes are separate
    # vertices with an ordered row naming their result and arguments.
    rows, terms = [], {}

    def vertex(t):
        if type(t) in (int, str):
            return t
        if t not in terms:
            v = ("term", len(terms))
            terms[t] = v
            args = tuple(vertex(x) for x in t[1])
            rows.append(((0, True, t[0]), False, (v, *args)))
        return terms[t]

    for sign, name, args in literals:
        rows.append(((1, sign, name), name == "=", tuple(vertex(x) for x in args)))
    return canonical(rows, fuel=fuel)


def _formula(text, fuel):
    prefix, body = prenex(Reader().read(text))
    need(all(universal for universal, _ in prefix))

    def cnf(node):
        if node[0] == "lit":
            return [(node[1:],)]
        a, b = cnf(node[1]), cnf(node[2])
        if node[0] == "&":
            return a+b
        fuel.take(len(a)*sum(map(len,b)) + len(b)*sum(map(len,a)))
        return [x+y for x in a for y in b]

    return [_clause(row, fuel) for row in cnf(body)]


def _logical(p):
    fuel = Fuel(250_000)
    if p["kind"] == "relational_consequence":
        from .relational import clause
        need(set(p) == {"kind", "axioms", "goal"} and type(p["axioms"]) is list and len(p["axioms"]) <= 64)
        signature = {"eq": 2}
        axioms = [clause(a, signature) for a in p["axioms"]]
        goal = clause(p["goal"], signature)

        def normalize(row):
            return [_clause([(s > 0, "=" if k == "eq" else k, a) for s,k,a in row], fuel)]
    else:
        from .first_order import parse
        parse(p)
        axioms, goal = p["axioms"], p["goal"]

        def normalize(row):
            return _formula(row, fuel)

    assumptions = tuple(sorted({c for a in axioms for c in normalize(a)}))
    return ["universal_clauses", assumptions, tuple(sorted(set(normalize(goal))))]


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
    # Schedule independently of solver-specific enumeration/grounding caps.
    need(set(test) == {"kind", "vertices", "edges"})
    n, edges = test["vertices"], test["edges"]
    need(type(n) is int and type(edges) is list and 0 < len(edges) <= 4096)
    adj = defaultdict(set)
    for edge in edges:
        need(type(edge) is list and len(edge) == 2 and all(type(x) is int and 0 <= x < n for x in edge))
        x, y = edge
        need(x != y and y not in adj[x])
        adj[x].add(y)
        adj[y].add(x)
    goal = "injective_count" if test["kind"] == "motif_count_identity" else "hom_density"
    active = list(adj)
    form = canonical(("edge", True, edge) for edge in edges)
    features = {(goal, len(adj[v]), tuple(sorted(len(adj[w]) for w in adj[v]))) for v in active}
    return digest([goal, n if goal == "injective_count" else len(active), form]), features


def _schemata(test):
    from .metasynthesis import Language, _var
    lang = Language(test)
    fuel = Fuel(250_000)

    def normalize(body, head):
        def skeleton(t, args):
            if _var(t):
                args.append(t)
                return (0,)
            if type(t) is str:
                return (1, t)
            return (2, t[0], tuple(skeleton(x, args) for x in t[1:]))
        rows = []
        for i, t in enumerate((*body, head)):
            args = []
            label = (i == len(body), skeleton(t, args))
            rows.append((label, False, args))
        return canonical(rows, fuel=fuel)

    assumptions = {normalize(r.body, r.head) for r in lang.rules.values()}
    goal = normalize([], lang.goal)
    return digest([test["kind"], sorted(lang.facts, key=digest), sorted(assumptions), goal]), {
        ("rule", digest(r)) for r in assumptions} | {("witness", digest(goal))}


def _equations(test):
    from .correspondence import parse
    a = parse(test)
    # Equation orientation is free, but scaling can change torsion solutions.
    equations = sorted({min(tuple(r),tuple(-x for x in r)) for r in a})
    rows = [(("variable",0),False,(j,)) for j in range(len(a[0]))]
    for i,r in enumerate(equations):
        poles = ((i,1),(i,-1))
        rows.append((("equation",0),True,poles))
        for j,x in enumerate(r):
            if x:
                rows.append((("weight",abs(x)),False,(poles[int(x<0)],j)))
    return digest([test["kind"],canonical(rows)]), {
        ("support", tuple(sorted(abs(x) for x in r if x))) for r in a}


def profile(test, audit):
    """Conservative fallback to the existing interpreted or exact key."""
    kind = test.get("kind")
    try:
        if kind == "additive_density":
            return _equations(test)
        if kind == "metasynthesis":
            return _schemata(test)
        if kind in ("graph_density_bound", "motif_count_identity"):
            return _graph(test)
        if kind in ("global_polynomial_sign", "quadratic_nonnegative"):
            form = _sign(test)
            features = {"domain/" + form[1]}
            features.update(("power", i, v > 0) for i,v in enumerate(form[2]) if v)
            return digest(form), features
        if kind in ("first_order_consequence", "relational_consequence"):
            form = _logical(test)
            features = {("goal", row) for row in form[2]}
            features.update(("premise", row) for row in form[1])
            return digest(form), features
        if kind in ("avoidance_density","infinite_avoidance"):
            from .windows import _shapes
            k, shapes = _shapes(test)
            if shapes:
                # Dilation splits N into independent residue classes. Global
                # reflection preserves finite windows and periodic witnesses.
                g = gcd(*(x for e in shapes for x in e)) or 1
                norm = [tuple(x//g for x in e) for e in shapes]
                reflected = sorted(tuple(e[-1]-x for x in reversed(e)) for e in norm)
                form = min(norm,reflected)
                return digest(["translated",k,form]), set(form)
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

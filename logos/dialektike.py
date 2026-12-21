"""Small proof-producing calculus with local contexts and shared sequents."""

from .morphe import alpha, key


def derive(s, budget, reverse=False):
    proof = {}
    cuts = []
    active = set()
    spent = 0

    def node(c, g, rule, refs=()):
        k = key([c, g])
        proof[k] = dict(context=c, goal=g, rule=rule, refs=refs)
        return k

    def solve(c, g):
        nonlocal spent
        k = key([c, g])
        if k in proof:
            return k
        if k in active or spent >= budget:
            return
        spent += 1
        active.add(k)
        try:
            if any(alpha(g) == alpha(h) for h in c):
                return node(c, g, "given")
            if g == ("true",) or isinstance(g, tuple) and g[0] == "eq" and g[1] == g[2]:
                return node(c, g, "refl")
            if isinstance(g, tuple) and g[0] == "implies":
                a = solve(c + (g[1],), g[2])
                if a:
                    return node(c, g, "intro", [a])
            if isinstance(g, tuple) and g[0] == "and":
                a = solve(c, g[1])
                b = solve(c, g[2])
                if a and b:
                    return node(c, g, "pair", [a, b])
            rules = [h for h in c if isinstance(h, tuple) and h[0] == "implies"]
            if reverse:
                rules.reverse()
            for h in rules:
                if h[2] != g:
                    continue
                a = solve(c, h[1])
                if a:
                    return node(c, g, "mp", [node(c, h, "given"), a])
                cuts.append(dict(validity=[c, h[1]], utility=[c + (h[1],), g]))
            for h in c:
                if isinstance(h, tuple) and h[0] == "and" and g in h[1:]:
                    return node(c, g, "project", [node(c, h, "given")])
        finally:
            active.remove(k)

    root = solve(s.gamma, s.G[0])
    return dict(root=root, nodes=proof, cuts=cuts, spent=spent)


def congruence(s, budget):
    """Ground congruence closure with an ordered equality trace."""
    from itertools import combinations
    from .morphe import binders

    terms = {}
    facts = []

    def collect(t):
        if t in terms:
            return
        if isinstance(t, tuple) and t[0] not in binders:
            for a in t[1:]:
                collect(a)
        terms[t] = t

    for h in s.gamma + s.G:
        if isinstance(h, tuple) and h[0] == "eq":
            collect(h[1])
            collect(h[2])

    def root(t):
        while terms[t] != t:
            t = terms[t]
        return t

    def join(x, y, reason):
        a, b = root(x), root(y)
        if a != b:
            terms[b] = a
            facts.append((x, y, reason))

    for h in s.gamma:
        if isinstance(h, tuple) and h[0] == "eq":
            join(h[1], h[2], "given")
    spent = 0
    while spent < budget:
        before = len(facts)
        table = {}
        for t in terms:
            if not isinstance(t, tuple) or t[0] in binders:
                continue
            sig = (t[0], tuple(root(x) for x in t[1:]))
            join(t, table.setdefault(sig, t), "congruence")
            spent += 1
            if spent >= budget:
                break
        if before == len(facts):
            break
    return dict(trace=facts, spent=spent)


def specialize(s, d, budget):
    """Eliminate a universal quantifier by matching its consequent against the goal."""
    from .aphairesis import unify
    from .morphe import subst

    env = d.get("objects", {})
    sig = d.get("signature", {})
    fresh = "fresh"
    while fresh in env:
        fresh += "_"
    candidates = []
    for i, h in enumerate(s.gamma):
        if not isinstance(h, tuple) or h[0] != "forall":
            continue
        _, x, t, body = h
        opened = subst(body, x, fresh)
        conditional = isinstance(opened, tuple) and opened[0] == "implies"
        target = opened[2] if conditional else opened
        binding = unify(target, s.G[0], {**env, fresh: t}, sig, {fresh})
        if not binding or fresh not in binding:
            continue
        value = binding[fresh]
        instance = subst(body, x, value)
        candidate = dict(source=i, witness=value, instance=instance)
        if not conditional or instance[1] in s.gamma:
            return dict(specialization=candidate)
        candidates.append(dict(**candidate, missing=instance[1]))
        if len(candidates) >= budget:
            break
    return dict(candidates=candidates)

def propose_cuts(context, goal):
    """Propose bounded backwards lemmas; membership here grants no theorem."""
    from .goal_distance import _estimate, _UNKNOWN

    # A route can close by reaching the goal, or by reaching the negation of a
    # known premise. Traverse implication consequents backward only to depth 3.
    todo = {goal, *(("not", h) for h in context[:64])}
    found = {}
    rules = [h for h in context[:64] if isinstance(h, tuple) and h[0] == "implies"]
    known = set(context)
    for _ in range(3):
        more = set()
        for _, a, b in rules:
            if b in todo and a != goal and a not in known and a not in found:
                cost = _estimate(context, a)
                if cost < _UNKNOWN:
                    found[a] = cost
                more.add(a)
        if not more - todo:
            break
        todo.update(more)
    return tuple(sorted(found, key=lambda x: (found[x], key(x)))[:8])

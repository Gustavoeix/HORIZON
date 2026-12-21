"""Proof-state graph. Each node is a conjunction of local sequents."""

import json
from .morphe import key, term, alpha, wire, sort, free, subst, binders
from math import log, sqrt
from random import Random
from .goal_distance import scorer


def _domain(s):
    # Read the same typed declarations as the original MIR goal. An unrelated
    # or untyped mathematical state never licenses quantifier instantiation.
    raw = getattr(s, "O", None)
    if not isinstance(raw, str):
        return None
    parsed = json.loads(raw)
    if not isinstance(parsed, list) or len(parsed) != 3:
        return None
    env, sig, _ = parsed
    return env, sig


def _witnesses(c, g, domain):
    env, sig = domain
    stack = [(x, frozenset()) for x in reversed(c + (g,))]
    seen = set()
    choices = {}

    def add(t, bound):
        # Subterms depending on an enclosing binder cannot escape its scope.
        if free(t) & bound:
            return
        try:
            typ = sort(t, env, sig)
        except (ValueError, KeyError, TypeError):
            return
        row = choices.setdefault(typ, {})
        if len(row) < 16:
            row[t] = None

    for _ in range(128):
        if not stack:
            break
        t, bound = stack.pop()
        if (t, bound) in seen:
            continue
        seen.add((t, bound))
        add(t, bound)
        if isinstance(t, tuple):
            if t[0] in binders:
                stack.append((t[3], bound | {t[1]}))
            else:
                stack.extend((a, bound) for a in reversed(t[1:]))

    for i, (v, typ) in enumerate(sorted(env.items())):
        if i >= 128:
            break
        row = choices.setdefault(typ, {})
        if len(row) < 16:
            row[v] = None
    return choices


def _lemma(proposal, domain):
    if domain is None:
        raise ValueError("typed search lemma requires declarations")
    x = term(proposal)
    if sort(x, *domain) != "Bool":
        raise ValueError("search lemma must be a proposition")
    return x


def moves(state, domain=None, proposals=(), focus=False):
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
    if focus:
        for i in range(1, len(state)):
            yield ["focus", i], (state[i], *state[:i], *state[i+1:])
    for lemma in proposals:
        if lemma != g and lemma not in c:
            yield emit(["cut", lemma], (c, lemma), (c + (lemma,), g))
    choices = {}
    if domain and (
        isinstance(g, tuple) and g[0] == "exists"
        or any(isinstance(h, tuple) and h[0] == "forall" for h in c)
    ):
        choices = _witnesses(c, g, domain)
    if isinstance(g, tuple):
        if g[0] == "and":
            yield emit("split", (c, g[1]), (c, g[2]))
        if g[0] == "or":
            for v in g[1:]:
                yield emit("choose", (c, v))
        if g[0] == "implies":
            yield emit("intro", (c + (g[1],), g[2]))
        if g[0] == "not":
            yield emit("not_intro", (tuple(dict.fromkeys(c + (g[1],))), ("false",)))
        if g[0] == "exists":
            for v in choices.get(g[2], ()):
                yield emit(["exists_intro", v], (c, subst(g[3], g[1], v)))
    for i, h in enumerate(c):
        if not isinstance(h, tuple):
            continue

        def extend(*xs):
            return tuple(dict.fromkeys(c + xs))

        if h[0] == "forall":
            for v in choices.get(h[2], ()):
                instance = subst(h[3], h[1], v)
                if instance not in c:
                    yield emit(["forall_elim", i, v], (extend(instance), g))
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
    if not isinstance(x, (list, tuple)):
        raise ValueError("search frontier")
    pairs = []
    for pair in x:
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                or not isinstance(pair[0], (list, tuple))):
            raise ValueError("search obligation")
        c, g = pair
        pairs.append((tuple(map(term, c)), term(g)))
    return tuple(pairs)


def check(s, r):
    if not isinstance(r, dict):
        return False
    if "mixed" in r:
        from .mixed_search import check as check_mixed
        return check_mixed(s, r["mixed"])
    if "induction" in r:
        from .search_routes import check_induction
        return check_induction(s, r["induction"])
    path = r.get("path")
    if not isinstance(path, (tuple, list)) or not 1 <= len(path) <= 4096:
        return False
    current = ((s.gamma, s.G[0]),)
    domain = _domain(s)
    try:
        for why, nxt in path:
            if not current:
                return False
            proposed = decode(nxt)
            label = wire(why)
            named = why[0] if isinstance(why, (list, tuple)) and why else None
            lemmas = (_lemma(why[1], domain),) if named == "cut" and len(why) == 2 else ()
            if not any(t == proposed and wire(rule) == label
                       for rule, t in moves(current, domain, lemmas, named == "focus")):
                return False
            current = proposed
    except (ValueError, TypeError, IndexError, KeyError, RecursionError):
        return False
    return not current


def explore(s, d, limit, checkpoint=None):
    root = ((s.gamma, s.G[0]),)
    base = key(root)
    domain = _domain(s)
    method = d.get("algorithm", "astar" if len(s.gamma) < 6 else "beam")
    if method in ("neural_astar", "neural_mcts"):
        from .neural_search import run as neural_search
        return neural_search(s, d, limit, checkpoint)
    if method == "mixed":
        from .mixed_search import explore as mixed
        return mixed(s, d, limit, checkpoint)
    if method == "bidirectional":
        from .search_routes import bidirectional
        return bidirectional(s, limit, checkpoint)
    if method == "hierarchical":
        from .search_routes import hierarchical
        return hierarchical(s, d, limit, checkpoint)
    if method not in ("astar", "beam", "best", "iddfs", "mcts"):
        raise ValueError("algorithm")
    width = d.get("width", 8)
    if type(width) != int or not 1 <= width <= 256:
        raise ValueError("width")

    ranking = d.get("search_heuristic", "structural")
    if ranking not in ("legacy", "structural"):
        raise ValueError("search_heuristic")
    from .search_policy import prior

    supplied = d.get("search_lemmas", [])
    if not isinstance(supplied, (list, tuple)) or len(supplied) > 8:
        raise ValueError("search_lemmas accepts at most 8 typed proposals")
    try:
        proposals = tuple(dict.fromkeys(_lemma(x, domain) for x in supplied))
    except (KeyError, TypeError):
        raise ValueError("ill-typed search lemma") from None
    abduction = d.get("search_abduction", False)
    if type(abduction) is not bool:
        raise ValueError("search_abduction expects a boolean")
    policy = d.get("_search_policy", {})
    adaptive_mcts = d.get("mcts_policy", "adaptive")
    if adaptive_mcts not in ("adaptive", "uniform"):
        raise ValueError("mcts_policy")
    estimate = scorer()
    estimates = {}

    def all_moves(state):
        if d.get("_focus") and len(state) > 1:
            i = min(range(len(state)), key=lambda j: (estimate((state[j],)), j))
            if i:
                focused = next((x for x in moves(state, domain, focus=True)
                                if x[0] == ["focus", i]), None)
                if focused is not None:
                    return iter((focused,))
        candidates = proposals
        if abduction and domain and len(candidates) < 8:
            from .dialektike import propose_cuts
            c, g = state[0]
            candidates += tuple(x for x in propose_cuts(c, g) if x not in candidates)
        return moves(state, domain, candidates[:8])

    def guidance(current, step):
        reason, target = step
        return prior(policy, current, reason, target)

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
            search_heuristic=ranking if method in ("astar", "best", "beam") else "unused",
            neural_guidance=bool(policy) and ranking != "legacy",
            visited=len(nodes),
            pruned=z["pruned"],
        )

    def score(k):
        v = nodes[k]
        n = len(v["state"])
        if ranking == "legacy":
            if method == "astar":
                return (v["depth"] + int(n > 0), n)
            return (n, v["depth"])
        if k not in estimates:
            estimates[k] = estimate(decode(v["state"]))
        structural = estimates[k]
        if method == "astar":
            # A move touches only one obligation and cannot remove its distinct
            # tail. Hence n is a consistent lower bound. Learned or structural
            # signals break ties only; they never certify or prune A* edges.
            return (v["depth"] + n, structural, -v.get("guide", 0), n)
        return (structural, -v.get("guide", 0), n, v["depth"])

    while spent < limit and len(nodes) < 2048:
        if method == "mcts":
            k = base
            while True:
                v = nodes[k]
                ch = v["children"]
                state = decode(v["state"])
                if "todo" not in v:
                    v["todo"] = list(all_moves(state))
                    if adaptive_mcts == "adaptive":
                        v["todo"].sort(key=lambda step: (estimate(step[1]), -guidance(state, step)))
                live = [a for a in ch if not nodes[a].get("exhausted")]
                if adaptive_mcts == "adaptive":
                    closing = next((a for a in live if len(nodes[a]["state"]) == 1
                                    and estimate(decode(nodes[a]["state"])) == (0, 0)), None)
                    if closing is not None:
                        k = closing
                        continue
                widening = 1 + int(sqrt(v["visits"]))
                if adaptive_mcts == "adaptive" and ch:
                    widening += min(3, len(ch) - len(live))
                if v["todo"] and (not live or len(ch) < widening):
                    break
                if not live:
                    v["exhausted"] = True
                    k = v["parent"]
                    if k is None:
                        break
                    continue
                k = max(
                    live,
                    key=lambda a: (
                        nodes[a]["value"] / max(1, nodes[a]["visits"])
                        + sqrt(2 * log(v["visits"] + 2) / max(1, nodes[a]["visits"]))
                        + (nodes[a].get("guide", 0) / (1 + nodes[a]["visits"])
                           if adaptive_mcts == "adaptive" else 0)
                    ),
                )
            if k is None:
                front.clear()
                break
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
            candidates = all_moves(decode(v["state"]))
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
                guide=guidance(decode(v["state"]), (why, t)) if policy else 0,
            )
            if not t:
                return finish(h)
            if method == "mcts":
                v["children"].append(h)
                k = h
                rng = Random(z["steps"])
                for _ in range(6):
                    choices = list(all_moves(t))
                    if not choices:
                        break
                    if adaptive_mcts == "adaptive" and rng.random() < 0.75:
                        _, t = min(choices, key=lambda step: (estimate(step[1]), -guidance(t, step)))
                    else:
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
        search_heuristic=ranking if method in ("astar", "best", "beam") else "unused",
        visited=len(nodes),
        pruned=z["pruned"],
        **({"cursor": z} if (front or method == "iddfs" and z["bound"] < 64)
           and len(nodes) < 2048 else {}),
    )

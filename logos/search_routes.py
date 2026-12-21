"""Bounded bidirectional implication search and scoped natural induction."""
import json
from collections import deque
from dataclasses import replace

from .morphe import free, key, subst, wire


def bidirectional(s, limit, cursor=None):
    """Meet forward reachability from premises and backward reachability to goal."""
    from .search import moves
    c, g = s.gamma, s.G[0]
    scope = key([c, g])
    end = key(g)
    forward, backward = {}, {}
    for i, h in enumerate(c):
        if isinstance(h, tuple) and h[0] == "implies" and h[1] != h[2]:
            a, b = key(h[1]), key(h[2])
            forward.setdefault(a, []).append((b, i))
            backward.setdefault(b, []).append((a, i))
    start = {key(h): None for h in c if key(h) in forward or key(h) == end}
    if cursor:
        if cursor.get("scope") != scope or cursor.get("route") != "bidirectional":
            raise ValueError("bidirectional cursor")
        left, right = deque(cursor["left"]), deque(cursor["right"])
        prev, nxt = dict(cursor["prev"]), dict(cursor["next"])
    else:
        left, right = deque(start), deque([end])
        prev, nxt = dict(start), {end: None}
    spent = 0
    meet = end if end in prev else None
    while meet is None and left and right and spent < limit:
        # Alternate direction on exact ties and retain both queues on suspension.
        ahead = len(left) < len(right) or len(left) == len(right) and (len(prev) + len(nxt)) % 2 == 0
        queue, graph, own, other = (left, forward, prev, nxt) if ahead else (right, backward, nxt, prev)
        u = queue.popleft()
        spent += 1
        for v, rule in graph.get(u, ()):
            if v in own:
                continue
            own[v] = (u, rule)
            queue.append(v)
            if v in other:
                meet = v
                break

    data = dict(spent=spent, algorithm="bidirectional",
                forward_reached=len(prev), backward_reached=len(nxt))
    if meet is None:
        if left and right:
            data["cursor"] = dict(route="bidirectional", scope=scope, left=list(left),
                                  right=list(right), prev=prev, next=nxt)
        return data

    # Stitch actual premise indices together and emit ordinary proof moves.
    # This is not a shortest-proof claim; the frontiers may have uneven depths.
    backtrack, t = [], meet
    while prev[t] is not None:
        t, i = prev[t]
        backtrack.append(i)
    chain = list(reversed(backtrack))
    t = meet
    while nxt[t] is not None:
        t, i = nxt[t]
        chain.append(i)
    state = ((c, g),)
    path = []
    for i in chain:
        if g in state[0][0]:
            break
        fact = c[i][2]
        if fact in state[0][0]:
            continue
        transition = next(((r, u) for r, u in moves(state) if r == ["forward", i]), None)
        if transition is None:
            # An independently available closure may preempt the ordinary edge.
            transition = next(((r, u) for r, u in moves(state) if not u), None)
        if transition is None:
            raise ValueError("cannot stitch implication path")
        path.append(transition)
        state = transition[1]
        if not state:
            break
    if state:
        closure = next(((r, u) for r, u in moves(state) if not u), None)
        if closure is None:
            raise ValueError("cannot close implication path")
        path.append(closure)
    return dict(data, path=path)


def induction_goals(s):
    g = s.G[0]
    if not (isinstance(g, tuple) and g[0] == "forall" and g[2] == "N"):
        return None
    decls = getattr(s, "O", None)
    if not isinstance(decls, str):
        return None
    env, sig, carriers = json.loads(decls)
    # No premise is allowed to mention the fresh name, including free variables
    # not appearing in the goal. Alpha-renaming during substitution is separate.
    taken = set(env) | set().union(*(free(t) for t in s.gamma + s.G))
    fresh = "inductive_index"
    while fresh in taken:
        fresh += "_"
    if len(fresh) > 64:
        return None
    _, x, _, body = g
    zero = subst(body, x, ("nat", 0))
    hyp = subst(body, x, fresh)
    successor = subst(body, x, ("add", fresh, ("nat", 1)))
    a = replace(s, G=(zero,))
    b = replace(s, O=wire([{**env, fresh: "N"}, sig, carriers]),
                gamma=s.gamma + (hyp,), G=(successor,))
    return a, b


def hierarchical(s, d, limit, cursor=None):
    """Induction over naturals. Every component uses the ordinary checked search."""
    from .search import check, explore
    goals = induction_goals(s)
    if goals is None:
        return dict(explore(s, dict(d, algorithm="best", _focus=True), limit, cursor),
                    algorithm="hierarchical")
    scope = key([s.O, s.gamma, s.G])
    if cursor and (cursor.get("route") != "induction" or cursor.get("scope") != scope):
        raise ValueError("induction cursor")
    paths = list(cursor["paths"]) if cursor else []
    resume = cursor.get("subcursor") if cursor else None
    spent = 0
    if len(paths) > 1 or any(not check(goal, {"path": path}) for goal, path in zip(goals, paths)):
        raise ValueError("induction prefix")
    for s1 in goals[len(paths):]:
        left = limit - spent
        if left <= 0:
            return dict(spent=spent, algorithm="hierarchical", obligations=[g.G[0] for g in goals[len(paths):]],
                        cursor=dict(route="induction", scope=scope, paths=paths, subcursor=None))
        r = explore(s1, dict(d, algorithm="astar"), left, resume)
        resume = None
        spent += r["spent"]
        if not check(s1, r):
            pending = r.get("cursor")
            return dict(spent=spent, algorithm="hierarchical",
                        obligations=[g.G[0] for g in goals[len(paths):]],
                        **({"cursor": dict(route="induction", scope=scope, paths=paths, subcursor=pending)}
                           if pending else {}))
        paths.append(r["path"])
    return dict(spent=spent, algorithm="hierarchical", induction=paths)


def check_induction(s, paths):
    from .search import check
    goals = induction_goals(s)
    return (goals is not None and isinstance(paths, (tuple, list)) and len(paths) == 2
            and all(check(g, {"path": p}) for g, p in zip(goals, paths, strict=True)))

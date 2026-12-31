"""Search for tree laws with matching marginals. Replay by marked hulls.

A bag represents the stationary random walk law on its tree. Its boundary
marginal depends only on the minimal tree spanning the marked boundary.
The gluing proof and repeatable extension rule are in docs/TREE-GLUING.md.
"""
from itertools import combinations

from .logic import Fuel, Limit, need


def _distances(adj, bag):
    table = {}
    for u in bag:
        frontier = [u]
        table[u, u] = 0
        for v in frontier:
            for w in adj[v] & bag:
                if (u, w) not in table:
                    table[u, w] = table[u, v] + 1
                    frontier.append(w)
        if len(frontier) != len(bag):
            return None
    return table


def search(adj, budget):
    fuel = Fuel(budget)
    vertices = frozenset(i for i, row in enumerate(adj) if row)
    if len(vertices) > 12:
        return None, 0
    trees = {}

    def grow(covered, bags, parents):
        if covered == vertices:
            return [dict(vertices=sorted(b), parent=j) for b, j in zip(bags, parents)]
        for bag, dist in trees.items():
            fuel.take()
            overlap = covered & bag
            fresh = bag - covered
            if not fresh or not overlap:
                continue
            if any(adj[x] & (covered - overlap) for x in fresh):
                continue
            for index, old in enumerate(bags):
                fuel.take()
                if overlap <= old and all(dist[i, j] == trees[old][i, j] for i, j in combinations(overlap, 2)):
                    result = grow(covered | bag, bags + [bag], parents + [index])
                    if result:
                        return result
                    break
        return None

    try:
        for n in range(len(vertices), 1, -1):
            for subset in combinations(sorted(vertices), n):
                fuel.take()
                bag = frozenset(subset)
                if sum(len(adj[x] & bag) for x in bag) == 2*(n-1):
                    dist = _distances(adj, bag)
                    if dist:
                        trees[bag] = dist
        for root in trees:
            result = grow(root, [root], [None])
            if result:
                return result, fuel.used
    except Limit:
        pass
    return None, fuel.used


def _hull(adj, bag, marks):
    """Trim unmarked leaves by rooted recursion, preserving edge lengths."""
    def walk(v, parent):
        children = [walk(u, v) for u in adj[v] & bag if u != parent]
        keep = tuple(sorted(child for child in children if child is not None))
        if keep or v in marks:
            return (v if v in marks else -1, keep)
    return walk(min(marks), None)


def replay(adj, steps):
    need(type(steps) is list and 1 <= len(steps) <= len(adj))
    covered, bags, laws = set(), [], []
    for i, step in enumerate(steps):
        need(type(step) is dict and set(step) == {"vertices", "parent"})
        vs, j = step["vertices"], step["parent"]
        need(type(vs) is list and 2 <= len(vs) <= len(adj)
             and all(type(x) is int and 0 <= x < len(adj) for x in vs))
        bag = set(vs)
        need(len(vs) == len(bag) and bag - covered)
        # Independently establish treehood before traversing a marked hull.
        seen = {vs[0]}
        queue = [vs[0]]
        for v in queue:
            for u in (adj[v] & bag) - seen:
                seen.add(u)
                queue.append(u)
        need(seen == bag and sum(len(adj[v] & bag) for v in bag) == 2*(len(bag)-1))
        boundary = covered & bag
        if i == 0:
            need(j is None)
        else:
            need(type(j) is int and 0 <= j < i and boundary and boundary <= bags[j])
            need(_hull(adj, bag, boundary) == _hull(adj, bags[j], boundary),
                 "boundary distributions need not agree")
            # Every fresh copy draws its interior conditionally on this same
            # boundary. The original parent distribution is preserved.
            shared = sum(len(adj[v] & boundary) for v in boundary)//2
            laws.append(dict(bag=i, boundary=sorted(boundary), add_vertices=len(bag-boundary),
                             add_edges=len(bag)-1-shared))
        covered |= bag
        bags.append(bag)
    edges = [(v, w) for v, row in enumerate(adj) for w in row if v < w]
    need(all(any(v in b and w in b for b in bags) for v, w in edges), "uncovered edge")
    return dict(accepted=True, polarity="proof", work=len(steps),
                scope="t(H,G) >= t(K2,G)^|E(H)| for all finite nonempty simple hosts",
                theory=dict(rule="repeat_tree_over_fixed_boundary", bags=steps, extensions=laws,
                            base_edges=len(edges), exponent="base_edges + sum(copies_i * add_edges_i)"))


def extend(problem, certificate, *, bag, copies=1):
    """Instantiate a learned gluing rule on fresh vertices without search."""
    from .engine import verify
    from .ir import digest
    from .explore_routes import TAG
    source = verify(problem, certificate)
    need(source.get("accepted") and source.get("theory", {}).get("rule") == "repeat_tree_over_fixed_boundary",
         "a replayed tree gluing is required")
    theory = source["theory"]
    need(type(bag) is int and 1 <= bag < len(theory["bags"]))
    law = theory["extensions"][bag-1]
    need(type(copies) is int and copies > 0 and problem["vertices"] + copies*law["add_vertices"] <= 24,
         "expanded pattern exceeds the native vertex bound")
    parts = theory["bags"][:]
    vertices = set(parts[bag]["vertices"])
    fresh = sorted(vertices - set(law["boundary"]))
    n = problem["vertices"]
    edges = list(problem["edges"])
    for _ in range(copies):
        rename = {x:n+i for i,x in enumerate(fresh)}
        for x,y in problem["edges"]:
            if x in vertices and y in vertices and (x in rename or y in rename):
                edges.append([rename.get(x,x),rename.get(y,y)])
        n += len(fresh)
        parts.append(dict(vertices=sorted(rename.get(x,x) for x in vertices), parent=parts[bag]["parent"]))
    target = dict(problem, vertices=n, edges=edges)
    key = digest(target)
    proof = dict(kind=TAG, problem=key, receipt=dict(contract=key, bags=parts))
    check = verify(target, proof)
    need(check.get("accepted"), "failed to validate extended pattern")
    return dict(problem=target, certificate=proof, replay=check)

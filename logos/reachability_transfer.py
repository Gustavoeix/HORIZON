"""CE-guided transport of finite reachability invariants via observational quotients."""

from collections import deque
from .morphe import key

FRAGMENT = "finite_graph_reachability"
SCHEME = "finite_quotient_reachability_v1"
MAX_N = 256
MAX_EDGES = 8192
MAX_WORK = 2_000_000
SCOPE = "reachability of the submitted target vertex from the submitted start vertex"


def _int(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError("integer outside supported range")
    return value


def _parse(spec):
    if type(spec) is not dict or set(spec) != {"kind", "vertices", "edges", "observation", "start", "target"}:
        raise ValueError("expected complete finite graph specification")
    if spec["kind"] != FRAGMENT:
        raise ValueError("reachability fragment")
    n = _int(spec["vertices"], 1, MAX_N)
    start = _int(spec["start"], 0, n - 1)
    target = _int(spec["target"], 0, n - 1)
    edges = spec["edges"]
    if type(edges) is not list or len(edges) > MAX_EDGES:
        raise ValueError("edge limit")
    pairs = []
    for e in edges:
        if type(e) is not list or len(e) != 2:
            raise ValueError("expected directed edge")
        pairs.append(tuple(_int(u, 0, n - 1) for u in e))
    if len(set(pairs)) != len(pairs):
        raise ValueError("duplicate directed edge")
    obs = spec["observation"]
    if type(obs) is not list or len(obs) != n:
        raise ValueError("observation must be total")
    for value in obs:
        _int(value, 0, n - 1)
    return n, start, target, tuple(sorted(pairs)), obs


def _canon(xs):
    seen = {}
    return [seen.setdefault(x, len(seen)) for x in xs]


def verify(spec, cert):
    """Pure bounded checker. Return proved, refuted, or rejected; never search."""
    try:
        n, start, target, edges, obs = _parse(spec)
        if type(cert) is not dict or cert.get("scheme") != SCHEME or cert.get("scope_key") != key(spec):
            return "rejected"
        if set(cert) == {"scheme", "scope_key", "path"}:
            path = cert["path"]
            if type(path) is not list or not 1 <= len(path) <= n:
                return "rejected"
            for v in path:
                _int(v, 0, n - 1)
            pairs = set(edges)
            return ("proved" if path[0] == start and path[-1] == target
                    and all((u,v) in pairs for u,v in zip(path,path[1:]))
                    else "rejected")
        if set(cert) != {"scheme", "scope_key", "fiber", "inductive_blocks"}:
            return "rejected"
        fiber = cert["fiber"]
        allowed = cert["inductive_blocks"]
        if type(fiber) is not list or len(fiber) != n or type(allowed) is not list or len(allowed) > n:
            return "rejected"
        original = {}
        for block, prior in zip(fiber, obs, strict=True):
            _int(block, 0, n - 1)
            if original.setdefault(block, prior) != prior:
                return "rejected"  # Sound invariant is not necessarily a valid refinement.
        for block in allowed:
            _int(block, 0, n - 1)
        included = set(allowed)
        if len(included) != len(allowed) or not included <= original.keys():
            return "rejected"
        if fiber[start] not in included or fiber[target] in included:
            return "rejected"
        for u, v in edges:
            if fiber[u] in included and fiber[v] not in included:
                return "rejected"
        return "refuted"
    except (KeyError, TypeError, ValueError, RecursionError):
        return "rejected"


class _Depleted(Exception):
    pass


class _Work:
    def __init__(self, max_work):
        self.limit = _int(max_work, 1, MAX_WORK)
        self.used = 0

    def take(self, units=1):
        if self.used + units > self.limit:
            raise _Depleted
        self.used += units


def _unwind(parent, goal):
    path = []
    while goal is not None:
        path.append(goal)
        goal = parent[goal]
    return list(reversed(path))


def _abstract_bfs(adj, start, target, work):
    parent = {start: None}
    q = deque([start])
    while q:
        u = q.popleft()
        work.take()
        if u == target:
            return _unwind(parent, target), None
        for v in sorted(adj[u]):
            work.take()
            if v not in parent:
                parent[v] = u
                q.append(v)
    return None, sorted(parent)


def _simple(path):
    """Erase cycles from a finite valid walk; scope endpoints do not change."""
    out, index = [], {}
    for v in path:
        if v in index:
            i = index[v]
            for w in out[i+1:]:
                del index[w]
            del out[i+1:]
        else:
            index[v] = len(out)
            out.append(v)
    return out


def _lift(path, original, projection, start, target, work):
    reached = {start}
    parents = []
    for i, block in enumerate(path[1:]):
        dest = {}
        for u in sorted(reached):
            work.take()
            for v in original[u]:
                work.take()
                if projection[v] == block:
                    dest.setdefault(v,u)
        if not dest:
            return None, reached, i
        parents.append(dest)
        reached = set(dest)
    if target not in reached:
        return None, reached, len(path)-1
    walk = [target]
    for pred in reversed(parents):
        walk.append(pred[walk[-1]])
    return _simple(list(reversed(walk))), None, None


def solve(spec, budget=100000):
    """Discover a concrete path or inductive order predicate, with replay."""
    n, start, target, edges, obs = _parse(spec)
    work = _Work(budget)
    obs_key = key(spec)
    base = {"scheme": SCHEME, "scope_key": obs_key}
    history = []
    projection = _canon(obs)
    original = [[] for _ in range(n)]
    for u,v in edges:
        original[u].append(v)

    def finish(cert):
        result = verify(spec, cert)
        if result == "rejected":
            raise AssertionError("certificate disagreed with independent replay")
        return {"status": result, "scope": SCOPE, "certificate": cert,
                "obstructions": history, "work": work.used}

    try:
        for _ in range(n+1):
            work.take(n)
            quotient = [set() for _ in range(len(set(projection)))]
            for u,v in edges:
                work.take()
                quotient[projection[u]].add(projection[v])
            tentative, invariant = _abstract_bfs(quotient, projection[start], projection[target], work)
            if invariant is not None:
                return finish(dict(base, fiber=projection, inductive_blocks=invariant))
            path, reachable, i = _lift(tentative, original, projection, start, target, work)
            if path is not None:
                return finish(dict(base, path=path))
            # Prefix representatives are a nonempty proper subset of this fiber:
            # either its target is missing or an existential quotient edge needs
            # an origin outside the concretely reachable representatives.
            block = tentative[i]
            work.take(n)
            blocked = [v for v in range(n) if projection[v] == block and v not in reachable]
            if not reachable or not blocked:
                raise AssertionError("non-strict refinement")
            history.append(dict(abstract_path=tentative, failed_prefix_end=i,
                                source_block=block, reached=sorted(reachable),
                                reason="missing concrete edge" if i < len(tentative)-1 else
                                "abstract goal does not lift to the target vertex",
                                other_representatives=blocked))
            projection = _canon([(f, v in reachable) for v,f in enumerate(projection)])
        raise AssertionError("too many strict refinements")
    except _Depleted:
        return {"status":"open", "scope":SCOPE, "obstructions":history,
                "obligations":["complete the exact path lift or prove a forward-closed observable predicate"],
                "partial_fiber":projection, "work":work.used}


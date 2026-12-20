"""Exact local operator: concatenate whole edge-disjoint fragments into simple paths.

Source inspiration: boundary-aware gluing, not a corollary of a Hamiltonicity
theorem. This is a finite undirected fixed-fragment search, not a general proof.
"""
from collections import Counter
from itertools import combinations

SCOPE = "finite undirected graph; no fragment is split, omitted or duplicated; paths may meet at vertices"


def _vertices(row):
    if not isinstance(row, list) or len(row) < 2:
        raise ValueError("each path must be a list of at least two vertices")
    if any(type(x) not in (str, int) for x in row):
        raise ValueError("vertex labels must be strings or integers (not booleans)")
    if len(set(row)) != len(row):
        raise ValueError("a path cannot repeat a vertex")
    return tuple(row)


def _edges(path):
    return [frozenset((a, b)) for a, b in zip(path, path[1:])]


def _read(data):
    if not isinstance(data, dict) or not isinstance(data.get("pieces"), list):
        raise ValueError("pieces must be a list of paths")
    if set(data) - {"pieces", "max_paths", "search_limit"}:
        raise ValueError("unrecognized instance keys")
    k = data.get("max_paths")
    limit = data.get("search_limit", 10000)
    if type(k) is not int or k < 0:
        raise ValueError("max_paths must be a nonnegative integer")
    if type(limit) is not int or not 0 <= limit <= 100000:
        raise ValueError("search_limit must be 0..100000 examined states")
    if len(data["pieces"]) > 24:
        raise ValueError("at most 24 fixed fragments per local instance")
    if any(not isinstance(p, list) for p in data["pieces"]) or sum(map(len, data["pieces"])) > 4096:
        raise ValueError("at most 4096 input vertex occurrences")
    pieces = tuple(map(_vertices, data["pieces"]))
    distinct = Counter(edge for p in pieces for edge in _edges(p))
    if any(n != 1 for n in distinct.values()):
        raise ValueError("input fragments must have pairwise disjoint undirected edges")
    return pieces, k, limit


def verify(data, paths):
    """Check explicit path certificate independently, including indivisible fragments."""
    try:
        pieces, k, _ = _read(data)
        if not isinstance(paths, list) or len(paths) > k:
            return False
        paths = tuple(map(_vertices, paths))
        expected = Counter(e for p in pieces for e in _edges(p))
        obtained = Counter(e for p in paths for e in _edges(p))
        if expected != obtained:
            return False
        # Every fragment is a consecutive segment, forward or reversed.
        loc = {e: j for j, p in enumerate(paths) for e in _edges(p)}
        for fragment in pieces:
            p = paths[loc[_edges(fragment)[0]]]
            i = p.index(fragment[0])
            j = p.index(fragment[-1])
            segment = p[i:j+1] if i <= j else p[j:i+1][::-1]
            if segment != fragment:
                return False
        return True
    except (ValueError, KeyError, TypeError):
        return False


def _join(a, b):
    # Exact test: the two simple paths share precisely ONE vertex and it is
    # an endpoint of both. This prevents both a branch and a repeated vertex.
    if a[0] != b[0] and a[0] != b[-1] and a[-1] != b[0] and a[-1] != b[-1]:
        return None
    common = set(a).intersection(b)
    if len(common) != 1:
        return None
    vertex = next(iter(common))
    left = a if a[-1] == vertex else a[::-1]
    right = b if b[0] == vertex else b[::-1]
    return left + right[1:]


def solve(data):
    pieces, k, limit = _read(data)
    initial = [(1 << i, p) for i, p in enumerate(pieces)]
    seen = set()
    def visit(groups):
        key = tuple(sorted(mask for mask, _ in groups))
        if key in seen:
            return None
        if len(seen) == limit:
            raise OverflowError
        seen.add(key)
        if len(groups) <= k:
            return [list(p) for _, p in groups]
        if not k:
            return None
        for i, j in combinations(range(len(groups)), 2):
            m, a = groups[i]
            n, b = groups[j]
            merged = _join(a, b)
            if merged is not None:
                remaining = [g for h, g in enumerate(groups) if h != i and h != j]
                witness = visit(remaining + [(m | n, merged)])
                if witness is not None:
                    return witness
        return None
    try:
        witness = visit(initial)
        status = "witness" if witness is not None else "exhausted"
    except OverflowError:
        witness, status = None, "budget_exhausted"
    result = {"status": status, "scope": SCOPE, "states_examined": len(seen),
              "search_limit": limit, "proof_credit": False}
    if witness is not None:
        if not verify(data, witness):
            raise RuntimeError("independent certificate check rejected candidate")
        result.update(paths=witness, certificate_verified=True)
    return result


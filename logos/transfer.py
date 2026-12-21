"""Checked transport of a descent argument between two different formalisms.

Source: multiset rewriting on arbitrary vectors of naturals.
Target: first-order term rewriting under all substitutions and all contexts.
A bounded search for the interpretation is heuristic; replay is exact.
"""
from collections import Counter, deque
from itertools import product
import re
from .morphe import key

NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,31}\Z")
KIND = "multiset_descent_to_term_termination_v1"
PATH_KIND = "multiset_path_descent_to_term_termination_v2"
MAX_PATH = 8
MAX_PATH_WORK = 262144


def _int(n, lo=0, hi=10**6):
    if type(n) is not int or not lo <= n <= hi:
        raise ValueError("bounded integer expected")
    return n


def _vec(x, n):
    if not isinstance(x, list) or len(x) != n:
        raise ValueError("resource dimension")
    return tuple(_int(v) for v in x)


def _pairs(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 32:
        raise ValueError("rule count")
    if any(not isinstance(r, list) or len(r) != 2 for r in rows):
        raise ValueError("rule shape")
    return rows


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def _parse(d):
    if not isinstance(d, dict) or set(d) & {"goal", "objects", "signature", "domains", "context", "graph", "maps", "samples", "examples"}:
        raise ValueError("a transfer target cannot stand in for a separate MIR goal")
    s, t = d["source"], d["target"]
    if not isinstance(s, dict) or set(s) != {"kind", "rules", "weights", "resources"}:
        raise ValueError("invalid source fragment")
    if not isinstance(t, dict) or set(t) != {"kind", "signature", "rules", "claim"}:
        raise ValueError("invalid target fragment")
    if s.get("kind") != "multiset_rewrite" or t.get("kind") != "term_rewrite":
        raise ValueError("unsupported source/target domain")
    if t.get("claim") != "strong_normalization":
        raise ValueError("claim must be strong_normalization")
    rs = s["resources"]
    if not isinstance(rs, list) or not 1 <= len(rs) <= 8 or not all(
        type(x) is str and NAME.fullmatch(x) for x in rs
    ) or len(set(rs)) != len(rs):
        raise ValueError("resource signature")
    rank = _vec(s["weights"], len(rs))
    transitions = [(_vec(a, len(rs)), _vec(b, len(rs))) for a, b in _pairs(s["rules"])]
    sig = t["signature"]
    if not isinstance(sig, dict) or not 1 <= len(sig) <= 12 or not all(
        type(k) is str and NAME.fullmatch(k) for k in sig
    ):
        raise ValueError("constructor signature")
    for arity in sig.values():
        _int(arity, 0, 8)
    names = tuple(sorted(sig))

    def count(x, depth, budget, counts, variables):
        budget[0] -= 1
        if budget[0] < 0 or depth > 32:
            raise ValueError("term bound")
        if type(x) is str and x.startswith("?") and NAME.fullmatch(x[1:]):
            variables[x] += 1
            return
        if not isinstance(x, list) or not x or type(x[0]) is not str or x[0] not in sig or len(x)-1 != sig[x[0]]:
            raise ValueError("term/arity")
        counts[x[0]] += 1
        for y in x[1:]:
            count(y, depth+1, budget, counts, variables)

    rules = []
    for lhs, rhs in _pairs(t["rules"]):
        if not isinstance(lhs, list):
            raise ValueError("variable left-hand side")
        a, b, x, y = Counter(), Counter(), Counter(), Counter()
        count(lhs, 0, [256], a, x)
        count(rhs, 0, [256], b, y)
        if set(y) - set(x):
            raise ValueError("unbound right-hand variable")
        rules.append((a, b, x == y))
    return names, rank, transitions, rules


def _bridge(m, names, n):
    if type(m) is not dict or set(m) != set(names):
        raise ValueError("interpret each constructor exactly once")
    return {k: _vec(m[k], n) for k in names}


def _image(counts, m, n):
    return tuple(sum(num*m[k][i] for k, num in counts.items()) for i in range(n))


def _hypotheses(rank, transitions, rules):
    if any(_dot(rank, a) <= _dot(rank, b) for a, b in transitions):
        return "source weight is not strictly decreasing on every source rule"
    if not all(balanced for _, _, balanced in rules):
        return "this bridge needs equal variable multiplicities on both sides"
    return None


def _step(point, consume, produce):
    if any(x < y for x,y in zip(point, consume, strict=True)):
        return None
    return tuple(x-y+z for x,y,z in zip(point,consume,produce,strict=True))


def _breadth_path(left, right, transitions, rank, depth, work):
    """Search only rank-feasible states, charging one unit per probed edge."""
    target_rank = _dot(rank, right)
    if _dot(rank, left) <= target_rank:
        return None
    queue = deque([(left, ())])
    seen = {left}
    while queue:
        state, path = queue.popleft()
        for j, (consume, produce) in enumerate(transitions):
            if not work[0]:
                return None
            work[0] -= 1
            out = _step(state, consume, produce)
            if out is None or out in seen:
                continue
            trial = (*path, j)
            if out == right:
                return trial
            if len(trial) < depth and _dot(rank, out) > target_rank:
                seen.add(out)
                queue.append((out, trial))
    return None


def verify_transfer(d, cert):
    """Replay a claimed proof against the caller's original source AND target."""
    try:
        names, rank, transitions, rules = _parse(d)
        if type(cert) is not dict or _hypotheses(rank, transitions, rules):
            return False
        kind = cert.get("kind")
        if kind not in (KIND, PATH_KIND):
            return False
        m = _bridge(cert["constructor_images"], names, len(rank))
        if cert.get("scope_key") != key([kind, d["source"], d["target"], cert["constructor_images"]]):
            return False
        if "bridge" in d and m != _bridge(d["bridge"], names, len(rank)):
            return False
        path_key = "source_paths" if kind == PATH_KIND else "source_rule_indices"
        if set(cert) != {"kind", "constructor_images", "scope_key", path_key}:
            return False
        witnesses = cert[path_key]
        if type(witnesses) is not list or len(witnesses) != len(rules):
            return False
        costs = {k: _dot(rank, m[k]) for k in names}
        for (lhs, rhs, _), proof in zip(rules, witnesses, strict=True):
            path = proof if kind == PATH_KIND else [proof]
            if type(path) is not list or not 1 <= len(path) <= MAX_PATH:
                return False
            state, right = _image(lhs, m, len(rank)), _image(rhs, m, len(rank))
            for j in path:
                consume, produce = transitions[_int(j, 0, len(transitions)-1)]
                # Replay using a separate calculation; check enabling, not just net delta.
                residual = tuple(x-y for x,y in zip(state,consume,strict=True))
                if min(residual) < 0:
                    return False
                state = tuple(x+y for x,y in zip(residual,produce,strict=True))
            if state != right:
                return False
            # Independent scalar check on syntax, never accept a search score.
            if sum(v*costs[k] for k,v in lhs.items()) <= sum(v*costs[k] for k,v in rhs.items()):
                return False
        return True
    except (KeyError, ValueError, TypeError, IndexError, RecursionError):
        return False


def transfer(d):
    """Find or replay an interpretation; exhausted bounds only imply open."""
    names, rank, transitions, rules = _parse(d)
    if "certificate" in d:
        ok = verify_transfer(d, d["certificate"])
        return {"status": "proved" if ok else "rejected", "scope": "submitted target; all contexts and substitutions"}
    obstruction = _hypotheses(rank, transitions, rules)
    if obstruction:
        return {"status": "open", "obligation": obstruction}
    n = len(rank)
    limit = _int(d.get("budget", 128), 1, 1024)
    depth = _int(d.get("source_depth", 1), 1, MAX_PATH)
    allowance = _int(d.get("path_budget", MAX_PATH_WORK), 1, MAX_PATH_WORK)
    work = [allowance]
    if "bridge" in d:
        candidates = [_bridge(d["bridge"], names, n)]
    else:
        # Search zero/unit structural readings. Larger images may be supplied.
        alphabet = [(0,)*n] + [tuple(int(i==j) for j in range(n)) for i in range(n)]
        candidates = (dict(zip(names, row, strict=True)) for row in product(alphabet, repeat=len(names)))
    tried = 0
    for m in candidates:
        if tried == limit or not work[0]:
            break
        tried += 1
        paths = []
        for lhs, rhs, _ in rules:
            l, r = _image(lhs, m, n), _image(rhs, m, n)
            path = _breadth_path(l, r, transitions, rank, depth, work)
            if path is None:
                break
            paths.append(path)
        if len(paths) != len(rules):
            continue
        cert = {"kind": KIND, "constructor_images": {k:list(m[k]) for k in names}}
        if all(len(path) == 1 for path in paths):
            cert["source_rule_indices"] = [path[0] for path in paths]
        else:
            cert["kind"] = PATH_KIND
            cert["source_paths"] = [list(path) for path in paths]
        cert["scope_key"] = key([cert["kind"], d["source"], d["target"], cert["constructor_images"]])
        if not verify_transfer(d, cert):
            raise AssertionError("internal bridge replay disagreement")
        return {"status": "proved", "scope": "submitted target; all contexts and substitutions",
                "certificate": cert, "tried": tried, "path_work": allowance-work[0],
                "target_potential": {k:_dot(m[k],rank) for k in names}}
    return {"status":"open", "tried":tried, "path_work":allowance-work[0],
            "obligation":"source-path work limit" if not work[0] else
            "no simulated source path for every target rule in searched interpretations"}


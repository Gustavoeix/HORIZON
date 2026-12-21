"""HEURESIS: bounded discovery and checked normalization of multiset rewrites.

A rule c -> p is an affine update on N^d, enabled exactly when x >= c.
This grammar covers unconditional multiset rewrites, not inhibitor arcs,
arbitrary guards, general recursion, or equality outside the supplied system.
Signed integer conservation laws and positive integer rankings are inferred
and replayed exactly. Claims about all inputs rely on explicit theorems:
a positive strictly decreasing potential gives termination; critical pairs
at componentwise maxima suffice for local confluence by translation; and
termination with local confluence gives confluence (Newman's lemma).
"""
from fractions import Fraction
from itertools import combinations
from math import gcd, lcm

from .morphe import key

MAX_DIMENSION = 8
MAX_RULES = 16
MAX_MULTIPLICITY = 512
MAX_WEIGHT = 32
MAX_TRACE = 2048
MAX_WORK = 200000
SCHEMA = "multiset_rewrite_certificate_v1"
INSTRUCTION = "normalize_first_enabled_v1"


class _Limit(Exception):
    pass


class _Work:
    def __init__(self, budget):
        if type(budget) is not int or not 0 <= budget <= MAX_WORK:
            raise ValueError("rewrite budget must be an integer in 0..200000")
        self.limit = budget
        self.used = 0

    def take(self, amount=1):
        if self.used + amount > self.limit:
            raise _Limit
        self.used += amount


def _vector(xs, d, bound, naturals):
    return (
        type(xs) is list
        and len(xs) == d
        and all(
            type(x) is int and (-bound if not naturals else 0) <= x <= bound
            for x in xs
        )
    )


def _parse(spec):
    if type(spec) is not dict or set(spec) != {"dimension", "rules"}:
        raise ValueError("rewrite specification expects dimension and rules")
    d, rules = spec["dimension"], spec["rules"]
    if type(d) is not int or not 1 <= d <= MAX_DIMENSION:
        raise ValueError("dimension must be 1..8")
    if type(rules) is not list or not 1 <= len(rules) <= MAX_RULES:
        raise ValueError("rule count must be 1..16")
    for rule in rules:
        if (
            type(rule) is not dict
            or set(rule) != {"consume", "produce"}
            or any(not _vector(v, d, MAX_MULTIPLICITY, True) for v in rule.values())
        ):
            raise ValueError("rule expects two bounded natural vectors")
    cs = [tuple(r["consume"]) for r in rules]
    ds = [tuple(y-x for x, y in zip(r["consume"],r["produce"])) for r in rules]
    return d, cs, ds, key(spec)


def _dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def _enabled(c, x):
    return all(u <= v for u,v in zip(c,x))


def _step(x, delta):
    return tuple(u+v for u,v in zip(x,delta))


def _rref(rows, d, work):
    # Every pivot traffic charge upper-bounds one row's structural traversal.
    a = [list(map(Fraction, r)) for r in rows]
    p = []
    for j in range(d):
        i = len(p)
        work.take(len(a) + 1)
        h = next((q for q in range(i, len(a)) if a[q][j]), None)
        if h is None:
            continue
        a[h], a[i] = a[i], a[h]
        pivot = a[i][j]
        work.take(d)
        a[i] = [v/pivot for v in a[i]]
        for h in range(len(a)):
            if h != i and a[h][j]:
                work.take(d)
                ratio = a[h][j]
                a[h] = [v-ratio*w for v,w in zip(a[h],a[i])]
        p.append(j)
    return a, p


def _basis(ds, d, work):
    a, pivots = _rref(ds,d,work)
    out = []
    for j in range(d):
        if j in pivots:
            continue
        row = [Fraction(0)] * d
        row[j] = Fraction(1)
        for i, k in enumerate(pivots):
            row[k] = -a[i][j]
        dst = lcm(*(x.denominator for x in row))
        integers = [int(x*dst) for x in row]
        g = gcd(*integers)
        out.append([v//g for v in integers])
    return out


def _ranking(ds, d, limit, refinements, work):
    active = []
    for m in range(1,limit+1):
        def candidates(prefix, hit_m):
            work.take(1+len(active))
            j = len(prefix)
            # Bound the best possible remaining dot product at this prefix.
            if any(
                _dot(ds[i][:j], prefix) + sum(a if a >= 0 else a*m for a in ds[i][j:]) >= 0
                for i in active
            ):
                return
            if j == d:
                if hit_m:
                    yield prefix
                return
            for x in range(1,m+1):
                if j != d-1 or hit_m or x == m:
                    yield from candidates(prefix + [x], hit_m or x == m)

        for w in candidates([],False):
            for i,row in enumerate(ds):
                work.take()
                cost = _dot(row,w)
                if cost >= 0:
                    # This concrete rule defeats the proposed global decrease.
                    if i not in active:
                        active.append(i)
                        refinements.append({"weights":w,"rule":i,"change":cost})
                    break
            else:
                return w
    return None


def _normalize(x, cs, ds, work, max_steps):
    trace = []
    while True:
        next_rule = None
        for j,c in enumerate(cs):
            work.take()
            if _enabled(c,x):
                next_rule = j
                break
        if next_rule is None:
            return x, trace, True
        if len(trace) >= max_steps:
            return x, trace, False
        trace.append(next_rule)
        x = _step(x,ds[next_rule])


def _least_fork(cs, ds, a, b):
    x = tuple(map(max, zip(cs[a],cs[b])))
    return _step(x,ds[a]), _step(x,ds[b])


def _replay(x, trace, cs, ds, work):
    if type(trace) is not list or len(trace) > MAX_TRACE:
        raise ValueError("rewrite trace bound")
    for j in trace:
        work.take()
        if type(j) is not int or not 0 <= j < len(cs) or not _enabled(cs[j],x):
            raise ValueError("invalid rewrite step")
        x = _step(x,ds[j])
    return x


def _bind(spec_digest):
    return {"instruction":INSTRUCTION,"specification":spec_digest}


def analyze_rewrite(spec, budget=20000, max_weight=8):
    """Return a transform, conservation laws, and independently replayed claims.

    Search and replay have independent logical work caps (each at most budget).
    A partial result does not show absence of a different invariant/strategy.
    """
    if type(max_weight) is not int or not 1 <= max_weight <= MAX_WEIGHT:
        raise ValueError("max_weight must be 1..32")
    d, cs, ds, digest = _parse(spec)
    w = _Work(budget)
    cert = {
        "schema":SCHEMA, "specification":digest, "invariants":None,
        "ranking":None, "program":None, "joins":[], "counterexample":None,
    }
    refinements = []
    obstruction = None
    try:
        cert["invariants"] = _basis(ds,d,w)
        cert["ranking"] = _ranking(ds,d,max_weight,refinements,w)
        if cert["ranking"] is None:
            obstruction = "no positive linear rank under the supplied weight cap"
        else:
            cert["program"] = _bind(digest)
            for a,b in combinations(range(len(cs)),2):
                l,r = _least_fork(cs,ds,a,b)
                xl, tl, done_l = _normalize(l,cs,ds,w,MAX_TRACE)
                xr, tr, done_r = _normalize(r,cs,ds,w,MAX_TRACE)
                if xl == xr:
                    cert["joins"].append([a,b,tl,tr])
                elif done_l and done_r:
                    cert["counterexample"] = [a,b,tl,tr]
                    break
                else:
                    obstruction = "critical-pair trace bound"
                    break
    except _Limit:
        obstruction = "search budget"
    audit = verify_rewrite(spec,cert,budget)
    return {
        "certificate":cert, "audit":audit, "rank_refinements":refinements,
        "obstruction":obstruction, "search_work":w.used, "weight_cap":max_weight,
    }


def verify_rewrite(spec, cert, budget=20000):
    """Replay all supplied deductions; ignore statuses or purported outcomes."""
    d, cs, ds, digest = _parse(spec)
    w = _Work(budget)
    unknown = {"termination":"open","confluence":"open","linear_invariants":"open"}
    try:
        if (
            type(cert) is not dict
            or set(cert) != {
                "schema","specification","invariants","ranking","program","joins","counterexample"
            }
            or cert["schema"] != SCHEMA
            or cert["specification"] != digest
        ):
            raise ValueError("certificate scope")
        laws = cert["invariants"]
        reported = dict(unknown)
        if laws is not None:
            if (
                type(laws) is not list
                or len(laws) > d
                or any(not _vector(v,d,2**160,False) for v in laws)
            ):
                raise ValueError("invariant representation")
            w.take(len(laws)*len(ds))
            if any(_dot(a,b) for a in laws for b in ds):
                raise ValueError("non-invariant")
            _, p = _rref(laws,d,w)
            if len(p) != len(laws):
                raise ValueError("dependent invariant certificate")
            _, q = _rref(ds,d,w)
            reported["linear_invariants"] = "basis" if len(p)+len(q) == d else "checked"
        rank = cert["ranking"]
        joins, contradiction = cert["joins"], cert["counterexample"]
        if type(joins) is not list or len(joins) > len(cs)*(len(cs)-1)//2:
            raise ValueError("critical-pair budget")
        if rank is None:
            if cert["program"] is not None or joins or contradiction is not None:
                raise ValueError("normalization requires a ranking")
        else:
            if not _vector(rank,d,MAX_WEIGHT,True) or 0 in rank:
                raise ValueError("positive integer ranking required")
            w.take(len(ds))
            if any(_dot(rank,v) >= 0 for v in ds):
                raise ValueError("ranking is not strictly decreasing")
            if cert["program"] != _bind(digest):
                raise ValueError("program scope")
            reported["termination"] = "proved"
            seen = set()
            for entry in joins + ([] if contradiction is None else [contradiction]):
                if type(entry) is not list or len(entry) != 4:
                    raise ValueError("malformed critical pair")
                a,b,tl,tr = entry
                if type(a) is not int or type(b) is not int or not 0 <= a < b < len(cs) or (a,b) in seen:
                    raise ValueError("critical pair indices")
                l,r = _least_fork(cs,ds,a,b)
                xl,xr = _replay(l,tl,cs,ds,w),_replay(r,tr,cs,ds,w)
                if entry is contradiction:
                    w.take(2*len(cs))
                    if xl == xr or any(_enabled(q,z) for q in cs for z in (xl,xr)):
                        raise ValueError("not distinct terminal states")
                    reported["confluence"] = "refuted"
                elif xl != xr:
                    raise ValueError("critical pair does not join")
                seen.add((a,b))
                w.take()
            if len(joins) == len(cs)*(len(cs)-1)//2:
                reported["confluence"] = "proved"
        return dict(valid=True,**reported,work=w.used)
    except _Limit:
        return dict(valid=False,**unknown,reason="replay budget",work=w.used)
    except (TypeError,ValueError,KeyError):
        return dict(valid=False,**unknown,reason="invalid scoped certificate",work=w.used)


def execute_normalizer(spec, certificate, initial, budget=20000, max_steps=512):
    """Execute the checked recursive procedure as a bounded trampoline.

    If not finished, the prefix establishes reachability only. Continue from
    the returned state, retaining prior traces to certify the entire path.
    """
    d, cs, ds, digest = _parse(spec)
    w = _Work(budget)
    if (
        not _vector(initial,d,2**128,True)
        or type(max_steps) is not int or not 0 <= max_steps <= MAX_TRACE
    ):
        raise ValueError("invalid marking or step cap")
    proof = verify_rewrite(spec,certificate,budget)
    if not proof["valid"] or proof["termination"] != "proved":
        raise ValueError("verified termination required")
    # Keep the greatest certified prefix even if the next step is unaffordable.
    x, trace = tuple(initial), []
    try:
        while True:
            remaining = max_steps - len(trace)
            current = x
            for i,c in enumerate(cs):
                w.take()
                if not _enabled(c,x):
                    continue
                if remaining:
                    x = _step(x,ds[i])
                    trace.append(i)
                break
            else:
                return dict(status="normal_form",state=list(x),trace=trace,
                            work=w.used, audit_work=proof["work"])
            if not remaining:
                break
            if x == current:
                raise RuntimeError("verified ranking cannot permit stuttering")
    except _Limit:
        pass
    return dict(status="suspended",state=list(x),trace=trace,work=w.used,
                audit_work=proof["work"])

def find_conservation_obstruction(spec, start, target, budget=20000):
    """Discover a checked separating invariant, not a reachability oracle."""
    d, cs, ds, digest = _parse(spec)
    if any(not _vector(x,d,2**128,True) for x in (start,target)):
        raise ValueError("start and target must be bounded natural markings")
    w = _Work(budget)
    try:
        laws = _basis(ds,d,w)
        w.take(2*len(laws))
        for a in sorted(laws,key=lambda v:(sum(map(abs,v)),v)):
            lhs,rhs = _dot(a,start),_dot(a,target)
            if lhs != rhs:
                evidence = {
                    "specification":digest, "start":list(start), "target":list(target),
                    "law":a, "values":[lhs,rhs],
                }
                if verify_conservation_obstruction(spec,start,target,evidence):
                    return {"status":"unreachable","evidence":evidence,"search_work":w.used}
        reason = "no separating linear conservation law"
    except _Limit:
        reason = "search budget"
    return {"status":"open","reason":reason,"search_work":w.used}


def verify_conservation_obstruction(spec, start, target, evidence):
    """Check that the same immutable functional is conserved on every rule."""
    d, cs, ds, digest = _parse(spec)
    if (
        type(evidence) is not dict
        or set(evidence) != {"specification","start","target","law","values"}
        or evidence["specification"] != digest
        or any(not _vector(x,d,2**128,True) for x in (start,target,evidence["start"],evidence["target"]))
        or evidence["start"] != start
        or evidence["target"] != target
        or not _vector(evidence["law"],d,2**160,False)
        or not _vector(evidence["values"],2,2**292,False)
    ):
        return False
    a = evidence["law"]
    values = [_dot(evidence[x],a) for x in ("start","target")]
    return (
        values[0] != values[1]
        and evidence["values"] == values
        and not any(_dot(a,delta) for delta in ds)
    )

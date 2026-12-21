"""Incidence geometry to exact, local C4 supersaturation; not a claim about ex(n,C4)."""

from collections import Counter
from itertools import combinations

from .morphe import key, wire

KIND = "linear_incidence_c4_transfer"
SCHEME = "linear_incidence_c4_v1"
EXACT = "exact number of four-cycles with precisely one added edge in the submitted edit"
FAMILY = "lower bound for four-cycles with precisely one added edge in every submitted family edit"


def _int(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError("integer outside supported range")
    return value


def _pairs(raw, n, m):
    if type(raw) is not list or len(raw) > 512:
        raise ValueError("edit bound")
    edges = []
    for row in raw:
        if type(row) is not list or len(row) != 2:
            raise ValueError("point–block pair")
        edges.append((_int(row[0],0,n-1),_int(row[1],0,m-1)))
    if len(edges) != len(set(edges)):
        raise ValueError("duplicate edges")
    return sorted(edges)


def _parse(d):
    if type(d) is not dict or set(d) != {"kind","source","target"} or d["kind"] != KIND:
        raise ValueError("incidence transfer fragment")
    s,t = d["source"],d["target"]
    if type(s) is not dict or set(s) != {"kind","points","blocks"} or s["kind"] != "linear_space":
        raise ValueError("expected finite linear incidence structure")
    if type(t) is not dict or type(s["blocks"]) is not list:
        raise ValueError("target or block list")
    n = _int(s["points"],2,128)
    m = _int(len(s["blocks"]),1,256)
    B = []
    for raw in s["blocks"]:
        if type(raw) is not list or not 2 <= len(raw) <= n:
            raise ValueError("block size")
        block = set(_int(x,0,n-1) for x in raw)
        if len(block) != len(raw):
            raise ValueError("repeated point in block")
        B.append(block)
    base = {(x,b) for b,block in enumerate(B) for x in block}
    if t.get("kind") == "edited_incidence_graph":
        if set(t) != {"kind","claim","add","delete"} or t["claim"] != "single_addition_c4_count":
            raise ValueError("concrete target scope")
        pool,gone = _pairs(t["add"],n,m),set(_pairs(t["delete"],n,m))
        if not set(pool).isdisjoint(base) or not gone <= base:
            raise ValueError("add original nonedges and delete original edges")
        return n,B,base,pool,gone
    if t.get("kind") == "incidence_edit_family":
        if set(t) != {"kind","claim","candidates","required_additions","max_deletions"} or t["claim"] != "single_addition_c4_lower_bound":
            raise ValueError("universal target scope")
        pool = _pairs(t["candidates"],n,m)
        if not set(pool).isdisjoint(base):
            raise ValueError("candidate additions must be original nonedges")
        return n,B,base,pool,(_int(t["required_additions"],0,len(pool)),
                              _int(t["max_deletions"],0,len(base)))
    raise ValueError("unknown target")


class _Depleted(Exception):
    pass


class _Work:
    def __init__(self,budget):
        self.budget = _int(budget,1,1_000_000)
        self.spent = 0

    def take(self,amount=1):
        if self.spent+amount > self.budget:
            raise _Depleted
        self.spent += amount


def _point_pairs(n,B,work):
    index = {}
    for b,block in enumerate(B):
        for u,v in combinations(sorted(block),2):
            work.take()
            if (u,v) in index:
                return None,dict(kind="nonunique_pair",points=[u,v],blocks=[index[u,v],b])
            index[u,v] = b
    if len(index) != n*(n-1)//2:
        for u,v in combinations(range(n),2):
            work.take()
            if (u,v) not in index:
                return None,dict(kind="uncovered_pair",points=[u,v])
    return index,None


def _paths_from_pairs(B,index,pool,work):
    for p,b in pool:
        work.take(len(B[b]))
        paths = [(x,index[min(p,x),max(p,x)]) for x in sorted(B[b])]
        yield p,b,paths


def _old(p,b,x,j):
    return ((p,j),(x,j),(x,b))


def _exact(rows,gone):
    witnesses = []
    lost = 0
    for p,b,paths in rows:
        kept = []
        for x,j in paths:
            if gone.isdisjoint(_old(p,b,x,j)):
                kept.append([x,j])
            else:
                lost += 1
        witnesses.append(dict(added_edge=[p,b],paths=kept))
    return dict(witnesses=witnesses,lost_before_addition=lost,
                exact_single_addition_c4=sum(len(w["paths"]) for w in witnesses))


def _family(rows,k,r):
    sizes,loads = [],Counter()
    for p,b,paths in rows:
        sizes.append(len(paths))
        for x,j in paths:
            loads.update(_old(p,b,x,j))
    # An old edge kills at most one path for each chosen closing edge.
    before = sum(sorted(sizes)[:k])
    loss = sum(sorted((min(k,x) for x in loads.values()),reverse=True)[:r])
    individual = sum(sorted(max(0,size-r) for size in sizes)[:k])
    return dict(base_path_floor=before,deletion_loss_ceiling=loss,
                separate_edge_floor=individual,lower_bound=max(0,before-loss,individual),
                pool_loads=[[p,b,loads[p,b]] for p,b in sorted(loads)])


def _replay_paths(n,B,pool):
    """Independently derive paths by incidence intersections, no pair lookup."""
    P = [set() for _ in range(n)]
    for j,b in enumerate(B):
        for p in b:
            P[p].add(j)
    for i in range(n):
        for j in range(i):
            if len(P[i] & P[j]) != 1:
                raise ValueError("pair incidence axiom")
    for p,b in pool:
        paths = sorted((x,j) for j in P[p] for x in (B[j] & B[b]))
        if len(paths) != len(B[b]):
            raise ValueError("path family count")
        old = [edge for x,j in paths for edge in _old(p,b,x,j)]
        if any(x==p or j==b for x,j in paths) or len(old) != len(set(old)):
            raise ValueError("old paths do not pack by edge")
        yield p,b,paths


def verify(d,cert):
    """Check every quantitative field against the exact submitted edit scope."""
    try:
        n,B,_,pool,param = _parse(d)
        if (type(cert) is not dict or set(cert) != {"scheme","scope_key","detail"}
            or cert["scheme"] != SCHEME or cert["scope_key"] != key(d)):
            return "rejected"
        rows = list(_replay_paths(n,B,pool))
        if type(param) is tuple:
            detail = _family(rows,*param)
        else:
            detail = _exact(rows,param)
        # Compare exact JSON serializations; True must not equal numeric 1.
        return "proved" if wire(detail) == wire(cert["detail"]) else "rejected"
    except (TypeError,ValueError,KeyError,IndexError,RecursionError):
        return "rejected"


def solve(d,budget=80_000):
    n,B,_,pool,param = _parse(d)
    family = type(param) is tuple
    scope = FAMILY if family else EXACT
    phase = "check that every pair of points is in a unique original block"
    work = _Work(budget)
    try:
        index,obstruction = _point_pairs(n,B,work)
        if obstruction is not None:
            return dict(status="open",scope=scope,work=work.spent,obstruction=obstruction,
                        obligations=[phase])
        phase = "compile packed three-edge paths and their edit-budget effects"
        rows = list(_paths_from_pairs(B,index,pool,work))
        work.take((3 if family else 1)*sum(len(paths) for _,_,paths in rows))
        detail = _family(rows,*param) if family else _exact(rows,param)
        certificate = dict(scheme=SCHEME,scope_key=key(d),detail=detail)
        if verify(d,certificate) != "proved":
            raise AssertionError("independent incidence certificate replay failed")
        return dict(status="proved",scope=scope,certificate=certificate,work=work.spent,
                    lower_bound=detail["lower_bound" if family else "exact_single_addition_c4"])
    except _Depleted:
        return dict(status="open",scope=scope,work=work.spent,obligations=[phase])

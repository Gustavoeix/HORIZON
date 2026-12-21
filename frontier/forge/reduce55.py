"""Goal-directed exact boundary reduction, a reusable FORGE proof shortcut.

Search performs sparse star--mesh elimination. Independent replay reads the
original edges, not the elimination log, and checks the proposed harmonic
extension on a basis of *all* boundary assignments. Neither path evaluates
code supplied with a problem. Work is metered in named abstract operations,
not FLOPs, wall time or host tokens.
"""
from fractions import Fraction
from itertools import combinations
import re

from .ir import digest

KIND = "network_boundary_shortcut"
TAG = "harmonic_boundary_macro.v1"
_RAT = re.compile(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?\Z")
_CAP = 2048
_ERRORS = (ValueError, TypeError, KeyError, IndexError, OverflowError)


def require(x, reason):
    if not x:
        raise ValueError(reason)


def bounded(x):
    require(max(x.numerator.bit_length(), x.denominator.bit_length()) <= _CAP,
            "intermediate rational width limit")
    return x


def rational(x, bits):
    require(type(x) is int or (type(x) is str and len(x) <= 1300 and _RAT.fullmatch(x)),
            "expected exact rational; encode fractions as strings")
    q = Fraction(x)
    require(max(q.numerator.bit_length(), q.denominator.bit_length()) <= bits, "rational width limit")
    return q


class Meter:
    def __init__(self, limit):
        require(type(limit) is int and 0 <= limit <= 2_000_000, "budget must be in 0..2000000")
        self.limit = limit
        self.units = 0
        self.counts = {}

    def take(self, phase, n=1):
        require(self.units+n <= self.limit, "work budget exhausted")
        self.units += n
        self.counts[phase] = self.counts.get(phase, 0) + n


def source(p):
    require(type(p) is dict and set(p) == {"kind", "vertices", "edges", "terminals"}
            and p["kind"] == KIND, "expected closed network_boundary_shortcut contract")
    v, t, es = p["vertices"], p["terminals"], p["edges"]
    require(type(v) is list and 1 <= len(v) <= 48 and all(type(s) is str and 0 < len(s) <= 80
            for s in v) and len(set(v)) == len(v), "invalid or repeated vertex labels")
    idx = {s:i for i,s in enumerate(v)}
    require(type(t) is list and 1 <= len(t) <= min(len(v),16) and all(type(s) is str and s in idx for s in t)
            and len(set(t)) == len(t), "invalid or repeated terminals")
    require(type(es) is list and len(es) <= 256, "at most 256 edges")
    adj = [dict() for _ in v]
    orig = []
    for row in es:
        require(type(row) is list and len(row) == 3, "edge must have two endpoints and a conductance")
        a,b,c = row
        require(type(a) is str and type(b) is str and a in idx and b in idx and a != b, "invalid endpoints")
        i,j = idx[a],idx[b]
        require(j not in adj[i], "multiple edges: combine parallel conductances first")
        w = rational(c,128)
        require(w > 0, "positive conductances required")
        adj[i][j] = adj[j][i] = w
        orig.append((i,j,w))
    B = [idx[s] for s in t]
    reached = set(B)
    stack = list(B)
    while stack:
        i = stack.pop()
        for j in adj[i]:
            if j not in reached:
                reached.add(j); stack.append(j)
    require(len(reached) == len(v), "every connected component must contain a terminal")
    return v,B,adj,orig


def _search(p, meter, fixed=False):
    v,B,adj,orig = source(p)
    inner = set(range(len(v)))-set(B)
    history = []
    fill_edges = 0
    pair_updates = 0
    while inner:
        if fixed:
            i = min(inner)
        else:
            # Eliminate zero-fill leaves first. Only tie-break degree minimizers
            # by predicted fill, so scoring a high-degree hub is usually avoided.
            meter.take("score_degree",len(inner))
            d = min(len(adj[i]) for i in inner)
            tied = [i for i in sorted(inner) if len(adj[i]) == d]
            def fill(i):
                nb = adj[i]
                meter.take("score_fill", len(nb)*(len(nb)-1)//2)
                return sum(b not in adj[a] for a,b in combinations(nb,2))
            i = min(tied, key=fill) if len(tied)>1 and d>=2 else tied[0]
        nb = adj[i]
        meter.take("pivot", 1+len(nb))
        mass = bounded(sum(nb.values(),Fraction(0)))
        require(mass > 0, "unexpected isolated interior")
        coeff = [(j,bounded(w/mass)) for j,w in nb.items()]
        history.append((i,coeff))
        for (j,r),(k,_) in combinations(coeff,2):
            meter.take("pair_updates"); pair_updates += 1
            fill_edges += int(k not in adj[j])
            nw = bounded(adj[j].get(k,0)+bounded(r*nb[k]))
            adj[j][k] = adj[k][j] = nw
        for j in nb:
            del adj[j][i]
        adj[i] = {}
        inner.remove(i)
    H = {i:[Fraction(k == h) for h in range(len(B))] for k,i in enumerate(B)}
    for i,coeff in reversed(history):
        row = [Fraction(0)]*len(B)
        for j,r in coeff:
            meter.take("lift",len(B))
            row = [bounded(a+bounded(r*b)) for a,b in zip(row,H[j])]
        H[i] = row
    reduced = [[v[i],v[j],str(adj[i][j])] for i,j in combinations(B,2) if j in adj[i]]
    cert = {"kind":TAG, "contract":digest(p), "reduced_edges":reduced,
            "harmonic_extension":[list(map(str,H[i])) for i in range(len(v))]}
    metrics = {"source_vertices":len(v),"source_edges":len(orig),"terminals":len(B),
               "reduced_edges":len(reduced), "pair_updates":pair_updates,"introduced_edges":fill_edges,
               "eliminated_vertices":len(history),"elimination_order":[v[i] for i,_ in history]}
    return cert,metrics


def _verify(p,c,meter):
    # No calls to the constructor, pivot choice, sparse elimination, or matrix
    # inversion. Test Kirchhoff residuals by summing original edge currents.
    v,B,_,orig = source(p)
    require(type(c) is dict and set(c) == {"kind","contract","reduced_edges","harmonic_extension"}
            and c["kind"] == TAG and c["contract"] == digest(p), "wrong certificate/source")
    k = len(B)
    raw = c["harmonic_extension"]
    require(type(raw) is list and len(raw) == len(v) and all(type(row) is list and len(row) == k
            for row in raw), "wrong harmonic extension shape")
    h = [[rational(x,_CAP) for x in row] for row in raw]
    for j,i in enumerate(B):
        require(all(q == int(r == j) for r,q in enumerate(h[i])), "incorrect boundary trace")
    reduced = c["reduced_edges"]
    pos = {v[i]:j for j,i in enumerate(B)}
    require(type(reduced) is list and len(reduced) <= k*(k-1)//2, "invalid reduced graph")
    response = [[Fraction(0) for _ in B] for _ in B]
    seen = set()
    for e in reduced:
        require(type(e) is list and len(e)==3,"bad reduced edge")
        a,b,w = e
        require(type(a) is str and type(b) is str and a in pos and b in pos and a!=b,"nonterminal reduced edge")
        j,r = pos[a],pos[b]
        key = tuple(sorted((j,r)))
        require(key not in seen,"repeated reduced edge")
        seen.add(key)
        w = rational(w,_CAP)
        require(w > 0,"invalid reduced conductance")
        meter.take("recheck_reduced")
        response[j][j] = bounded(response[j][j]+w); response[r][r] = bounded(response[r][r]+w)
        response[j][r] -= w; response[r][j] -= w
    flux = [[Fraction(0) for _ in B] for _ in v]
    for i,j,w in orig:
        meter.take("recheck_original",k)
        for r in range(k):
            f = bounded(w*bounded(h[i][r]-h[j][r]))
            flux[i][r] = bounded(flux[i][r]+f); flux[j][r] = bounded(flux[j][r]-f)
    lookup = {i:j for j,i in enumerate(B)}
    for i,row in enumerate(flux):
        expect = response[lookup[i]] if i in lookup else [Fraction(0)]*k
        require(row == expect, "original Kirchhoff residual/terminal response mismatch")


def verify(p,certificate):
    meter = Meter(2_000_000)
    try:
        _verify(p,certificate,meter)
        return {"accepted":True,"polarity":"proof","scope":KIND,"work":meter.units}
    except _ERRORS as e:
        return {"accepted":False,"polarity":"open","reason":str(e),"work":meter.units}


def discover(p,budget=10000,*,ordering="min_degree_fill"):
    meter = None
    try:
        meter = Meter(budget)
        require(ordering in ("min_degree_fill","input"), "unsupported pivot rule")
        c,data = _search(p,meter,ordering=="input")
        _verify(p,c,meter)
        return {"status":"verified","work":meter.units,"certificate":c,"metrics":data,
                "work_breakdown":meter.counts,
                "insight":{"operation":"replace interior by verified terminal network",
                           "terminals":p["terminals"],"effective_edges":c["reduced_edges"],
                           "justification":"Original boundary trace is the identity; interior Kirchhoff residuals vanish and terminal currents match on a basis.",
                           "consequence":"Same minimum energy and all terminal currents for every real boundary assignment."}}
    except _ERRORS as e:
        return {"status":"open","work":meter.units if meter else 0,"certificate":None,"reason":str(e)}


def compile_response(p,certificate):
    """Replay once, then return an immutable-by-construction public query closure.

    Values are supplied in the contract's terminal order, as exact JSON
    rationals. The closure copies all needed data and never touches the source,
    interior nodes, or the mutable caller's certificate on subsequent queries.
    """
    _verify(p,certificate,Meter(2_000_000))
    idx = {s:i for i,s in enumerate(p["terminals"])}
    n = len(idx)
    edges = tuple((idx[a],idx[b],rational(w,_CAP)) for a,b,w in certificate["reduced_edges"])
    def respond(values):
        require(type(values) is list and len(values) == n,"one exact potential per terminal")
        x = [rational(w,128) for w in values]
        currents = [Fraction(0)]*n
        energy = Fraction(0)
        for i,j,w in edges:
            drop = x[i]-x[j]
            flow = bounded(w*drop)
            currents[i] = bounded(currents[i]+flow); currents[j] = bounded(currents[j]-flow)
            energy = bounded(energy+bounded(flow*drop))
        return {"currents":list(map(str,currents)),"minimum_energy":str(energy),
                "edge_evaluations":len(edges)}
    return respond

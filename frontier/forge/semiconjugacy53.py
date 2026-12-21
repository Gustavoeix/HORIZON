"""Exact observable models for polynomial dynamical systems over Q.

Given a finite family F_a and requested observables h, grow a finite list P
from h by adjoining missing pullbacks. Search for polynomial actions G_a of
bounded degree with P(F_a(X)) == G_a(P(X)). The replay is an exact polynomial
identity for every state and, by induction, every finite action word. No claim
of minimal generating sets, invertibility or eventual closure is made.
"""
from fractions import Fraction
from itertools import combinations_with_replacement
import re

from .ir import digest

KIND = "polynomial_observation_model"
TAG = "generated_observation_actions.v1"
WIDTH, DEGREE, TERMS = 512, 24, 400
_RE = re.compile(r"-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?\Z")


class Limit(ValueError):
    """A search or arithmetic limit, not mathematical nonexistence."""


def need(valid, message):
    if not valid:
        raise ValueError(message)


def small(x, lo, hi):
    return type(x) is int and lo <= x <= hi


class Meter:
    def __init__(self, amount):
        need(small(amount, 0, 2_000_000), "budget must be an integer in 0..2000000")
        self.limit = amount
        self.used = 0

    def take(self):
        if self.used >= self.limit:
            raise Limit("work budget exhausted")
        self.used += 1


def bound(q):
    if max(q.numerator.bit_length(), q.denominator.bit_length()) > WIDTH:
        raise Limit("exact coefficient width limit")
    return q


def read_poly(data, dim, deg, maxterms=TERMS):
    need(type(data) is list and len(data) <= maxterms, "invalid sparse polynomial")
    result = {}
    for term in data:
        need(type(term) is list and len(term) == 2, "invalid term")
        c, e = term
        need(type(c) is int or (type(c) is str and len(c) <= 320 and _RE.fullmatch(c)), "not a rational")
        c = bound(Fraction(c))
        need(type(e) is list and len(e) == dim and all(small(i,0,deg) for i in e)
             and sum(e) <= deg, "invalid exponent vector")
        e = tuple(e)
        need(c and e not in result, "supply distinct, nonzero terms")
        result[e] = c
    return result


def source(p):
    need(type(p) is dict and set(p) == {"kind","variables","maps","observables","degree","max_features"}
         and p["kind"] == KIND, "not a closed polynomial observation contract")
    names = p["variables"]
    need(type(names) is list and 1 <= len(names) <= 6 and all(
        type(s) is str and 1 <= len(s) <= 60 for s in names) and len(set(names)) == len(names), "bad variables")
    n = len(names)
    d, cap = p["degree"], p["max_features"]
    need(small(d,1,4) and small(cap,1,6), "allowed degree 1..4 and feature cap 1..6")
    maps = p["maps"]
    need(type(maps) is dict and 1 <= len(maps) <= 8 and all(type(a) is str and 1 <= len(a) <= 60
         for a in maps), "invalid action names")
    actions = {}
    for a in sorted(maps):
        xs = maps[a]
        need(type(xs) is list and len(xs) == n, "state map shape mismatch")
        actions[a] = [read_poly(f,n,6,100) for f in xs]
    hs = p["observables"]
    need(type(hs) is list and 1 <= len(hs) <= cap, "invalid requested observables")
    return n,d,cap,actions,[read_poly(h,n,6,100) for h in hs]


def put(v,e,c):
    c = bound(c)
    if c:
        v[e] = c
        if len(v) > TERMS:
            raise Limit("sparse support limit")
    else:
        v.pop(e,None)


def axpy(v, other, c, meter):
    for e,x in other.items():
        meter.take()
        put(v,e,v.get(e,0) + c*x)


def times(u,v,meter):
    out = {}
    for e, x in u.items():
        for f, y in v.items():
            meter.take()
            g = tuple(i+j for i,j in zip(e,f,strict=True))
            if sum(g) > DEGREE:
                raise Limit("intermediate polynomial degree limit")
            put(out,g,out.get(g,0) + x*y)
    return out


def one(n):
    return {(0,)*n:Fraction(1)}


def substitute(f, variables, n, meter):
    """Literal substitution by sparse expansion; no linear solving."""
    out = {}
    for e, c in f.items():
        prod = one(n)
        for g, k in zip(variables,e,strict=True):
            for _ in range(k):
                prod = times(prod,g,meter)
        axpy(out,prod,c,meter)
    return out


def encode(f):
    return [[str(c),list(e)] for e,c in sorted(f.items())]


def solve_basis(features,n,d,meter):
    # Sparse elimination in free Q[X]. Each pivot polynomial comes with its
    # expression in the new indeterminates Y. No evaluation points or fitting.
    k = len(features)
    piv = {}
    def eliminate(v, expr):
        for col in sorted(piv):
            if col in v:
                c = -v[col]
                row, rep = piv[col]
                axpy(v,row,c,meter)
                axpy(expr,rep,c,meter)
        return v,expr
    cache = {():one(n)}
    for j in range(d+1):
        for factors in combinations_with_replacement(range(k),j):
            meter.take()
            if factors:
                cache[factors] = times(cache[factors[:-1]],features[factors[-1]],meter)
            e = tuple(factors.count(i) for i in range(k))
            v,expr = eliminate(cache[factors].copy(),{e:Fraction(1)})
            if v:
                col = min(v)
                b = v[col]
                piv[col] = ({t:bound(x/b) for t,x in v.items()}, {t:bound(x/b) for t,x in expr.items()})
    def solve(target):
        rem,expr = eliminate(target.copy(),{})
        return None if rem else {e:-c for e,c in expr.items()}
    return solve


def _check(p,c,meter):
    n,d,cap,actions,hs = source(p)
    need(type(c) is dict and set(c) == {"kind","contract","features","origins","updates"}
         and c["kind"] == TAG and c["contract"] == digest(p), "wrong source or certificate shape")
    fs, origins, updates = c["features"],c["origins"],c["updates"]
    need(type(fs) is list and len(hs) <= len(fs) <= cap and type(origins) is list and
         len(origins) == len(fs), "feature length mismatch")
    features = [read_poly(x,n,DEGREE) for x in fs]
    for i,(v,o) in enumerate(zip(features,origins)):
        if i < len(hs):
            need(o == ["observable",i] and type(o[1]) is int and v == hs[i], "wrong output")
        else:
            need(type(o) is list and len(o) == 3 and o[0] == "pullback" and small(o[1],0,i-1)
                 and type(o[2]) is str and o[2] in actions, "unfounded feature")
            need(v == substitute(features[o[1]],actions[o[2]],n,meter), "invalid feature origin")
    need(type(updates) is dict and set(updates) == set(actions), "missing or extra action")
    for a,fs_a in actions.items():
        gs = updates[a]
        need(type(gs) is list and len(gs) == len(features), "bad reduced action arity")
        for f,g in zip(features,gs):
            g = read_poly(g,len(features),d)
            need(substitute(f,fs_a,n,meter) == substitute(g,features,n,meter), "action identity fails")
    return True


def verify(problem,certificate):
    """Replay without invoking discovery, dictionary construction or elimination."""
    try:
        return _check(problem,certificate,Meter(2_000_000))
    except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError,RecursionError):
        return False


def discover(problem,budget=100000):
    meter = None
    try:
        meter = Meter(budget)
        n,d,cap,actions,features = source(problem)
        origins = [["observable",i] for i in range(len(features))]
        while True:
            solve = solve_basis(features,n,d,meter)
            updates = {a:[] for a in actions}
            missing = None
            for a,op in actions.items():
                for i,f in enumerate(features):
                    target = substitute(f,op,n,meter)
                    g = solve(target)
                    if g is None:
                        missing = (target,["pullback",i,a])
                        break
                    updates[a].append(encode(g))
                if missing: break
            if missing is None:
                break
            if len(features) == cap:
                raise Limit("no closure found before feature cap")
            features.append(missing[0]); origins.append(missing[1])
        c = {"kind":TAG,"contract":digest(problem),"features":list(map(encode,features)),
             "origins":origins,"updates":updates}
        _check(problem,c,meter)
        return {"status":"verified","work":meter.used,"certificate":c,
                "source_dimension":n,"feature_count":len(features),
                "scope":"all rational source states and all finite words over the declared actions"}
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,RecursionError) as err:
        return {"status":"open","work":meter.used if meter else 0,"reason":str(err),"certificate":None}

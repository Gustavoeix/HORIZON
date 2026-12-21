"""Exact finite junction-tree gluing over binary variables."""

from fractions import Fraction as F
from .morphe import key

KIND = "finite_binary_markov_gluing"
SCHEME = "finite_binary_junction_tree_v1"
SCOPE = "the supplied binary marginals admit the certified tree-factorized joint law"


def _int(x,lo,hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("integer outside finite gluing fragment")
    return x


def _r(x,bits):
    if type(x) is int and x.bit_length() <= bits:
        return F(x)
    if (type(x) is list and len(x) == 2 and all(type(v) is int and v.bit_length() <= bits for v in x)
        and x[1] > 0):
        return F(*x)
    raise ValueError("bounded rational expected")


def _dump(x):
    return x.numerator if x.denominator == 1 else [x.numerator,x.denominator]


def _parse(d):
    if type(d) is not dict or set(d) != {"kind","vertices","bags","tree"} or d["kind"] != KIND:
        raise ValueError("finite binary gluing specification")
    n = _int(d["vertices"],1,10)
    if type(d["bags"]) is not list or not 1 <= len(d["bags"]) <= 8:
        raise ValueError("bag count")
    bags = []
    for b in d["bags"]:
        if type(b) is not dict or set(b) != {"variables","mass"}:
            raise ValueError("bag keys")
        vs,ms = b["variables"],b["mass"]
        if type(vs) is not list or not 1 <= len(vs) <= min(5,n):
            raise ValueError("bag width")
        for v in vs:
            _int(v,0,n-1)
        if len(set(vs)) != len(vs) or type(ms) is not list or len(ms) != 2**len(vs):
            raise ValueError("variables or table dimensions")
        m = tuple(_r(x,12) for x in ms)
        if min(m) < 0 or sum(m) != 1:
            raise ValueError("bag must be a probability distribution")
        bags.append((tuple(vs),m))
    raw = d["tree"]
    k = len(bags)
    if type(raw) is not list or len(raw)>k*(k-1)//2:
        raise ValueError("tree size")
    edges = set()
    for e in raw:
        if type(e) is not list or len(e) != 2:
            raise ValueError("bag edge")
        u,v = sorted(_int(x,0,k-1) for x in e)
        if u==v or (u,v) in edges:
            raise ValueError("simple tree edges required")
        edges.add((u,v))
    return n,bags,sorted(edges)


def _index(bits, positions, width):
    out=0
    for i in positions:
        out=2*out+((bits>>(width-1-i))&1)
    return out


def _marginal(vs,mu,common):
    loc = [vs.index(x) for x in common]
    out = [F(0)]*(2**len(common))
    for a,w in enumerate(mu):
        out[_index(a,loc,len(vs))]+=w
    return out


def _scope(n,bags,edges):
    k=len(bags)
    adj=[set() for _ in bags]
    for u,v in edges:
        adj[u].add(v)
        adj[v].add(u)
    order=[0]
    parent={0:None}
    for u in order:
        for v in sorted(adj[u]):
            if v not in parent:
                order.append(v)
                parent[v]=u
    if len(edges)!=k-1 or len(order)!=k:
        return None,dict(kind="not_a_tree")
    for var in range(n):
        support={i for i,(vs,_) in enumerate(bags) if var in vs}
        if not support:
            return None,dict(kind="uncovered_variable",variable=var)
        reached={min(support)}
        queue=list(reached)
        for u in queue:
            for v in (adj[u]&support)-reached:
                reached.add(v)
                queue.append(v)
        if reached!=support:
            return None,dict(kind="running_intersection_failure",variable=var,
                             separated_bags=sorted(support-reached))
    sep={}
    for u,v in edges:
        a,A=bags[u]
        b,B=bags[v]
        common=tuple(sorted(set(a)&set(b)))
        x,y=_marginal(a,A,common),_marginal(b,B,common)
        if x!=y:
            j=next(j for j in range(len(x)) if x[j]!=y[j])
            return None,dict(kind="incompatible_overlap",edge=[u,v],assignment=j,
                             variables=list(common),left=_dump(x[j]),right=_dump(y[j]))
        sep[u,v]=common,x
    return (order,parent,sep),None


def verify(d,cert):
    """Check product law independently of the generator, and all input marginals."""
    try:
        n,bags,edges=_parse(d)
        scoped,obstruction=_scope(n,bags,edges)
        if (obstruction is not None or type(cert) is not dict
            or set(cert)!={"scheme","scope_key","joint"} or cert["scheme"]!=SCHEME
            or cert["scope_key"]!=key(d) or type(cert["joint"]) is not list
            or len(cert["joint"])!=2**n):
            return "rejected"
        _,_,sep=scoped
        out=[_r(v,8192) for v in cert["joint"]]
        if min(out)<0 or sum(out)!=1:
            return "rejected"
        for a,actual in enumerate(out):
            num,den=F(1),F(1)
            for vs,M in bags:
                num*=M[_index(a,vs,n)]
            for vs,M in sep.values():
                den*=M[_index(a,vs,n)]
            if (not den and (num or actual)) or (den and actual*den!=num):
                return "rejected"
        for vs,M in bags:
            if tuple(_marginal(tuple(range(n)),out,vs))!=M:
                return "rejected"
        return "proved"
    except (TypeError,ValueError,KeyError,IndexError,RecursionError):
        return "rejected"


def solve(d,budget=65536):
    n,bags,edges=_parse(d)
    _int(budget,1,131072)
    scoped,obstruction=_scope(n,bags,edges)
    if obstruction:
        return dict(status="open",scope=SCOPE,obstruction=obstruction,work=0)
    need=2**n*(2*len(bags)+len(edges))
    if budget<need:
        return dict(status="open",scope=SCOPE,obligations=["complete exact gluing and replay"],
                    work=0,required_work=need)
    order,parent,sep=scoped
    out=[]
    for a in range(2**n):
        vs,M=bags[0]
        w=M[_index(a,vs,n)]
        for v in order[1:]:
            p=parent[v]
            ov,S=sep[min(p,v),max(p,v)]
            den=S[_index(a,ov,n)]
            if not den:
                w=F(0)
                break
            vs,M=bags[v]
            w*=M[_index(a,vs,n)]/den
        out.append(_dump(w))
    cert=dict(scheme=SCHEME,scope_key=key(d),joint=out)
    if verify(d,cert)!="proved":
        raise AssertionError("finite Markov gluing certificate failed replay")
    return dict(status="proved",scope=SCOPE,work=need,certificate=cert)

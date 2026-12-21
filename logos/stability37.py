"""Finite certifying Mantel stability and bounded triangle deletion."""

from collections import Counter
from itertools import combinations
from math import comb

from .morphe import key,wire

MANTEL="mantel_stability"
REMOVAL="triangle_removal"
SCHEME="finite_graph_stability37_v1"
SCOPES={
    MANTEL:"edit bound from the submitted triangle-free graph to a particular complete bipartite graph",
    REMOVAL:"exact triangle count and certified interval for edge deletion to triangle-freeness of the submitted graph",
}


def _int(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:
        raise ValueError("integer outside the supported finite graph fragment")
    return x


def _edges(n,rows):
    if type(rows) is not list or len(rows)>comb(n,2):
        raise ValueError("edge list")
    out=set()
    for edge in rows:
        if type(edge) is not list or len(edge)!=2:
            raise ValueError("edge endpoints")
        x,y=sorted(_int(v,0,n-1) for v in edge)
        if x==y or (x,y) in out:
            raise ValueError("simple distinct edges required")
        out.add((x,y))
    return out


def _parse(d):
    if type(d) is not dict or set(d)!={"kind","vertices","edges"} or d["kind"] not in SCOPES:
        raise ValueError("finite graph stability specification")
    n=_int(d["vertices"],1,96)
    return n,_edges(n,d["edges"])


def _pairs(x):
    return list(combinations(x,2))


def _wire_edges(E):
    return [list(e) for e in sorted(E)]


def _bit_neighborhoods(n,E):
    A=[0]*n
    for u,v in E:
        A[u]|=1<<v
        A[v]|=1<<u
    return A


def _bits(x):
    while x:
        t=x&-x
        yield t.bit_length()-1
        x^=t


def _enumerate_triangles(E,A):
    for u,v in sorted(E):
        for w in _bits(A[u]&A[v]&~((1<<(v+1))-1)):
            yield (u,v,w)


def _mantel_stats(n,m,A,B,remove,add):
    d=len(A)
    Δ=d*(n-d)-m
    deficit=(n*n)//4-m
    return dict(left=sorted(A),right=sorted(B),degree=d,
                threshold=(n*n)//4,deficit=deficit,local_deficit=Δ,
                internal_edges=len(remove),missing_cross_edges=len(add),
                remove=_wire_edges(remove),add=_wire_edges(add),
                edit_count=len(remove)+len(add),certified_edit_bound=3*Δ,
                imbalance_squared=(len(A)-len(B))**2,
                certified_imbalance_squared_bound=n*n-4*m)


def _remove_stats(T,loads,k,D):
    peak=max(loads.values(),default=0)
    cover_bound=(T+peak-1)//peak if peak else 0
    return dict(triangle_count=T,max_triangle_load=peak,packing_size=k,
                lower_bound=max(k,cover_bound),upper_bound=len(D),certified_greedy_bound=3*k)


def _verify_mantel(n,E,triangles,c):
    if type(c) is not dict or set(c)!={"max_degree_vertex","statistics"} or triangles:
        return False
    v=_int(c["max_degree_vertex"],0,n-1)
    N=[set() for _ in range(n)]
    for x,y in E:
        N[x].add(y)
        N[y].add(x)
    if any(len(N[w])>len(N[v]) for w in range(n)):
        return False
    A=N[v]
    B=set(range(n))-A
    if any(x in A and y in A for x,y in E):
        return False
    ds=sum(len(N[x]) for x in B)
    rem=set()
    add=set()
    for u,w in combinations(range(n),2):
        if u in B and w in B and (u,w) in E:
            rem.add((u,w))
        if (u in A)!=(w in A) and (u,w) not in E:
            add.add((u,w))
    if ds!=len(E)+len(rem) or ds>len(A)*len(B):
        return False
    expected=_mantel_stats(n,len(E),A,B,rem,add)
    return (wire(expected)==wire(c["statistics"])
            and len(rem)<=expected["local_deficit"]<=expected["deficit"]
            and len(add)<=2*expected["local_deficit"]
            and expected["edit_count"]<=expected["certified_edit_bound"]
            and expected["imbalance_squared"]<=expected["certified_imbalance_squared_bound"])


def _verify_removal(n,E,T,c):
    if type(c) is not dict or set(c)!={"packing","delete","statistics"}:
        return False
    if type(c["packing"]) is not list or len(c["packing"])>len(E)//3:
        return False
    packed_edges=set()
    actual=set(T)
    for row in c["packing"]:
        if type(row) is not list or len(row)!=3:
            return False
        t=tuple(sorted(_int(x,0,n-1) for x in row))
        W=set(_pairs(t))
        if t not in actual or not W.isdisjoint(packed_edges):
            return False
        packed_edges.update(W)
    D=_edges(n,c["delete"])
    if not D<=packed_edges:
        return False
    load=Counter()
    for t in T:
        W=_pairs(t)
        if D.isdisjoint(W):
            return False
        load.update(W)
    k=len(c["packing"])
    expected=_remove_stats(len(T),load,k,D)
    return (wire(c["statistics"])==wire(expected) and expected["lower_bound"]<=len(D)
            and len(D)<=3*k<=3*len(T))


def verify(d,cert):
    """Replay against original edges with an independent enumeration of triples."""
    try:
        n,E=_parse(d)
        if (type(cert) is not dict or set(cert)!={"scheme","scope_key","detail"}
            or cert["scheme"]!=SCHEME or cert["scope_key"]!=key(d)):
            return "rejected"
        T=[t for t in combinations(range(n),3) if all(e in E for e in _pairs(t))]
        ok=(_verify_mantel if d["kind"]==MANTEL else _verify_removal)(n,E,T,cert["detail"])
        return "proved" if ok else "rejected"
    except (TypeError,ValueError,KeyError,IndexError,RecursionError):
        return "rejected"


def _removal(T):
    owner={}
    packing=[]
    D=set()
    for i,t in enumerate(T):
        W=_pairs(t)
        for e in W:
            owner.setdefault(e,[]).append(i)
        if D.isdisjoint(W):
            D.update(W)
            packing.append(list(t))
    hits=[sum(e in D for e in _pairs(t)) for t in T]
    for e in sorted(D,key=lambda e:(len(owner[e]),e)):
        if all(hits[i]>1 for i in owner[e]):
            D.remove(e)
            for i in owner[e]:
                hits[i]-=1
    return dict(packing=packing,delete=_wire_edges(D),
                statistics=_remove_stats(len(T),{e:len(x) for e,x in owner.items()},len(packing),D))


def solve(d,budget=150_000):
    n,E=_parse(d)
    _int(budget,1,300_000)
    scope=SCOPES[d["kind"]]
    work=comb(n,3)+n*n+len(E)
    if budget<work:
        return dict(status="open",scope=scope,work=0,required_work=work,
                    obligations=["verify the finite graph and construct the edit certificate"])
    N=_bit_neighborhoods(n,E)
    if d["kind"]==MANTEL:
        t=next(_enumerate_triangles(E,N),None)
        if t is not None:
            return dict(status="open",scope=scope,work=work,
                        obstruction=dict(kind="triangle_violates_hypothesis",vertices=list(t)))
        v=max(range(n),key=lambda x:N[x].bit_count())
        A=set(_bits(N[v]))
        B=set(range(n))-A
        remove={e for e in E if set(e)<=B}
        add={tuple(sorted((x,y))) for x in A for y in B}-E
        detail=dict(max_degree_vertex=v,statistics=_mantel_stats(n,len(E),A,B,remove,add))
    else:
        detail=_removal(list(_enumerate_triangles(E,N)))
    cert=dict(scheme=SCHEME,scope_key=key(d),detail=detail)
    if verify(d,cert)!="proved":
        raise AssertionError("finite stability certificate failed independent replay")
    return dict(status="proved",scope=scope,work=work,certificate=cert,statistics=detail["statistics"])

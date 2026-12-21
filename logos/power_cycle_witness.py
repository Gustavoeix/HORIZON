"""Scoped witnesses for power-of-two cycles in submitted finite graphs.

A search miss is OPEN even if the enumerator exhausted a chosen budget. This
module is not a verifier of a universal theorem or of a conjectural negation.
"""
from .morphe import key

SCHEMA="power-two-cycle-witness-v1"


def _read(spec):
    if type(spec) is not dict or set(spec)!={"vertices","edges","min_degree"}:
        raise ValueError("power-cycle graph contract")
    n,d=spec["vertices"],spec["min_degree"]
    if type(n) is not int or not 4<=n<=60 or type(d) is not int or not 3<=d<n:
        raise ValueError("graph scope")
    edges=spec["edges"]
    if type(edges) is not list or len(edges)>n*(n-1)//2:
        raise ValueError("finite simple graph")
    seen=set()
    A=[set() for _ in range(n)]
    for row in edges:
        if type(row) is not list or len(row)!=2 or any(type(x) is not int or not 0<=x<n for x in row) or row[0]==row[1]:
            raise ValueError("simple adjacency required")
        u,v=sorted(row)
        if (u,v) in seen:
            raise ValueError("multiple edges")
        seen.add((u,v));A[u].add(v);A[v].add(u)
    if any(len(s)<d for s in A):raise ValueError("minimum degree precondition failed")
    return A,key([SCHEMA,n,d,sorted(seen)])


def verify(spec,cert):
    A,scope=_read(spec)
    if (type(cert) is not dict or set(cert)!={"schema","scope","cycle"} or
        cert["schema"]!=SCHEMA or cert["scope"]!=scope):
        return "rejected"
    c=cert["cycle"]
    if (type(c) is not list or len(c)<4 or len(c)&(len(c)-1) or
        any(type(x) is not int or not 0<=x<len(A) for x in c) or
        len(c)!=len(set(c)) or any(v not in A[u] for u,v in zip(c,c[1:]+c[:1]))):
        return "rejected"
    return "proved"


def solve(spec,budget=12000):
    A,scope=_read(spec)
    if type(budget) is not int or not 1<=budget<=100000:
        raise ValueError("bounded proof search budget")
    work=0;n=len(A);target=4
    note="Only the exact submitted finite graph is certified."
    while target<=n:
        for start in range(n):
            todo=[([start],{start})]
            while todo:
                if work==budget:
                    return dict(status="open",reason="budget exhausted",work=work,scope=note)
                p,used=todo.pop();work+=1
                if len(p)==target:
                    if start in A[p[-1]]:
                        cert=dict(schema=SCHEMA,scope=scope,cycle=p)
                        if verify(spec,cert)!="proved":
                            raise ValueError("internal witness check failed")
                        return dict(status="proved",certificate=cert,length=target,work=work,scope=note)
                    continue
                # Canonical start removes rotations without inventing edges.
                for v in sorted(A[p[-1]],reverse=True):
                    if v>start and v not in used:
                        todo.append((p+[v],used|{v}))
        target*=2
    return dict(status="open",reason="this witness search found no qualifying cycle",
                work=work,scope=note)

"""Small exact combinatorics methods with independent certificate replay."""
from itertools import product

from .morphe import key,wire

ORBITS = "graph_orbits"
COVER = "weighted_second_moment_cover"
SCHEME = "methods35_combinatorics_v1"
GROUP_CAP = 64
ASSIGNMENT_CAP = 16_384
SCOPES = {
    ORBITS:"orbit count for the supplied graph constraints and generated vertex action",
    COVER:"lower bound on the union of the supplied finite incidence sets",
}


def _int(x,lo,hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("integer outside supported range")
    return x


def _graph(d):
    if set(d) != {"kind","vertices","edges","policy","colors","quota","generators"}:
        raise ValueError("graph action scope")
    n,q = _int(d["vertices"],1,12),_int(d["colors"],2,4)
    if q**n > ASSIGNMENT_CAP or d["policy"] not in ("proper","independent"):
        raise ValueError("assignment bound or policy")
    if d["policy"]=="independent" and q!=2:
        raise ValueError("binary marks required for independent sets")
    raw = d["edges"]
    if type(raw) is not list or len(raw)>n*(n-1)//2:
        raise ValueError("edge bound")
    E=set()
    for edge in raw:
        if type(edge) is not list or len(edge)!=2:
            raise ValueError("edge pair")
        u,v=sorted(_int(x,0,n-1) for x in edge)
        if u==v or (u,v) in E:
            raise ValueError("edges must be simple and distinct")
        E.add((u,v))
    quota=d["quota"]
    if quota is not None:
        if type(quota) is not list or len(quota)!=q or sum(_int(x,0,n) for x in quota)!=n:
            raise ValueError("exact per-color quotas")
        quota=tuple(quota)
    raw=d["generators"]
    if type(raw) is not list or len(raw)>8:
        raise ValueError("generator bound")
    G=[]
    for row in raw:
        if type(row) is not list or len(row)!=n:
            raise ValueError("permutation")
        perm=tuple(_int(x,0,n-1) for x in row)
        if len(set(perm))!=n:
            raise ValueError("permutation must be bijective")
        G.append(perm)
    return n,q,sorted(E),d["policy"],quota,G


def _cover(d):
    if set(d)!={"kind","universe_size","sets","weights"}:
        raise ValueError("finite coverage scope")
    n=_int(d["universe_size"],1,256)
    if type(d["sets"]) is not list or not 1<=len(d["sets"])<=32:
        raise ValueError("incidence set count")
    sets=[]
    for raw in d["sets"]:
        if type(raw) is not list or len(raw)>n:
            raise ValueError("finite incidence row")
        row={_int(x,0,n-1) for x in raw}
        if len(row)!=len(raw):
            raise ValueError("duplicate incidence element")
        sets.append(row)
    raw=d["weights"]
    if type(raw) is not list or len(raw)!=len(sets):
        raise ValueError("one weight per set")
    return n,sets,[_int(w,0,1024) for w in raw]


class _Depleted(Exception):
    pass


class _Work:
    def __init__(self,budget):
        self.bound = _int(budget,1,2_000_000)
        self.spent=0

    def use(self,amount=1):
        if self.spent+amount>self.bound:
            raise _Depleted
        self.spent+=amount


def _obstruction(E,G):
    edges=set(E)
    for i,g in enumerate(G):
        for u,v in E:
            image=tuple(sorted((g[u],g[v])))
            if image not in edges:
                return dict(kind="generator_not_graph_automorphism",generator=i,edge=[u,v],image=list(image))
    return None


def _closure(n,generators,work):
    ident=tuple(range(n))
    group,queue={ident},[ident]
    for h in queue:
        for g in generators:
            work.use()
            v=tuple(h[g[i]] for i in range(n))
            if v not in group:
                if len(group)==GROUP_CAP:
                    return None
                group.add(v)
                queue.append(v)
    return sorted(group)


def _conflict(a,b,policy):
    return a==b if policy=="proper" else a==b==1


def _fixed_quotient(g,q,E,policy,quota,work):
    n=len(g)
    c=[-1]*n
    sizes=[]
    for start in range(n):
        if c[start]>=0:
            continue
        x,k=start,0
        while c[x]<0:
            c[x]=len(sizes)
            x=g[x]
            k+=1
        sizes.append(k)
    edges=sorted({tuple(sorted((c[u],c[v]))) for u,v in E})
    if policy=="proper" and any(u==v for u,v in edges):
        return 0
    count=0
    for values in product(range(q),repeat=len(sizes)):
        work.use()
        if any(_conflict(values[u],values[v],policy) for u,v in edges):
            continue
        if quota is not None:
            totals=[0]*q
            for x,w in zip(values,sizes,strict=True):
                totals[x]+=w
            if tuple(totals)!=quota:
                continue
        count+=1
    return count


def _check_group(n,G,rows):
    if type(rows) is not list or not 1<=len(rows)<=GROUP_CAP:
        return None
    proposed={}
    for e in rows:
        if type(e) is not dict or set(e)!={"permutation","fixed"}:
            return None
        v=e["permutation"]
        if type(v) is not list or len(v)!=n:
            return None
        h=tuple(_int(x,0,n-1) for x in v)
        if len(set(h))!=n or h in proposed:
            return None
        proposed[h]=_int(e["fixed"],0,ASSIGNMENT_CAP)
    ident=tuple(range(n))
    seen,queue={ident},[ident]
    for h in queue:
        if h not in proposed:
            return None
        for g in G:
            v=tuple(g[x] for x in h)
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return proposed if set(proposed)==seen else None


def _verify_orbits(d,c):
    n,q,E,policy,quota,G=_graph(d)
    if type(c) is not dict or set(c)!={"action","orbit_count"} or _obstruction(E,G):
        return False
    proposed=_check_group(n,G,c["action"])
    if proposed is None:
        return False
    # Replay on the original graph: no quotient cycles or contracted edges used.
    actual=dict.fromkeys(proposed,0)
    for x in product(range(q),repeat=n):
        if quota is not None and tuple(x.count(a) for a in range(q))!=quota:
            continue
        if any(_conflict(x[u],x[v],policy) for u,v in E):
            continue
        for g in proposed:
            if all(x[i]==x[g[i]] for i in range(n)):
                actual[g]+=1
    return (actual==proposed and type(c["orbit_count"]) is int
            and c["orbit_count"]*len(actual)==sum(actual.values()))


def _coverage_data(s1,s2):
    return dict(first_moment=s1,second_moment=s2,
                lower_bound=(s1*s1+s2-1)//s2 if s2 else 0)


def _verify_cover(d,c):
    n,sets,w=_cover(d)
    masses=[0]*n
    for A,k in zip(sets,w,strict=True):
        for x in A:
            masses[x]+=k
    detail=_coverage_data(sum(masses),sum(x*x for x in masses))
    return wire(detail)==wire(c)


def verify(d,cert):
    try:
        if (type(d) is not dict or d.get("kind") not in SCOPES or type(cert) is not dict
            or set(cert)!={"scheme","scope_key","detail"} or cert["scheme"]!=SCHEME
            or cert["scope_key"]!=key(d)):
            return "rejected"
        ok=(_verify_orbits if d["kind"]==ORBITS else _verify_cover)(d,cert["detail"])
        return "proved" if ok else "rejected"
    except (TypeError,ValueError,KeyError,IndexError,RecursionError):
        return "rejected"


def solve(d,budget=100000):
    if type(d) is not dict or d.get("kind") not in SCOPES:
        raise ValueError("combinatorics fragment")
    k=d["kind"]
    scope=SCOPES[k]
    work=_Work(budget)
    try:
        if k==ORBITS:
            n,q,E,policy,quota,G=_graph(d)
            obstruction=_obstruction(E,G)
            if obstruction is not None:
                return dict(status="open",scope=scope,obstruction=obstruction,work=work.spent)
            group=_closure(n,G,work)
            if group is None:
                return dict(status="open",scope=scope,work=work.spent,
                            obligations=["complete the full generated action beyond the group cap"])
            values=[_fixed_quotient(g,q,E,policy,quota,work) for g in group]
            orbit,rest=divmod(sum(values),len(group))
            if rest:
                raise AssertionError("Burnside sum must divide group order")
            detail=dict(action=[dict(permutation=list(g),fixed=m) for g,m in zip(group,values,strict=True)],
                        orbit_count=orbit)
        else:
            _,sets,w=_cover(d)
            s1=sum(len(A)*a for A,a in zip(sets,w,strict=True))
            s2=sum(len(A)*a*a for A,a in zip(sets,w,strict=True))
            for i,A in enumerate(sets):
                for j in range(i):
                    work.use()
                    s2+=2*w[i]*w[j]*len(A&sets[j])
            detail=_coverage_data(s1,s2)
        cert=dict(scheme=SCHEME,scope_key=key(d),detail=detail)
        if verify(d,cert)!="proved":
            raise AssertionError("independent combinatorics certificate replay failed")
        return dict(status="proved",scope=scope,work=work.spent,certificate=cert)
    except _Depleted:
        return dict(status="open",scope=scope,work=work.spent,obligations=["finish exact compilation"])

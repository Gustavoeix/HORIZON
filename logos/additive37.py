"""Exact additive-combinatorics certificates for small finite subsets of Z.

A monotone grid path generates a base chain in A+B. Selected
nonoverlapping diagonal gadgets each exchange its two steps to contribute a
distinct additional sum. Replay separately checks sum multiplicities,
difference-energy, and that each gadget is a genuine unused extra sum.
"""
from collections import Counter
from heapq import heappop, heappush

from .morphe import key

SCHEMA = "integer_sumset_path_v1"
MAX_SIZE = 64
MAX_ABS = 1000000
MAX_BUDGET = 300000


class _Limit(Exception):
    pass


class _Work:
    def __init__(self,n):
        if type(n) is not int or not 0<=n<=MAX_BUDGET:
            raise ValueError("additive work must be 0..300000")
        self.n,self.used=n,0

    def take(self,n=1):
        if self.used+n>self.n:
            raise _Limit
        self.used+=n


def _set(x):
    if (type(x) is not list or not 1<=len(x)<=MAX_SIZE or
            any(type(v) is not int or abs(v)>MAX_ABS for v in x) or
            len(set(x))!=len(x)):
        raise ValueError("explicit nonempty bounded set of distinct integers required")
    return tuple(sorted(x))


def _read(spec):
    if type(spec) is not dict or set(spec)!={"A","B"}:
        raise ValueError("submit exactly two explicit integer sets A and B")
    return _set(spec["A"]),_set(spec["B"]),key(spec)


def _gaps(A):
    return [b-a for a,b in zip(A,A[1:])]


def _progression(A):
    g=_gaps(A)
    if g and any(x!=g[0] for x in g):
        return None
    return dict(start=A[0],step=g[0] if g else None,length=len(A))


def _path(A,B,work):
    """Optimize certified nonoverlapping swap bonuses in the grid grammar."""
    ga,gb=_gaps(A),_gaps(B)
    m,n=len(A),len(B)
    dp=[[0]*n for _ in A]
    for i in range(m-2,-1,-1):
        for j in range(n-2,-1,-1):
            work.take()
            aa,bb=dp[i+1][j],dp[i][j+1]
            dd=1+dp[i+1][j+1] if ga[i]!=gb[j] else 0
            dp[i][j]=max(aa,bb,dd)
    i=j=0; route=[]; extra=[]
    while i<m-1 or j<n-1:
        work.take()
        if (i<m-1 and j<n-1 and ga[i]!=gb[j] and
                dp[i][j]==1+dp[i+1][j+1]):
            route.append("D");extra.append(A[i]+B[j+1]);i+=1;j+=1
        elif i<m-1 and (j==n-1 or dp[i+1][j]>=dp[i][j+1]):
            route.append("A"); i+=1
        else:
            route.append("B"); j+=1
    return "".join(route),extra


def _heap_counts(A,B,work):
    """Independently merge the sorted rows a+B with exact multiplicity."""
    heap=[]
    for i,a in enumerate(A):
        work.take();heappush(heap,(a+B[0],i,0))
    out=[]
    while heap:
        work.take()
        z,i,j=heappop(heap)
        if out and out[-1][0]==z:
            out[-1][1]+=1
        else:
            out.append([z,1])
        if j+1<len(B):
            heappush(heap,(A[i]+B[j+1],i,j+1))
    return out


def _positive_difference_counts(A,work):
    out={}
    for i,v in enumerate(A):
        for j in range(i):
            work.take()
            d=v-A[j]
            out[d]=out.get(d,0)+1
    return out


def _path_replay(A,B,route,claimed,work):
    m,n=len(A),len(B)
    if (type(route) is not str or len(route)>m+n-2 or
            type(claimed) is not list or len(claimed)>min(m-1,n-1)
            or any(type(v) is not int for v in claimed)):
        raise ValueError("bounded grid path evidence")
    chain=[A[0]+B[0]]; bonus=[]; i=j=0
    for step in route:
        work.take()
        if step=="A" and i+1<m:
            i+=1
        elif step=="B" and j+1<n:
            j+=1
        elif step=="D" and i+1<m and j+1<n:
            h=A[i+1]+B[j];v=A[i]+B[j+1];end=A[i+1]+B[j+1]
            if h==v or not chain[-1]<min(h,v)<=max(h,v)<end:
                raise ValueError("not an unequal-gap separated switch")
            chain.append(h);bonus.append(v);i+=1;j+=1
        else:
            raise ValueError("invalid grid movement")
        chain.append(A[i]+B[j])
    if ((i,j)!=(m-1,n-1) or len(chain)!=m+n-1 or
            any(a>=b for a,b in zip(chain,chain[1:])) or bonus!=claimed or
            len(set(bonus))!=len(bonus) or set(bonus)&set(chain)):
        raise ValueError("incomplete grid chain or non-distinct unused sums")
    return chain,bonus


def _inverse(A,B,defect):
    pa,pb=_progression(A),_progression(B)
    out={}
    if not defect and min(len(A),len(B))>1:
        if not pa or not pb or pa["step"]!=pb["step"]:
            raise ValueError("minimum sum support without common progression step")
        out["minimum_case"]=dict(A=pa,B=pb)
    for name,X,Y,py in (("A",A,B,pb),("B",B,A,pa)):
        if py is None or len(Y)-1<=defect:
            continue
        d=py["step"]
        breaks=[i+1 for i,g in enumerate(_gaps(X)) if g!=d]
        if len(breaks)>defect:
            raise ValueError("invalid near-minimum progression law")
        endpoints=[0]+breaks+[len(X)]
        runs=[dict(start=X[l],step=d,length=r-l) for l,r in zip(endpoints,endpoints[1:])]
        out[f"{name}_runs"]=dict(step=d,upper_bound=defect+1,runs=runs)
    return out


def verify_additive_certificate(spec,certificate,budget=180000):
    A,B,digest=_read(spec);w=_Work(budget)
    try:
        if (type(certificate) is not dict or set(certificate)!={"schema","specification",
                "representations","energy","path","extra_sums"} or
                certificate["schema"]!=SCHEMA or certificate["specification"]!=digest):
            raise ValueError("original sets must be preserved")
        rows=certificate["representations"]
        if (type(rows) is not list or not 1<=len(rows)<=len(A)*len(B) or
                any(type(v) is not list or len(v)!=2 or
                    any(type(x) is not int for x in v) or not 1<=v[1]<=min(len(A),len(B))
                    for v in rows)):
            raise ValueError("multiplicity table bound")
        actual=_heap_counts(A,B,w)
        if rows!=actual:
            raise ValueError("exact sum multiplicity mismatch")
        DA,DB=_positive_difference_counts(A,w),_positive_difference_counts(B,w)
        w.take(len(DA))
        pairs=len(A)*len(B)
        energy=pairs+2*sum(c*DB.get(d,0) for d,c in DA.items())
        if (type(certificate["energy"]) is not int or certificate["energy"]!=energy
                or energy!=sum(c*c for _,c in actual)):
            raise ValueError("independent additive energy mismatch")
        chain,bonus=_path_replay(A,B,certificate["path"],certificate["extra_sums"],w)
        nonzero={z for z,_ in actual}
        if not all(z in nonzero for z in chain+bonus):
            raise ValueError("nonmember in path support")
        size=len(actual); base=len(A)+len(B)-1
        cs=(pairs*pairs+energy-1)//energy
        lower=max(cs,base+len(bonus))
        if size<lower:
            raise ValueError("certified bounds conflict with exact support")
        delta=size-base
        return dict(valid=True,status="proved",work=w.used,sumset_size=size,
                    energy=energy,cs_lower=cs,path_lower=base+len(bonus),
                    certified_lower=lower,defect=delta,inverse=_inverse(A,B,delta),
                    cs_equality=size*energy==pairs*pairs)
    except _Limit:
        return dict(valid=False,status="open",reason="replay work budget",work=w.used)
    except (ValueError,TypeError,KeyError):
        return dict(valid=False,status="open",reason="invalid scoped additive certificate",work=w.used)


def solve(spec,budget=180000):
    A,B,digest=_read(spec);w=_Work(budget)
    try:
        representations=Counter()
        for a in A:
            for b in B:
                w.take()
                representations[a+b]+=1
        energy=sum(k*k for k in representations.values())
        p,bonus=_path(A,B,w)
        c=dict(schema=SCHEMA,specification=digest,
               representations=[[v,k] for v,k in sorted(representations.items())],
               energy=energy,path=p,extra_sums=bonus)
        proof=verify_additive_certificate(spec,c,budget-w.used)
        w.take(proof["work"])
        if not proof["valid"]:
            return dict(status="open",reason=proof["reason"],work=w.used)
        return dict(status="proved",certificate=c,audit=proof,work=w.used,
                    sumset_size=proof["sumset_size"],energy=energy,
                    certified_lower=proof["certified_lower"],defect=proof["defect"],
                    inverse=proof["inverse"])
    except _Limit:
        return dict(status="open",reason="combined search/replay work budget",work=w.used)


def verify(spec,certificate):
    return "proved" if verify_additive_certificate(spec,certificate)["valid"] else "open"

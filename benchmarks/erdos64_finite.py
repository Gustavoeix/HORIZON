"""Frozen bounded graph audit for Erdős Problem 64. Two exhaustive algorithms."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations, combinations_with_replacement, permutations
import json
from math import factorial, prod
from pathlib import Path
from time import perf_counter

LOCK=Path(__file__).with_name("erdos64_finite_lock.json")

def manifest():
    return {
      "protocol":"erdos-gyarfas-64-bounded-v1",
      "problem":"For every finite simple graph of minimum degree at least three, is there a simple cycle of length a power of two?",
      "source":"https://github.com/google-deepmind/formal-conjectures/blob/main/FormalConjectures/ErdosProblems/64.lean",
      "status_scope":"cataloged open generally; benchmark only orders 4 through 9",
      "orders":list(range(4,10)),
      "min_degree":3,
      "methods":["vertex-neighborhood branching, 3-edge-path pruning","degree-profile branching, distinct codegree pruning"],
      "expected_checks":["match counts both methods, count n-vertex graphs with delta >=3 and no C4",
                         "match residual counts after excluding C8",
                         "an explicit C8 certificate in the Petersen calibration graph"],
      "stop":"exhaust prescribed orders only, no larger/novel/host claim",
      "inference":"none; interval completeness verified by two deterministic bounded enumerations",
    }

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def take(mask):
    while mask:
        bit=mask&-mask
        yield bit.bit_length()-1
        mask-=bit

def has_cycle_path(A,k):
    if len(A)<k: return False
    # Force the least vertex of the cycle to be the start.
    def visit(v,used,left,start,allowed):
        if not left:
            return bool(A[v]&(1<<start))
        return any(visit(w,used|(1<<w),left-1,start,allowed)
                   for w in take(A[v]&allowed&~used))
    for v in range(len(A)-k+1):
        allowed=((1<<len(A))-1)^((1<<(v+1))-1)
        if visit(v,1<<v,k-1,v,allowed):
            return True
    return False

def cyclic_order(A,k):
    # Independent edge-by-edge cycle oracle, used only on surviving graphs.
    n=len(A)
    if n<k: return None
    for vertices in combinations(range(n),k):
        v,*tail=vertices
        for p in permutations(tail):
            # Orientation can be reversed; just one of them is enough.
            if p[0]>p[-1]:
                continue
            seq=(v,*p)
            if all(A[a]&(1<<b) for a,b in zip(seq,seq[1:]+seq[:1])):
                return seq
    return None

def by_paths(n):
    A=[0]*n
    cap=n*(n-1)//2
    count=bad=nodes=0
    def rec(v):
        nonlocal nodes,count,bad
        nodes+=1
        if v==n:
            count+=1
            bad+=not has_cycle_path(A,8)
            return
        deg=[a.bit_count() for a in A]
        if any(deg[x]+(n-v-1)<3 for x in range(v,n)):
            return
        if sum(max(3,d)*(max(3,d)-1)//2 for d in deg)>cap:
            return
        # Each edge touching a previous vertex is already fixed.
        eligible=[]
        for w in range(v+1,n):
            if not any(A[x]&A[w] for x in take(A[v])):
                eligible.append(w)
        for k in range(max(0,3-deg[v]),len(eligible)+1):
            for ws in combinations(eligible,k):
                for w in ws:
                    if any(A[x]&A[w] for x in take(A[v])):
                        break
                    A[v]|=1<<w; A[w]|=1<<v
                else:
                    rec(v+1)
                    w=None
                # Only delete edges introduced in this branch.
                for x in ws:
                    if x==w:
                        break
                    A[v]^=1<<x;A[x]^=1<<v
    if 3*n<=cap:
        rec(0)
    return dict(c4_free=count,c4_c8_free=bad,nodes=nodes)

def by_codegrees(n):
    total=bad=nodes=profiles=0
    cap=n*(n-1)//2
    for target in combinations_with_replacement(range(3,n),n):
        if sum(target)%2 or sum(d*(d-1)//2 for d in target)>cap:
            continue
        profiles+=1
        A=[0]*n
        scale=factorial(n)//prod(factorial(m) for m in Counter(target).values())
        def grow(v):
            nonlocal total,bad,nodes
            nodes+=1
            if v==n:
                total+=scale
                bad+=scale*(cyclic_order(A,8) is None)
                return
            residual=[target[i]-m.bit_count() for i,m in enumerate(A)]
            if any(d<0 or d>n-v-1 for d in residual[v:]):
                return
            neighbors=[u for u in range(v+1,n) if residual[u]>0]
            for ws in combinations(neighbors,residual[v]):
                for w in ws:
                    A[v]|=1<<w;A[w]|=1<<v
                if all((A[i]&A[j]).bit_count()<=1 for i in range(n) for j in range(i)):
                    grow(v+1)
                for w in ws:
                    A[v]^=1<<w;A[w]^=1<<v
        grow(0)
    return dict(c4_free=total,c4_c8_free=bad,nodes=nodes,degree_profiles=profiles)

def petersen():
    A=[0]*10
    edges={tuple(sorted((i,(i+1)%5))) for i in range(5)}
    edges|={tuple(sorted((5+i,5+(i+2)%5))) for i in range(5)}
    edges|={(i,i+5) for i in range(5)}
    for a,b in edges:
        A[a]|=1<<b;A[b]|=1<<a
    return A,sorted(edges)

def check_witness(A,c,k):
    return (isinstance(c,(list,tuple)) and len(c)==k and len(set(c))==k
            and all(type(v) is int and 0<=v<len(A) for v in c)
            and all(A[a]&(1<<b) for a,b in zip(c,(*c[1:],c[0]))))

def run():
    plan=manifest()
    frozen=json.loads(LOCK.read_text())
    if digest(plan)!=frozen["sha256"] or digest(frozen["plan"])!=frozen["sha256"]:
        raise ValueError("finite study preregistration mismatch")
    rows=[]
    for n in plan["orders"]:
        t=perf_counter();a=by_paths(n);ew=perf_counter()-t
        t=perf_counter();b=by_codegrees(n);ee=perf_counter()-t
        assert (a["c4_free"],a["c4_c8_free"])==(b["c4_free"],b["c4_c8_free"]),(n,a,b)
        rows.append(dict(order=n,path_method=a,codegree_method=b,path_wall_seconds=ew,codegree_wall_seconds=ee))
    A,edges=petersen();c=cyclic_order(A,8)
    assert all(m.bit_count()==3 for m in A) and cyclic_order(A,4) is None
    assert check_witness(A,c,8) and has_cycle_path(A,8) and not has_cycle_path(A,4)
    return dict(protocol_sha256=frozen["sha256"],rows=rows,
        bounded_status="verified_no_counterexample_in_scope" if not any(x["path_method"]["c4_c8_free"] for x in rows) else "finite_counterexample_found",
        main_problem="not resolved by this finite audit",tokens=None,
        calibration=dict(name="Petersen graph",edges=edges,simple_C8=list(c),no_C4=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze",action="store_true")
    args=p.parse_args()
    plan=manifest()
    print(json.dumps(dict(plan=plan,sha256=digest(plan)) if args.freeze else run(),indent=2))


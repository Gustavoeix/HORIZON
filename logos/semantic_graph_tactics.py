"""Executable finite graph tactics for Audited-PAIDEIA experiments."""
from collections import deque

from .semantic_paideia import CERT_GOAL, _features_input, _instance, replay_cert


def attempt(case,method,budget=256):
    """Construct and independently replay one tactic. Not a general theorem."""
    _features_input(case)
    if type(budget) is not int or not 1<=budget<=2000 or type(method) is not str:
        raise ValueError("graph tactic budget")
    if method not in CERT_GOAL or CERT_GOAL[method]!=case["goal"] or case.get("instance") is None:
        return dict(status="open",reason="out_of_scope",work=0)
    n,E,D,L=_instance(case["instance"],case["structure"])
    if D != (method in ("rank_function","cycle_obstruction")):
        return dict(status="open",reason="out_of_scope",work=0)
    adj=[[] for _ in range(n)]
    for a,b in sorted(E):
        adj[a].append(b)
        if not D:
            adj[b].append(a)
    ticks=0
    evidence=None
    class Budget(Exception):
        pass
    def tick():
        nonlocal ticks
        if ticks==budget:
            raise Budget()
        ticks+=1
    try:
        if method=="rank_function":
            ind=[0]*n
            for a,b in E:
                tick();ind[b]+=1
            todo=deque(v for v in range(n) if not ind[v]); order=[]
            while todo:
                v=todo.popleft();order.append(v)
                for u in adj[v]:
                    tick();ind[u]-=1
                    if not ind[u]:
                        todo.append(u)
            if len(order)==n:
                evidence=dict(order=order)
        elif method=="cycle_obstruction":
            state=[0]*n; trail=[]
            def visit(v):
                state[v]=1;trail.append(v)
                for u in adj[v]:
                    tick()
                    if state[u]==1:
                        return trail[trail.index(u):]
                    if state[u]==0:
                        found=visit(u)
                        if found is not None:
                            return found
                trail.pop();state[v]=2
            for v in range(n):
                if not state[v]:
                    cycle=visit(v)
                    if cycle is not None:
                        evidence=dict(cycle=cycle);break
        elif method in ("partition_coloring","odd_cycle"):
            hues={}; parent={}; cycle=None
            def path(v):
                p=[v]
                while p[-1] in parent:
                    p.append(parent[p[-1]])
                return p
            for v in range(n):
                if v in hues:
                    continue
                hues[v]=0; todo=deque([v])
                while todo and cycle is None:
                    a=todo.popleft()
                    for b in adj[a]:
                        tick()
                        if b not in hues:
                            hues[b]=1-hues[a];parent[b]=a;todo.append(b)
                        elif hues[a]==hues[b]:
                            p,q=path(a),path(b)
                            while len(p)>1 and len(q)>1 and p[-2]==q[-2]:
                                p.pop();q.pop()
                            cycle=p+q[-2::-1] if len(q)>1 else p
                            break
                if cycle is not None:
                    break
            if method=="odd_cycle" and cycle is not None:
                evidence=dict(cycle=cycle)
            if method=="partition_coloring" and cycle is None:
                evidence=dict(colors=[hues[v] for v in range(n)])
        elif method in ("component_cut","spanning_tree"):
            todo=deque([0]); reached={0}; tree=[]
            while todo:
                a=todo.popleft()
                for b in adj[a]:
                    tick()
                    if b not in reached:
                        reached.add(b);todo.append(b);tree.append([a,b])
            if method=="component_cut" and len(reached)<n:
                evidence=dict(side=sorted(reached))
            if method=="spanning_tree" and len(reached)==n:
                evidence=dict(tree=tree)
        elif method=="cover_duality" and case["structure"]=="bipartite_graph":
            ml={};mr={}
            while True:
                visitL=L-ml.keys(); visitR=set()
                todo=deque(sorted(visitL)); prev={}; free=None
                while todo and free is None:
                    l=todo.popleft()
                    for r in adj[l]:
                        tick()
                        if ml.get(l)==r or r in visitR:
                            continue
                        visitR.add(r);prev[r]=l
                        if r not in mr:
                            free=r; break
                        if mr[r] not in visitL:
                            visitL.add(mr[r]);todo.append(mr[r])
                if free is None:
                    evidence=dict(matching=[[l,ml[l]] for l in sorted(ml)],cover=sorted((L-visitL)|visitR))
                    break
                r=free
                while r is not None:
                    tick();l=prev[r]; before=ml.get(l)
                    ml[l]=r;mr[r]=l
                    r=before
    except Budget:
        return dict(status="open",reason="budget",work=ticks)
    if evidence is None:
        return dict(status="open",reason="no_candidate",work=ticks)
    if not replay_cert(dict(case,mechanism=method,evidence=evidence)):
        raise ValueError("graph tactic certificate rejected")
    return dict(status="verified",method=method,certificate=evidence,work=ticks,
                scope="exact submitted finite instance")

"""Certified investigation of left saturation in a finite bipartite graph."""
from collections import deque
from dataclasses import dataclass
from itertools import combinations

from .morphe import key


class _Budget(Exception):
    pass


@dataclass
class Meter:
    limit: int
    spent: int = 0

    def tick(self):
        if self.spent >= self.limit:
            raise _Budget()
        self.spent += 1


@dataclass(frozen=True)
class Graph:
    left: tuple
    right: tuple
    adj: tuple

    @property
    def identity(self):
        return key([self.left, self.right, self.adj])


def _name(x):
    if type(x) is str and 1 <= len(x) <= 64 or type(x) is int and abs(x) < 2**31:
        return x
    raise ValueError("vertex labels must be short strings or bounded integers")


def _side(x):
    if not isinstance(x, (tuple, list)) or len(x) > 96:
        raise ValueError("vertex side")
    names = tuple(map(_name, x))
    if len(set(names)) != len(names):
        raise ValueError("duplicate vertex")
    return names


def _read(d):
    if not isinstance(d, dict) or set(d) != {"left", "right", "edges"}:
        raise ValueError("graph_spec requires exactly left, right, edges")
    left, right = _side(d["left"]), _side(d["right"])
    l, r = {u:i for i,u in enumerate(left)}, {v:j for j,v in enumerate(right)}
    if not isinstance(d["edges"], (tuple, list)) or len(d["edges"]) > 4096:
        raise ValueError("edges")
    out = [set() for _ in left]
    for pair in d["edges"]:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError("edge is a left/right pair")
        u, v = map(_name, pair)
        if u not in l or v not in r:
            raise ValueError("edge endpoints")
        out[l[u]].add(r[v])
    return Graph(left, right, tuple(tuple(sorted(a)) for a in out))


def _sub(g, xs, ys):
    mp = {v:i for i,v in enumerate(ys)}
    return Graph(tuple(g.left[x] for x in xs), tuple(g.right[y] for y in ys),
                 tuple(tuple(mp[y] for y in g.adj[x] if y in mp) for x in xs))


def _neighbors(g, xs, meter=None):
    ys = set()
    for u in xs:
        for v in g.adj[u]:
            if meter is not None: meter.tick()
            ys.add(v)
    return tuple(sorted(ys))


def _components(g, meter):
    inv = [[] for _ in g.right]
    for x,a in enumerate(g.adj):
        for y in a:
            meter.tick(); inv[y].append(x)
    seen, pieces = set(), []
    for x in range(len(g.left)):
        meter.tick()
        if x in seen: continue
        q = deque([x]); seen.add(x)
        xs, ys = {x}, set()
        while q:
            u=q.popleft()
            for v in g.adj[u]:
                meter.tick()
                if v not in ys:
                    ys.add(v)
                    for w in inv[v]:
                        meter.tick()
                        if w not in seen:
                            seen.add(w); xs.add(w); q.append(w)
        pieces.append(_sub(g, sorted(xs), sorted(ys)))
    return pieces


def _tight(g, xs):
    if not 0 < len(xs) < len(g.left):
        return None
    ys = _neighbors(g, xs)
    if len(xs) != len(ys):
        return None
    return (_sub(g,xs,ys),
            _sub(g,[i for i in range(len(g.left)) if i not in xs],
                   [j for j in range(len(g.right)) if j not in ys]))


def _hall(g, xs, ys=None):
    ys = _neighbors(g,xs) if ys is None else ys
    return {"kind":"hall","subset":[g.left[u] for u in xs],
            "neighbors":[g.right[v] for v in ys]}


def _ids(labels, raw):
    if not isinstance(raw,(tuple,list)) or len(raw)>len(labels):
        return None
    a=tuple(map(_name,raw)); ix={v:i for i,v in enumerate(labels)}
    if len(a)!=len(set(a)) or any(v not in ix for v in a):
        return None
    return tuple(sorted(ix[v] for v in a))


def _check_matching(g,m):
    if not isinstance(m,(tuple,list)) or len(m)>len(g.left):
        return None
    ls,rs={u:i for i,u in enumerate(g.left)},{v:j for j,v in enumerate(g.right)}
    seen,taken,out=set(),set(),[]
    for pair in m:
        if not isinstance(pair,(tuple,list)) or len(pair)!=2:
            return None
        u,v=map(_name,pair)
        if u in seen or v in taken or u not in ls or v not in rs or rs[v] not in g.adj[ls[u]]:
            return None
        seen.add(u);taken.add(v);out.append([u,v])
    return out


def _check_hall(g,e):
    if not isinstance(e,dict):
        return None
    xs,ys=_ids(g.left,e.get("subset")),_ids(g.right,e.get("neighbors"))
    if xs is None or ys is None or len(xs)<=len(ys) or _neighbors(g,xs)!=ys:
        return None
    return _hall(g,xs,ys)


def _replay(g,e,depth=0):
    if not isinstance(e,dict) or depth>2:
        return None
    kind=e.get("kind")
    if kind=="matching":
        m=_check_matching(g,e.get("matching"))
        return dict(status="proved",matching=m) if m is not None and len(m)==len(g.left) else None
    if kind=="hall":
        h=_check_hall(g,e)
        return dict(status="refuted",obstruction=h) if h else None
    proofs=e.get("branches")
    if not isinstance(proofs,(list,tuple)) or len(proofs)>96:
        return None
    if kind=="components":
        graphs=_components(g,Meter(50000)); prefix=()
        if len(graphs)<=1: return None
    elif kind=="tight_split":
        xs=_ids(g.left,e.get("subset"))
        graphs=_tight(g,xs) if xs is not None else None
        if graphs is None: return None
        prefix=tuple(g.left[u] for u in xs)
    else:
        return None
    if len(proofs)!=len(graphs): return None
    answers=[_replay(f,p,depth+1) if p is not None else None
             for f,p in zip(graphs,proofs,strict=True)]
    if any(p is not None and r is None for p,r in zip(proofs,answers,strict=True)):
        return None
    for i,a in enumerate(answers):
        if a is not None and a["status"]=="refuted":
            labels=list(prefix if kind=="tight_split" and i==1 else ())+a["obstruction"]["subset"]
            ids=_ids(g.left,labels)
            cert=_check_hall(g,_hall(g,ids)) if ids is not None else None
            return dict(status="refuted",obstruction=cert) if cert else None
    if all(a is not None and a["status"]=="proved" for a in answers):
        m=_check_matching(g,[e for a in answers for e in a["matching"]])
        return dict(status="proved",matching=m) if m is not None and len(m)==len(g.left) else None
    return None


def replay(spec, certificate):
    """Reconstruct the exact verdict, or None for invalid evidence."""
    try:
        g=_read(spec)
        if (not isinstance(certificate,dict) or certificate.get("schema")!=1
            or certificate.get("instance")!=g.identity):
            return None
        result=_replay(g,certificate.get("evidence"))
        if not result: return None
        dual=certificate.get("maximum")
        if dual is not None:
            if not isinstance(dual,dict) or type(dual.get("size")) is not int: return None
            m=_check_matching(g,dual.get("matching"))
            upper=len(g.left)
            if dual.get("cut") is not None:
                h=_check_hall(g,dual["cut"])
                if not h: return None
                upper-=len(h["subset"])-len(h["neighbors"])
            if m is None or len(m)!=upper or dual["size"]!=upper: return None
            result["maximum"]=upper
        return result
    except (TypeError,ValueError,IndexError,KeyError,RecursionError,_Budget):
        return None


def verify(spec,certificate):
    return replay(spec,certificate) is not None


def _hall_arm(g,w):
    try:
        for k in range(1,len(g.left)+1):
            for xs in combinations(range(len(g.left)),k):
                w.tick(); ys=_neighbors(g,xs,w)
                if len(ys)<k:
                    h=_hall(g,xs,ys)
                    return h,[],h,"deficient subset"
        return None,[],None,"no deficient subset found; no matching constructed"
    except _Budget:
        return None,[],None,"subset allowance exhausted"


def _alternating(g,w):
    m=[-1]*len(g.left); inv=[-1]*len(g.right)
    def pairs():
        return [[g.left[u],g.right[v]] for u,v in enumerate(m) if v>=0]
    try:
        while -1 in m:
            seen={u for u,v in enumerate(m) if v<0}
            q=deque(sorted(seen)); prev={}; target=-1
            while q and target<0:
                u=q.popleft();w.tick()
                for v in g.adj[u]:
                    w.tick()
                    if v in prev or v==m[u]: continue
                    prev[v]=u
                    if inv[v]<0:
                        target=v;break
                    u1=inv[v]
                    if u1 not in seen:
                        seen.add(u1);q.append(u1)
            if target<0:
                h=_hall(g,sorted(seen))
                return h,pairs(),h,"alternating region has no free exit"
            while target>=0:
                u=prev[target];old=m[u]
                m[u]=target;inv[target]=u;target=old
        return dict(kind="matching",matching=pairs()),pairs(),None,"saturating matching"
    except _Budget:
        return None,pairs(),None,"alternating allowance exhausted"


def _flow(g,w):
    # Dinic's blocking flows, independent of the alternating matching arm.
    n,k=len(g.left),len(g.right); source,sink=n+k,n+k+1
    adj=[[] for _ in range(n+k+2)]; incidence={}; flow=0
    def edge(u,v,cap):
        w.tick()
        row=[v,cap,len(adj[v])]
        adj[v].append([u,0,len(adj[u])])
        adj[u].append(row)
        return row
    def pairs():
        return [[g.left[u],g.right[v]] for (u,v),a in incidence.items() if a[1]<n+1]
    try:
        for u,ys in enumerate(g.adj):
            edge(source,u,1)
            for v in ys:
                incidence[u,v]=edge(u,n+v,n+1)
        for v in range(k): edge(n+v,sink,1)
        while flow<n:
            q=deque([source]); level={source:0}
            while q:
                u=q.popleft();w.tick()
                for v,cap,_ in adj[u]:
                    w.tick()
                    if cap and v not in level:
                        level[v]=level[u]+1;q.append(v)
            if sink not in level:
                h=_hall(g,[u for u in range(n) if u in level])
                return h,pairs(),h,"incidence-network cut"
            i=[0]*len(adj)
            def push(u,cap):
                if u==sink: return cap
                while i[u]<len(adj[u]):
                    row=adj[u][i[u]];v,c,j=row;w.tick()
                    if c and level.get(v)==level[u]+1:
                        got=push(v,min(cap,c))
                        if got:
                            row[1]-=got;adj[v][j][1]+=got
                            return got
                    i[u]+=1
                return 0
            while flow<n:
                got=push(source,n-flow)
                if not got: break
                flow+=got
        return dict(kind="matching",matching=pairs()),pairs(),None,"saturating integral flow"
    except _Budget:
        return None,pairs(),None,"flow allowance exhausted"


def _structure(g,w,lemmas):
    try:
        pieces=_components(g,w)
        if len(pieces)>1:
            e=dict(kind="components")
            lemmas.append(dict(rule="disjoint_components",sizes=[len(h.left) for h in pieces]))
        else:
            e=None
            for k in range(1,min(3,len(g.left)-1)+1):
                for xs in combinations(range(len(g.left)),k):
                    w.tick();ys=_neighbors(g,xs,w)
                    if len(ys)<k:
                        h=_hall(g,xs,ys);return h,[],h,"structural block is deficient"
                    if len(ys)==k:
                        e=dict(kind="tight_split",subset=[g.left[u] for u in xs])
                        pieces=_tight(g,xs)
                        lemmas.append(dict(rule="tight_Hall_block",subset=e["subset"],
                                           neighbors=[g.right[v] for v in ys]))
                        break
                if e is not None: break
            if e is None:
                return None,[],None,"no candidate tight block of size at most three"
        e["branches"]=[None]*len(pieces)
        pairs=[]
        for i,graph in enumerate(pieces):
            cert,m,_,_=_alternating(graph,w)
            e["branches"][i]=cert;pairs.extend(m)
            if cert is not None and _replay(graph,cert)["status"]=="refuted":
                verdict=_replay(g,e)
                if verdict and verdict["status"]=="refuted":
                    return e,pairs,verdict["obstruction"],"local deficiency lifted to original graph"
        if _replay(g,e):
            return e,pairs,None,"verified composition of the branches"
        return None,pairs,None,"checked decomposition but unresolved branch"
    except _Budget:
        return None,[],None,"structure allowance exhausted"


def investigate(spec,budget=4096):
    if type(budget) is not int or not 1<=budget<=100000:
        raise ValueError("graph investigation budget")
    g=_read(spec)
    lemmas=[];trials=[];lower=[];upper=len(g.left);cut=None;proofs=[]
    arms=(("hall_subsets",_hall_arm),("alternating",_alternating),("residual_flow",_flow),
          ("structure",lambda a,w:_structure(a,w,lemmas)))
    for i,(name,f) in enumerate(arms):
        w=Meter(budget//4+int(i<budget%4))
        e,m,h,reason=f(g,w) if w.limit or not g.left else (None,[],None,"no allocation")
        verdict=_replay(g,e)
        m=_check_matching(g,m)
        h=_check_hall(g,h) if h is not None else None
        hi=len(g.left)-(len(h["subset"])-len(h["neighbors"])) if h else len(g.left)
        if m is not None and len(m)>len(lower): lower=m
        if hi<upper: upper=hi;cut=h
        if verdict: proofs.append((w.spent,name,e,verdict))
        trials.append(dict(strategy=name,granted=w.limit,spent=w.spent,
                           status=verdict["status"] if verdict else "open",
                           lower=len(m) if m is not None else None,upper=hi,reason=reason))
    result=dict(status="open",scope="left saturation in the exact finite bipartite graph",
                strategies=trials,spent=sum(t["spent"] for t in trials),lemmas=lemmas,
                bounds=[len(lower),upper],
                reformulations=[dict(rule="Hall",goal="every left subset has at least as many neighbors"),
                                dict(rule="flow_cut",goal="integral incidence flow reaches left-side size")])
    if not proofs:
        result["remaining"]="no checked saturating matching or Hall obstruction within this allowance"
        return result
    if len({p[3]["status"] for p in proofs})!=1:
        raise ValueError("replayed proofs disagree")
    winner=min(proofs,key=lambda t:t[0])
    p=next((a for a in proofs if a[2]["kind"] in ("components","tight_split")),winner)
    cert=dict(schema=1,instance=g.identity,evidence=p[2])
    if len(lower)==upper:
        cert["maximum"]=dict(size=upper,matching=lower,cut=cut)
    v=replay(spec,cert)
    if v is None: raise AssertionError("generated certificate failed independent replay")
    result.update(status=v["status"],certificate=cert,proof_strategy=p[1],
                  least_work_completed_strategy=winner[1])
    if p[2]["kind"] in ("tight_split", "components"):
        result["reformulations"].insert(0,dict(rule=p[2]["kind"],
            goal="each induced branch saturates its own left side",
            evidence="exact split and result reconstruction replayed"))
    if "maximum" in v: result["maximum"]=v["maximum"]
    if v["status"]=="refuted":
        h=v["obstruction"]
        result["obstruction"]=dict(subset=h["subset"],neighbors=h["neighbors"],
              deficiency=len(h["subset"])-len(h["neighbors"]),
              explanation="These left vertices need distinct right neighbors, but their neighborhood is too small.")
    return result

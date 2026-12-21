"""Verified-trajectory policy/value network, advisory to the proof engine."""
from math import exp, isfinite, tanh
from random import Random

KEY = "proof_neural_v1"
_ACTIONS = ("given/refl","contradiction","choose","split","intro","not_intro",
            "forward","back","project","resolve","cases","exists_intro",
            "forall_elim","cut","focus","induction","forall_intro","exists_elim",
            "bridge","horn")
_WIDTH = 24+len(_ACTIONS)
_HIDDEN = 16
_MAX_ROWS = 12
_MAX_PEERS = 4

def _features(state):
    if not state:
        return [1., 0., 0., 1., 1., 0., 0., 0., 0., 0., 0., 0.]
    c,g=state[0]
    op=g[0] if isinstance(g,tuple) else "atom"
    direct=sum(v in a or v==("true",) or isinstance(v,tuple)
               and v[0]=="eq" and v[1]==v[2] for a,v in state)
    return [1.,min(12,len(state))/12,min(64,len(c))/64,
            direct/len(state),float(g in c),
            float(op in ("forall","exists")),float(op in ("and","or")),
            float(op in ("implies","not")),float(op in ("eq","le","lt")),
            float(any(isinstance(a,tuple) and a[0]=="implies" and a[2]==g for a in c)),
            float(any(isinstance(a,tuple) and a[0]=="forall" for a in c)),
            float(any(isinstance(a,tuple) and a[0]=="exists" for a in c))]

def state_features(state):
    return _features(state) + [0.]*(12+len(_ACTIONS))

def edge_features(before, action, after):
    a=action[0] if isinstance(action,(tuple,list)) else action
    return _features(before)+_features(after)+[float(a==x) for x in _ACTIONS]

def _sigmoid(x):
    return 1./(1.+exp(-min(32.,max(-32.,x))))

def _new():
    rng=Random("LOGOS/proof-neural/schema1")
    return dict(weights=[[rng.uniform(-.25,.25) for _ in range(_WIDTH)]
                         for _ in range(_HIDDEN)], p=[0.]*_HIDDEN,
                v=[0.]*_HIDDEN,b=0.,n_policy=0,n_value=0)

def _dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def _hidden(m,x):
    return [tanh(_dot(w,x)) for w in m["weights"]]

def logits(model,before,candidates):
    """Policy logits over legal inference edges, or neutral scores when off."""
    if not model or not model.get("n_policy"):
        return [0.]*len(candidates)
    temper=model["n_policy"]/(model["n_policy"]+8.)
    return [temper*_dot(model["p"], _hidden(model,edge_features(before,a,nxt)))
            for a,nxt in candidates]

def policy(model,before,candidates):
    xs=logits(model,before,candidates)
    if not xs:
        return []
    high=max(xs)
    mass=[exp(max(-32.,x-high)) for x in xs]
    z=sum(mass)
    # Retain support for every offered legal action, independent of model.
    return [.96*w/z+.04/len(xs) for w in mass]

def value(model,state):
    """Estimated discount along a verified suffix; not provability."""
    if not state:
        return 1.
    if not model or not model.get("n_value"):
        return .5
    return _sigmoid(model["b"]+_dot(model["v"],_hidden(model,state_features(state))))

def _row(before, action, after, peers, discount):
    pos=edge_features(before,action,after)
    options=[]
    for a,t in peers:
        if t==after:
            continue
        rival=edge_features(before,a,t)
        if rival!=pos and rival not in options:
            options.append(rival)
        if len(options)>=_MAX_PEERS:
            break
    return dict(schema=1, chosen=pos, peers=options,
                state=state_features(before), target=discount)

def _plain(s,path,take):
    from .search import _domain,decode,moves
    n=len(path)
    indices={j*(n-1)//max(1,take-1) for j in range(take)}
    here=((s.gamma,s.G[0]),)
    for i,(a,destination) in enumerate(path):
        nxt=decode(destination)
        if i in indices:
            yield _row(here,a,nxt,moves(here,_domain(s)),.92**(n-i))
        here=nxt

def collect(s,r):
    """A complete replay is mandatory. Rival edges are rankings, not refutations."""
    from .search import check
    if not check(s,r):
        return []
    if "mixed" in r:
        from .mixed_search import _ordinary,_replace,replay
        n=len(r["mixed"])
        indices={j*(n-1)//11 for j in range(_MAX_ROWS)}
        rows=[]
        for i,(active,focus,label,after) in enumerate(replay(s,r["mixed"])):
            if i not in indices:
                continue
            frame=active[focus]
            focused=(frame,)+active[:focus]+active[focus+1:]
            cur=tuple((f[1],f[2]) for f in focused)
            nxt=tuple((f[1],f[2]) for f in after)
            peers=((a[1],tuple((f[1],f[2]) for f in _replace(active,focus,children)))
                   for a,children in _ordinary(frame))
            a=label[1] if label[0]=="step" else label[0]
            rows.append(_row(cur,a,nxt,peers,.92**(n-i)))
        return rows
    if "induction" in r:
        from .search_routes import induction_goals
        return [row for goal,path in zip(induction_goals(s),r["induction"],strict=True)
                for row in _plain(goal,path,_MAX_ROWS//2)]
    return list(_plain(s,r["path"],_MAX_ROWS))

def _valid_vector(a):
    return isinstance(a,(tuple,list)) and len(a)==_WIDTH and all(
        type(v) in (int,float) and isfinite(v) and 0<=v<=1 for v in a)

def observe(model,event):
    rows=event.get("proof_neural_rows",())
    if not rows or (event.get("status"),event.get("validity"),event.get("reward"))!=("proved","E4",1):
        return
    if not isinstance(rows,(tuple,list)) or len(rows)>_MAX_ROWS:
        raise ValueError("proof-neural row cap")
    for r in rows:
        if (not isinstance(r,dict) or r.get("schema")!=1
            or not _valid_vector(r.get("state")) or not _valid_vector(r.get("chosen"))
            or not isinstance(r.get("peers"),(tuple,list)) or len(r["peers"])>_MAX_PEERS
            or not all(_valid_vector(x) for x in r["peers"])
            or type(r.get("target")) not in (int,float) or not 0<r["target"]<=1):
            raise ValueError("invalid proof-neural training row")
    if KEY not in model:
        model[KEY]=_new()
    m=model[KEY]
    for r in rows:
        x,y=r["state"],r["target"]
        h=_hidden(m,x)
        pred=_sigmoid(m["b"]+_dot(m["v"],h))
        g=.08*(y-pred)/(1+m["n_value"]/64.)**.5
        for j,z in enumerate(h):
            q=g*m["v"][j]*(1-z*z)
            for i,v in enumerate(x):
                m["weights"][j][i]+=q*v
            m["v"][j]+=g*z
        m["b"]+=g
        m["n_value"]+=1
        x=r["chosen"]
        for rival in r["peers"]:
            a,b=_hidden(m,x),_hidden(m,rival)
            diff=[z-w for z,w in zip(a,b,strict=True)]
            g=.07*(1.-_sigmoid(_dot(m["p"],diff)))/(1+m["n_policy"]/128.)**.5
            for j,(z,w) in enumerate(zip(a,b,strict=True)):
                q=g*m["p"][j]
                for k in range(_WIDTH):
                    m["weights"][j][k]+=q*((1-z*z)*x[k]-(1-w*w)*rival[k])
                m["p"][j]+=g*diff[j]
            m["n_policy"]+=1

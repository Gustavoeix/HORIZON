"""PAIDEIA structural outcome model. Advisory only; no proof rule uses its scores."""
from collections import Counter
from functools import lru_cache
from hashlib import blake2s
from math import exp, log1p, sqrt, tanh, isfinite
from random import Random

KEY = "structural_policy_v1"
WIDTH, HIDDEN = 96, 16

@lru_cache(maxsize=2048)
def _slot(k):
    b = blake2s(k.encode(), digest_size=4).digest()
    return int.from_bytes(b, "big") % (WIDTH - 6)

def describe(s, d):
    """Renaming-invariant role, shape, equality and scope features; no target label."""
    counts = Counter()
    sorts = d.get("objects", {})
    signature = d.get("signature", {})
    def add(label):
        counts[_slot(label)] += 1
    def sort_class(v):
        return v if v in ("Z", "Q", "R", "Bool", "N") else "nominal"
    def walk(t, role, parent, env=(), depth=0):
        if isinstance(t, tuple):
            op = "uninterpreted" if t[0] in signature else t[0]
            kind = op
        elif isinstance(t, str):
            local = next(((i, v) for i, (n,v) in enumerate(env) if n == t), None)
            kind = ("bound:" + sort_class(local[1]) + ":" + str(min(local[0],3)) if local
                    else "var:" + sort_class(sorts.get(t)))
        else:
            kind = "zero" if t == 0 else "unit" if abs(t) == 1 else "integer"
        add(role + "|" + parent + ">" + kind)
        add(role + "|" + str(min(depth, 4)) + ":" + kind)
        if isinstance(t, tuple):
            if t[0] in ("forall","exists"):
                add(role+"|binder:"+sort_class(t[2]))
                walk(t[3],role,kind,((t[1],t[2]),)+env,depth+1)
            else:
                if len(t)==3 and t[1]==t[2]:
                    add(role+"|diagonal:"+kind)
                for a in t[1:]:
                    walk(a,role,kind,env,depth+1)
    for t in s.G:
        walk(t, "goal", "root")
        if t in s.gamma:
            add("goal-is-premise")
    for t in s.gamma:
        walk(t,"premise","root")
    for field in ("graph", "maps", "examples", "samples", "goal"):
        if field in d:
            add("request:"+field)
    for action in s.H[-3:]:
        add("recent:"+action)
    x = [0.] * WIDTH
    goal=s.G[0]
    if isinstance(goal, tuple) and len(goal)==3 and goal[0] in ('eq','le','lt'):
        x[-6 if goal[1]==goal[2] else -5]=2.
    x[-4]=float(goal in s.gamma)
    x[-3]=float(any(isinstance(h, tuple) and len(h)==3 and h[0]=='implies' and h[2]==goal for h in s.gamma))
    x[-2]=float(isinstance(goal, tuple) and goal[0] in ('forall','exists'))
    x[-1] = 1.
    for i, n in counts.items():
        x[i] = min(2., log1p(n))
    return x

def _new():
    rng=Random(73919)
    return {"rows":[[rng.uniform(-.12,.12) for _ in range(WIDTH)] for _ in range(HIDDEN)],
            "heads":{}, "n":0}

def _forward(model, a, x):
    h=[tanh(sum(w*z for w,z in zip(row,x,strict=True))) for row in model["rows"]]
    head=model["heads"][a]
    q=head["b"] + sum(w*z for w,z in zip(head["w"],h,strict=True))
    return h, 1./(1.+exp(-max(-24.,min(24.,q))))

def prior(policy, action, x, fallback):
    """Prediction is pure; unseen operators use the unchanged legacy prior."""
    model=policy.get(KEY)
    if not model or action not in model["heads"]:
        return fallback
    h,p=_forward(model,action,x)
    n=model["heads"][action]["n"]
    return (n*p+4.*fallback)/(n+4.)

def observe(policy, event):
    """Internal worker events only. No unattempted action is labeled a failure.
    A scoped miss is a routing label, not a refutation of the conjecture."""
    if event.get("structural_version") != 1:
        return
    status, level=event["status"],event["validity"]
    if status in ("proved","refuted","maximum","identity") and level in ("E2","E4") and event.get("reward")==1:
        y=1.
    elif status=="open" and event.get("bounded_miss") is True and event.get("reward")==0:
        y=0.
    else:
        return
    x=event["structural_encoding"]
    if len(x)!=WIDTH or not all(type(v) in (float,int) and isfinite(v) and 0<=v<=2 for v in x):
        raise ValueError("invalid structural policy event")
    if KEY not in policy:
        policy[KEY]=_new()
    model=policy[KEY]; a=event["action"]
    if a not in model["heads"]:
        rng=Random("frontier:action:"+a)
        model["heads"][a]={"w":[rng.uniform(-.10,.10) for _ in range(HIDDEN)],"b":0.,"n":0}
    head=model["heads"][a]
    h,p=_forward(model,a,x)
    step=.12*(y-p)/sqrt(1.+head["n"]/64.)
    scale=max(1.,sum(z*z for z in x))
    for j,z in enumerate(h):
        grad=step * head["w"][j]*(1.-z*z)/scale
        for i,v in enumerate(x):
            model["rows"][j][i]+=grad*v
        head["w"][j]+=step*z
    head["b"]+=step
    head["n"]+=1; model["n"]+=1

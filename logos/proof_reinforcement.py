"""Bounded policy learning by interaction with a verified Boolean proof environment.

Reward is an axiom-free replayed closure, not a prediction. An unfinished
trajectory is not a refutation, and cannot enter the knowledge store.
"""
from dataclasses import replace
from math import isfinite
from random import Random
from .morphe import key, read, wire
from .search import check, explore, moves

VERSION="proof-q-v1"
CAP=4096
OPS={"not","and","or","implies","eq","true","false"}


def _n(n,a,b,label):
    if type(n) is not int or not a<=n<=b:
        raise ValueError(label)
    return n


def _record(row):
    if not isinstance(row,dict) or set(row)-{"family","objects","goal","context"}:
        raise ValueError("Boolean task only")
    if not isinstance(row.get("family"),str) or not row["family"] or len(row["family"])>80:
        raise ValueError("labeled family required")
    env=row.get("objects",{})
    if not isinstance(env,dict) or len(env)>8 or any(x!="Bool" for x in env.values()):
        raise ValueError("at most eight Boolean atoms")
    if len(wire(row))>8000:
        raise ValueError("bounded task")
    s=read(row)
    if len(s.gamma)>12:
        raise ValueError("context size")
    names={}
    def shape(t):
        if isinstance(t,str):
            return names.setdefault(t,len(names))
        if not isinstance(t,tuple) or t[0] not in OPS:
            raise ValueError("Boolean fragment")
        return [t[0],*(shape(q) for q in t[1:])]
    fingerprint=key([shape(s.G[0]),[shape(x) for x in s.gamma]])
    return s,fingerprint


def _features(state, why, target):
    c,g=state[0]
    h,target_goal=target[0] if target else ((),None)
    op=lambda x:x[0] if isinstance(x,tuple) else "atom"
    role=lambda x:x[0] if isinstance(x,(tuple,list)) else x
    return key([min(len(state),4),min(len(target),4),op(g),op(target_goal),
                g in c,target_goal in h,role(why),min(len(h),8),bool(target)])


def _episode(s,q,steps,rng=None,*,intermediate=False,explore_rate=5):
    current=((s.gamma,s.G[0]),)
    path=[]; record=[]; visited={key(current)}; credited=set()
    for _ in range(steps):
        outgoing=[(why,nxt,_features(current,why,nxt)) for why,nxt in moves(current)
                   if key(nxt) not in visited]
        if not outgoing:
            break
        if rng is not None and rng.randrange(explore_rate)==0:
            a,nxt,tag=rng.choice(outgoing)
        else:
            a,nxt,tag=max(outgoing,key=lambda x:q.get(x[2],0.0))
        credit=0
        if intermediate and a in ("given/refl","contradiction") and len(nxt)<len(current):
            c,g=current[0]; lid=key([c,g])
            if lid not in credited:
                # A locally closed leaf has a complete one-step proof of its
                # own sequent. It is not a proof of the parent trajectory.
                local=replace(s,gamma=c,G=(g,))
                if not check(local,{"path":[(a,())]}):
                    raise ValueError("unverified intermediate reward")
                credited.add(lid); credit=1
        record.append((tag,credit) if intermediate else tag)
        path.append((a,nxt))
        current=nxt
        if not current:
            cert={"path":path}
            if not check(s,cert):
                raise ValueError("proof environment and verifier disagreed")
            return record,cert
        visited.add(key(current))
    return record,None


def train(cases,epochs=16,horizon=16,seed=73919,credit="terminal"):
    if credit not in ("terminal","verified-intermediate"):
        raise ValueError("credit profile")
    intermediate=credit=="verified-intermediate"
    _n(epochs,1,32,"epochs");_n(horizon,1,96 if intermediate else 32,"horizon");_n(seed,0,2**31-1,"seed")
    if type(cases) is not list or not 1<=len(cases)<=16:
        raise ValueError("training corpus size")
    records=[_record(x) for x in cases]
    seen={t for s,t in records}
    if len(seen)!=len(cases):
        raise ValueError("duplicate or renamed training state")
    rng=Random(seed); q={}; closed=work=verified_leaves=0
    seen_episodes=0
    for _ in range(epochs):
        order=list(range(len(cases))); rng.shuffle(order)
        for i in order:
            denominator=5 if not intermediate else (3 if closed*2<seen_episodes else 8)
            route,c=_episode(records[i][0],q,horizon,rng,intermediate=intermediate,explore_rate=denominator)
            closed+=int(c is not None);work+=len(route);seen_episodes+=1
            value=1.0 if c else 0.
            # An open trajectory never gets a theorem label.
            for entry in reversed(route):
                x,leaf=entry if intermediate else (entry,0)
                verified_leaves+=leaf
                value=round(0.96*value-0.02+0.05*leaf,12)
                value=max(-2.,min(2.,value))
                if x in q or len(q)<CAP:
                    v=q.get(x,0.)
                    q[x]=round(v+0.22*(value-v),12)
    return {"status":"trained","algorithm":"discounted Monte Carlo policy improvement",
            "policy":{"version":VERSION,"values":q,"families":sorted({r["family"] for r in cases}),
                      "states":sorted(seen),"seed":seed},
            "episodes":epochs*len(cases),"replayed_proofs":closed,"selected_edges":work,
            "credit_profile":credit,"verified_local_closures":verified_leaves}


def evaluate(cases,policy,horizon=16):
    _n(horizon,1,96,"horizon")
    if type(cases) is not list or not 1<=len(cases)<=24 or not isinstance(policy,dict):
        raise ValueError("test matrix")
    q = policy.get("values")
    if (policy.get("version")!=VERSION or not isinstance(q,dict) or len(q)>CAP
            or any(type(k) is not str or len(k)!=64 or type(v) not in (float,int)
                   or not isfinite(v) or not -2<=v<=2 for k,v in q.items())
            or type(policy.get("families")) is not list or type(policy.get("states")) is not list):
        raise ValueError("policy schema")
    rows=[];seen=set(policy["states"])
    before=key(policy)
    for row in cases:
        s,h=_record(row)
        if row["family"] in policy["families"] or h in seen:
            raise ValueError("training/evaluation overlap")
        seen.add(h)
        result={"family":row["family"],"case":h}
        for name,rank in (("fixed",{}),("learned",q)):
            p,c=_episode(s,rank,horizon)
            result[name]={"status":"proved" if c else "open","selected_edges":len(p)}
            if c:
                result[name]["certificate"]=c
        baseline=explore(s,{"algorithm":"astar"},horizon)
        result["astar_reference"]={"status":"proved" if check(s,baseline) else "open",
                                   "expansions":baseline.get("spent",0)}
        rows.append(result)
    assert before==key(policy)
    return {"status":"evaluated","frozen":before,"rows":rows,"horizon":horizon,
            "scope":"bounded Boolean proof trajectories; no claim about the host"}

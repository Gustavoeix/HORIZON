"""Backward typed proof dependency planning with bounded adaptive replay.

The plan graph is advisory. Its root is only certified by the ordinary search
certificate; the planner cannot certify a parent by counting closed leaves.
"""
from tempfile import TemporaryDirectory

from logos.morphe import alpha, key, read, wire
from .knowledge_graph import weaken
from .research import _budget, _cert, _verify


def build(request,cap=64):
    s=read(request)
    nodes={}
    active=set()
    def rec(ctx,g):
        identity=key([s.O,[alpha(h) for h in ctx],alpha(g)])
        if identity in nodes:return identity
        if len(nodes)>=cap:return None
        if identity in active:return None
        active.add(identity)
        row=dict(goal=g,context=ctx,rule="obligation",requires=[])
        nodes[identity]=row
        if any(alpha(x)==alpha(g) for x in ctx) or g==("true",):
            row["rule"]="hypothesis_or_true"
        elif isinstance(g,tuple) and g[0] in ("and","implies","not"):
            kind=g[0]
            row["rule"]=kind
            pairs=[(ctx,g[1]),(ctx,g[2])] if kind=="and" else ([(ctx+(g[1],),g[2])]
                 if kind=="implies" else [(ctx+(g[1],),("false",))])
            ids=[rec(h,t) for h,t in pairs]
            if None in ids:
                row["rule"]="obligation"
            else:
                row["requires"]=list(dict.fromkeys(ids))
        active.remove(identity)
        return identity
    root=rec(s.gamma,s.G[0])
    # Discard any detached suffix created before a cap was hit.
    reach=set();todo=[root]
    while todo:
        k=todo.pop()
        if k not in reach:
            reach.add(k);todo+=nodes[k]["requires"]
    nodes={k:v for k,v in nodes.items() if k in reach}
    return root,nodes


def plan(d,root,invoke):
    if set(d)-{"request","budget","nodes","execute","evaluation"} or len(wire(d))>120000:
        raise ValueError("proof planning fields")
    req=d["request"]
    if type(req) is not dict or set(req)-{"objects","signature","domains","context","goal"}:
        raise ValueError("exactly one MIR proof request")
    cap=d.get("nodes",64)
    if type(cap) is not int or not 1<=cap<=128:
        raise ValueError("planning node cap")
    rid,nodes=build(req,cap)
    result=dict(status="plan",root=rid,nodes=nodes,certificate_authority=False)
    if not d.get("execute"):
        return result
    b=_budget(d)
    frontier=[(k,r) for k,r in nodes.items() if r["rule"]=="obligation"]
    frontier.sort(key=lambda x:(len(wire(x[1]["goal"])),len(x[1]["context"]),x[0]))
    # Reserve three quarters for the actual root search; evidence that helps
    # one leaf is never used as a new hypothesis at the root.
    work=0; checked=[]
    with TemporaryDirectory() as tmp:
        for h,row in frontier:
            grant=min(12,b//4-work)
            if grant<=0:break
            statement=dict(req,context=row["context"],goal=row["goal"])
            if not d.get("evaluation"):
                r=weaken(dict(request=statement,budget=grant),root,invoke)
                if r["status"]=="proved":
                    checked.append(dict(node=h,status="proved",source="knowledge",proof=r["proof"]))
                    continue
            v=invoke("SEARCH",dict(statement,full=True,budget=grant,evaluation=True,
                                   unlearned=True,refresh=True),tmp)
            work+=sum(e["cost"] for e in v.get("events",[]))
            concluded=any(_verify(invoke,statement,c,grant)["status"]=="proved" for c in _cert(v))
            checked.append(dict(node=h,status="proved" if concluded else "open", source="local search"))
        v=invoke("SEARCH",dict(req,algorithm="mixed",full=True,budget=b-work,
                               evaluation=True,unlearned=True,refresh=True),tmp)
        work+=sum(e["cost"] for e in v.get("events",[]))
        cert=next((c for c in _cert(v) if _verify(invoke,req,c,b)["status"]=="proved"),None)
    return dict(result,status="proved" if cert else "open",checked_subgoals=checked,
                search_work=work,certificate=cert,certificate_authority=bool(cert))

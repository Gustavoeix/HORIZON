"""Typed lemma generation with independent replay before reusable storage."""
from tempfile import TemporaryDirectory
from logos.morphe import alpha, key, read, wire
from .knowledge_graph import store
from .research import _cert, _verify

MIR=frozenset(("objects","signature","domains","context","goal"))


def discover(d,root,invoke):
    if set(d)-{"request","budget","max_candidates","store_verified","provenance","evaluation"}:
        raise ValueError("unexpected lemma option")
    if type(d["request"]) is not dict or set(d["request"])-MIR:
        raise ValueError("lemma discovery accepts one typed MIR sequent")
    go=d["request"]; s=read(go)
    budget=d.get("budget",96); cap=d.get("max_candidates",12)
    if (type(budget) is not int or not 1<=budget<=1024 or type(cap) is not int
            or not 1<=cap<=24 or len(wire(go))>20000 or len(s.gamma)>40):
        raise ValueError("lemma search cap")
    remember=d.get("store_verified",False)
    if type(remember) is not bool or remember and (d.get("evaluation") or "provenance" not in d):
        raise PermissionError("knowledge writes need explicit provenance outside evaluation")
    prior={key(alpha(t)) for t in (*s.gamma,*s.G)}
    suggestions={}
    arrows={}
    for p in s.gamma:
        if isinstance(p,tuple) and len(p)==3 and p[0]=="implies":
            arrows.setdefault(key(alpha(p[1])),[]).append(p)
    ranked=[]
    for p in s.gamma:
        if isinstance(p,tuple) and len(p)==3:
            tag,a,b=p
            if tag=="and":
                ranked.extend((x,"premise projection",2) for x in (a,b))
            if tag=="implies":
                if key(alpha(a)) in prior and key(alpha(a))!=key(alpha(s.G[0])):
                    ranked.append((b,"implication elimination",1))
                for q in arrows.get(key(alpha(b)),[])[:12]:
                    ranked.append((("implies",a,q[2]),"compose implications",0))
    for t,idea,rank in sorted(ranked,key=lambda x:(x[2],len(wire(x[0])),key(x[0]))):
        h=key(alpha(t))
        if h not in prior:
            suggestions.setdefault(h,(t,idea))
        if len(suggestions)>=cap:
            break
    work=0; rows=[]
    with TemporaryDirectory() as tmp:
        for t,idea in suggestions.values():
            grant=min(32,budget-work)
            if grant<=0:
                break
            request=dict(go,goal=t)
            r=invoke("SEARCH",dict(request,full=True,evaluation=True,unlearned=True,
                          refresh=True,budget=grant),tmp)
            work+=sum(e.get("cost",0) for e in r.get("events",[]))
            row=dict(goal=t,idea=idea,status="candidate")
            for cert in _cert(r):
                if r["status"]=="proved" and _verify(invoke,request,cert,grant)["status"]=="proved":
                    row.update(status="proved",certificate=cert)
                    if remember:
                        receipt=store(dict(budget=grant,record=dict(kind="theorem",title="Generated intermediate lemma",
                            statement=request,certificate=cert,provenance=d["provenance"],tags=["lemma-discovery"])),root,invoke)
                        row["knowledge_id"]=receipt["id"]
                    break
            rows.append(row)
    return dict(status="searched",solutions=rows,search_work=work,
                original_goal_still_requires_proof=True)

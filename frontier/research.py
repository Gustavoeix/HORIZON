"""Typed proof planning, verified episodic reuse, and reviewable strategy changes.

No branch checks itself by voting. No procedure may alter the verifier or
promote a conjecture. Use a distinct root and no memory during evaluation.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from logos.core import parse
from logos.morphe import key, wire, alpha
from .memory import connect

INPUT = ("objects", "signature", "domains", "context", "goal", "maps", "graph", "samples", "examples")
ACCEPT = frozenset(("proved", "refuted", "maximum", "identity"))
RULES = ("search", "egraph", "deduce", "congruence", "finite", "modular", "ideal", "refute", "invariant", "graph", "scipy_graph", "sat", "specialize", "reverse")


def _request(d):
    x = {k:d[k] for k in INPUT if k in d}
    parse(x)
    return x


def _budget(d, default=128):
    n=d.get("budget",default)
    if type(n) is not int or not 1<=n<=4096:
        raise ValueError("research budget must be an integer in 1..4096")
    return n


def _cert(run):
    return [x for x in run.get("attempts",[]) if x.get("action") in RULES]


def _verify(invoke, request, evidence, budget):
    with TemporaryDirectory() as tmp:
        try:
            return invoke("VERIFY", dict(request, certificate=evidence,
                                          budget=budget, evaluation=True, refresh=True,
                                          operators=[evidence["action"]]), tmp)
        except (ValueError, KeyError, TypeError):
            return {"status":"rejected"}


def plan(d):
    request=_request(d)
    s=parse(request)
    if "goal" not in request:
        op=next(k for k in ("maps","graph","samples","examples") if k in request)
        return {"status":"proposal","method":op,"obligations":[],"scope":"declared instance"}
    premise_keys={key(alpha(p)) for p in s.gamma}
    todo=[(s.gamma,s.G[0])]
    leaves=[]
    expansions=0
    while todo and expansions<64:
        ctx,g=todo.pop()
        expansions+=1
        if key(alpha(g)) in premise_keys or g in ctx or g == ("true",):
            continue
        if isinstance(g,tuple) and g[0]=="and":
            todo.extend([(ctx,g[2]),(ctx,g[1])])
        elif isinstance(g,tuple) and g[0]=="implies":
            todo.append((ctx+(g[1],),g[2]))
        elif isinstance(g,tuple) and g[0]=="not":
            todo.append((ctx+(g[1],),("false",)))
        else:
            leaves.append({"context":ctx,"goal":g})
    # Keep the actual scope of every leaf, including its introduced premises.
    leaves.extend({"context":ctx,"goal":g} for ctx,g in todo)
    uniq={key(row):row for row in leaves}
    return dict(status="proposal", method="logical decomposition", obligations=list(uniq.values()),
                expanded=expansions, state=s.id,
                note="A plan does not discharge the original goal.")


def _shape(certificate):
    r=certificate.get("evidence",{})
    if isinstance(r.get("path"),list):
        return len(r["path"])
    if isinstance(r.get("nodes"),dict):
        return len(r["nodes"])
    return None


def compress(d, invoke):
    request=_request(d)
    budget=_budget(d)
    old=d["certificate"]
    baseline=_verify(invoke,request,old,budget)
    if baseline["status"] != "proved":
        return dict(status="rejected", reason="input is not a verified proof")
    if "goal" not in request:
        return dict(status="unchanged",certificate=old,reason="proof-search compression requires a goal")
    with TemporaryDirectory() as tmp:
        found=invoke("SEARCH",dict(request,budget=budget,algorithm="astar",
                    full=True,evaluation=True,refresh=True),tmp)
    new=next(iter(_cert(found)),None)
    if (found.get("status")=="proved" and new and
        _verify(invoke,request,new,budget)["status"]=="proved"):
        a,b=_shape(old),_shape(new)
        if (a is not None and b is not None and old.get("action")==new.get("action") and b<a):
            return dict(status="compressed",certificate=new,old_steps=a,new_steps=b)
        if len(wire(new)) < len(wire(old)):
            return dict(status="compressed",certificate=new,old_bytes=len(wire(old)),new_bytes=len(wire(new)))
    return dict(status="unchanged",certificate=old,reason="no smaller verified encoding discovered")


def fragments(cmd,d,root,invoke):
    if d.get("evaluation") or "memory" in d.get("ablate",[]):
        return dict(status="disabled",reason="research memory disabled in evaluation")
    request=_request(d)
    tag=key(request)
    budget=_budget(d,512)
    root=Path(root)/"fragments-v1"
    if cmd=="MEMORIZE":
        cert=d["certificate"]
        verdict=_verify(invoke,request,cert,budget)["status"]
        if verdict not in ACCEPT:
            return dict(status="rejected",reason="local replay did not establish result")
        data=dict(request=request,certificate=cert,status=verdict)
        with connect(root) as db:
            old=db.get("state:"+tag)
            if old and old["status"]!=verdict:
                return dict(status="conflict",reason="incompatible verified verdicts; manual triage")
            if not old or len(wire(cert))<len(wire(old["certificate"])):
                db.set("state:"+tag,data)
                h=db.put(data)
                state=parse(request)
                for kind,term in [("fragment-goal",state.G[0]),
                                   *(("fragment-premise",p) for p in state.gamma)]:
                    db.db.execute("insert or ignore into idx values(?,?,?)",
                                  (kind,key([state.O,alpha(term)]),h))
            else:
                data=old
        return dict(status="stored",verdict=verdict,fragment=key(data))
    with connect(root) as db:
        data=db.get("state:"+tag)
    if not data:
        return dict(status="miss")
    if key(data["request"])!=tag or _verify(invoke,request,data["certificate"],budget)["status"]!=data["status"]:
        return dict(status="rejected",reason="cached preconditions or replay changed")
    return dict(status=data["status"],certificate=data["certificate"],fragment=key(data),
                cache_hit=True,training=False)


def review(run):
    rows=run.get("events", [])
    routes={}
    for e in rows:
        if not isinstance(e.get("action"),str):
            continue
        identity=key([e["action"],e.get("before"),e.get("obligations"),e.get("blocked")])
        r=routes.setdefault(identity,{"action":e["action"],"attempts":0,"certified":0,"work":0})
        r["attempts"]+=1
        r["certified"]+=int(e.get("reward")==1 and e.get("status") in ACCEPT and e.get("validity") in ("E2","E4"))
        cost=e.get("cost",0)
        if type(cost) is int and cost>=0:r["work"]+=cost
    warnings=[r for r in routes.values() if r["attempts"]>=2 and not r["certified"]]
    return dict(status="review",routes=list(routes.values()),stagnation=bool(warnings),
                avoid=warnings, changes_require_review=True,
                reason="Repeated blocked routes are candidates for rerouting, not refutations.")


def cycle(d,root,invoke):
    request=_request(d)
    budget=_budget(d)
    name=d.get("mission","default")
    if not isinstance(name,str) or not name or len(name)>128:
        raise ValueError("mission")
    result={"plan":plan(request),"status":"open"}
    if d.get("host_ready") is True and d.get("estimated_local_work",0)>budget:
        return dict(result,status="bypass",reason="declared local effort exceeds the budget")
    if d.get("reuse") is True and not d.get("evaluation"):
        mem=fragments("RECALL",dict(request,budget=budget),root,invoke)
        if mem["status"] in ACCEPT:
            return dict(result,**mem)
    opts={k:d[k] for k in ("operators","algorithm","seconds","evaluation","ablate","unlearned") if k in d}
    out=invoke("DISCOVER",dict(request,**opts,budget=budget,mission=name,full=True),root)
    result.update(status=out["status"],checkpoint=out.get("checkpoint"),review=review(out))
    for cert in _cert(out):
        verdict=_verify(invoke,request,cert,budget)["status"]
        if verdict in ACCEPT and verdict==out["status"]:
            result.update(certificate=cert,verification="replayed")
            return result
    if out["status"] in ACCEPT:
        result.update(status="open",reason="no local replay available for this claim")
    return result


def distill(d, invoke):
    """Make a smaller premise set only by constructing and replaying new proofs."""
    request = _request(d)
    maximum = _budget(d)
    if "goal" not in request:
        raise ValueError("distillation expects a typed goal")
    old = d["certificate"]
    if _verify(invoke, request, old, maximum)["status"] != "proved":
        return dict(status="rejected", reason="original proof did not replay")
    context = list(request.get("context", []))
    keep = context.copy()
    cert = old
    spent = 0
    usable = min(maximum, 4096)
    cap = min(8, len(context))
    try:
        with TemporaryDirectory() as tmp:
            for j in range(cap-1,-1,-1):
                grant = min(usable-spent,max(1,maximum//max(1,cap)))
                if grant <= 0:
                    break
                candidate=keep[:j]+keep[j+1:]
                state=dict(request,context=candidate)
                trial=invoke("SEARCH",dict(state,budget=grant,algorithm="astar",
                    evaluation=True,full=True,refresh=True),tmp)
                rows=trial.get("events",[])
                n=sum(r["cost"] for r in rows)
                if not 0<=n<=grant:
                    raise ValueError("invalid work receipt")
                spent+=n
                new=next(iter(_cert(trial)),None)
                if (trial["status"]=="proved" and new and
                    _verify(invoke,state,new,grant)["status"]=="proved"):
                    keep,cert=candidate,new
    except TimeoutError:
        pass
    return dict(status="proved", context=keep, removed=len(context)-len(keep),
                certificate=cert, search_work=spent, search_budget=maximum,
                scope="same goal, fixed declarations and the returned subset of premises")


def conjectures(d, invoke):
    """Rank candidate conclusions from a bounded set of typed terms; no theorem inflation."""
    request = _request(d)
    if "goal" not in request:
        raise ValueError("use a typed anchor goal")
    cap = _budget(d)
    proposed = d.get("candidates", [])
    if not isinstance(proposed,list) or len(proposed)>12:
        raise ValueError("candidate count")
    s=parse(request)
    goals=[request["goal"]]
    if isinstance(s.G[0],tuple) and s.G[0][0] in ("and","implies"):
        goals.extend(s.G[0][1:])
    goals.extend(proposed)
    typed={}
    for g in goals:
        sub=dict(request,goal=g)
        try:
            t=parse(sub)
        except (ValueError,KeyError,TypeError):
            continue
        typed.setdefault(key(alpha(t.G[0])),sub)
    outcomes=[]
    used=0
    with TemporaryDirectory() as tmp:
        for sub in typed.values():
            grant=min(cap-used,max(1, cap//len(typed)))
            if grant<=0:
                break
            out=invoke("DISCOVER",dict(sub,budget=grant,operators=["finite","search"],
                                       evaluation=True,full=True,refresh=True),tmp)
            used+=sum(r["cost"] for r in out.get("events",[]))
            item={"goal":sub["goal"],"status":"candidate"}
            if out["status"] in ("proved","refuted"):
                for c in _cert(out):
                    if _verify(invoke,sub,c,grant)["status"]==out["status"]:
                        item.update(status=out["status"],certificate=c)
                        break
            outcomes.append(item)
    return dict(status="research",outcomes=outcomes,search_work=used,
                scope="supplied declarations and premises",note="Unclosed propositions remain candidates.")


def compare_strategies(d, invoke):
    """Paired local evaluation; proposals are never automatically promoted."""
    from .kriterion import freeze
    from logos.procedure import strategy

    cases = d["cases"]
    if not isinstance(cases,list) or len(cases)>12:
        raise ValueError("at most 12 held-out cases")
    protocol = freeze(cases,d.get("training_families",[]))
    cap=_budget(d)
    runs=[]
    for idx,case in enumerate(cases):
        req=_request(case)
        if "goal" not in req:
            raise ValueError("strategy trial expects typed goals")
        row={"case":key(req),"family":case["family"]}
        labels=("baseline","candidate") if idx%2==0 else ("candidate","baseline")
        for label in labels:
            raw=d[label]
            ops=strategy(raw,req)
            if not ops:
                raise ValueError("empty plan")
            with TemporaryDirectory() as tmp:
                got=invoke("DISCOVER",dict(req,budget=cap,strategy=raw,operators=ops,
                            full=True,evaluation=True,unlearned=True,refresh=True),tmp)
            verdict="open"
            for evidence in _cert(got):
                tag=_verify(invoke,req,evidence,cap)["status"]
                if tag in ACCEPT and tag==got["status"]:
                    verdict=tag
                    break
            row[label]=dict(status=verdict,work=sum(e["cost"] for e in got.get("events",[])))
        runs.append(row)
    nonregress=all(r["candidate"]["status"]==r["baseline"]["status"] or
                   r["baseline"]["status"]=="open" for r in runs)
    useful=any(r["candidate"]["status"] in ACCEPT and (
        r["baseline"]["status"]=="open" or
        r["candidate"]["status"]==r["baseline"]["status"] and
        r["candidate"]["work"]<r["baseline"]["work"]) for r in runs)
    return dict(status="candidate" if useful and nonregress else "not_promoted",
                rows=runs,protocol=protocol,proposal=key(d["candidate"]),
                budget_per_arm=cap,mandatory_approval=True,no_source_changes=True)



def knowledge(d, root):
    """Query verified dependency records with exact declaration scope."""
    if d.get("evaluation") or "memory" in d.get("ablate",[]):
        return dict(status="disabled")
    scope = _request(d)
    if "goal" not in scope:
        raise ValueError("knowledge lookup requires a typed goal")
    state=parse(scope)
    symbol=key([state.O,alpha(state.G[0])])
    with connect(Path(root)/"fragments-v1") as db:
        rows=[]
        for relation, name in (("conclusion","fragment-goal"),("premise","fragment-premise")):
            for h in db.query(name,symbol):
                data=db.load(h)
                rows.append(dict(fragment=h,relation=relation,
                                 verdict_when_stored=data["status"],
                                 dependencies=len(data["request"].get("context",[]))))
    return dict(status="index",edges=rows,
                note="Stored metadata only; replay under identical assumptions before reuse.")

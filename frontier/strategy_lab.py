"""Versioned strategy search and explicit activation without code mutation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from logos.morphe import key, wire
from logos.procedure import strategy
from .memory import connect
from .research import _budget, _cert, _request, _verify, compare_strategies


def _root(root):
    return Path(root)/"strategies-v1"


def _ref(d):
    n=d.get("name","default")
    if type(n) is not str or not n or len(n)>100:
        raise ValueError("strategy slot name")
    return "active:"+n


def _unique(xs):
    rows={key(x):x for x in xs}
    return list(rows.values())


def stage(d,root,invoke):
    baseline=d["baseline"]
    cases=d["cases"]
    if type(cases) is not list or not 2<=len(cases)<=10 or len({x["family"] for x in cases})<2:
        raise ValueError("at least two distinct evaluation families are required")
    orders=[strategy(baseline,_request(x)) for x in cases]
    if not orders or not orders[0] or any(v!=orders[0] for v in orders):
        raise ValueError("mutator accepts a fixed operator portfolio")
    ops=orders[0]
    # Existing attempts inform priority, never truth. All baselines and generated
    # candidates run on the same frozen cases and get an independent proof replay.
    hist=d.get("priorities",[])
    if type(hist) is not list or len(hist)>32 or any(x not in ops for x in hist):
        raise ValueError("invalid priority seeds")
    candidates=_unique([
        ["then",*dict.fromkeys(hist+ops)],["then",*reversed(ops)],
        ["then",ops[-1],*ops[:-1]],["then",*ops],
    ])
    best=None
    rows=[]
    for p in candidates:
        if strategy(p,_request(cases[0]))==ops:
            continue
        trial=compare_strategies(dict(cases=cases,training_families=d.get("training_families",[]),
                   baseline=baseline,candidate=p,budget=_budget(d)),invoke)
        counts=[sum(r[a]["status"] in ("proved","refuted","maximum","identity")
                    for r in trial["rows"]) for a in ("baseline","candidate")]
        costs=[sum(r[a]["work"] for r in trial["rows"]) for a in ("baseline","candidate")]
        gate=trial["status"]=="candidate" and (counts[1]>counts[0] or
                    counts[1]==counts[0] and costs[1]<costs[0])
        rows.append(dict(candidate=key(p),verified=counts,work=costs,passed=gate))
        rank=(counts[1],-costs[1])
        if gate and (best is None or rank>best[0]):
            best=(rank,p,trial)
    if best is None:
        return dict(status="no_promotion",comparisons=rows)
    record=dict(schema="strategy-candidate-v1",plan=best[1],protocol=best[2]["protocol"],
                trials=best[2]["rows"],method="portfolio ordering only")
    with connect(_root(root)) as db:
        h=db.put(record)
    return dict(status="candidate",id=h,comparisons=rows,activation_requires_explicit_approval=True)


def switch(command,d,root):
    with connect(_root(root)) as db:
        ref=_ref(d)
        current=db.get(ref)
        if command=="STRATEGY STATUS":
            return dict(status="active" if current else "empty",active=current)
        if command=="STRATEGY ACTIVATE":
            if d.get("approve") is not True:
                raise PermissionError("explicit approval required")
            candidate=d["candidate"]
            if db.load(candidate).get("schema")!="strategy-candidate-v1":
                raise ValueError("candidate record required")
            if current and current["candidate"]==candidate:
                return dict(status="already_active",active=current)
            node=dict(candidate=candidate,parent=key(current) if current else None)
            if current:db.put(current)
            db.set(ref,node)
            return dict(status="activated",active=node)
        if not current:
            return dict(status="empty")
        parent=current["parent"]
        next_=db.load(parent) if parent else None
        db.set(ref,next_)
        return dict(status="rolled_back",active=next_)


def run(d,root,invoke):
    request=_request(d["request"])
    with connect(_root(root)) as db:
        active=db.get(_ref(d))
        if not active:return dict(status="empty")
        row=db.load(active["candidate"])
    plan=row["plan"]; actions=strategy(plan,request)
    budget=_budget(d)
    with TemporaryDirectory() as tmp:
        result=invoke("DISCOVER",dict(request,strategy=plan,operators=actions,budget=budget,
                           evaluation=True,unlearned=True,full=True,refresh=True),tmp)
    for c in _cert(result):
        if _verify(invoke,request,c,budget).get("status")==result["status"] and result["status"] in ("proved","refuted"):
            return dict(status=result["status"],certificate=c,strategy=active["candidate"])
    return dict(status="open",strategy=active["candidate"])


def dispatch(command,d,root,invoke):
    if d.get("evaluation") and command!="STRATEGY STATUS":
        return dict(status="disabled",reason="strategy store is isolated during evaluation")
    if len(wire(d))>240000:
        raise ValueError("strategy request cap")
    allowed={
        "STRATEGY EVOLVE":{"baseline","cases","training_families","budget","priorities"},
        "STRATEGY ACTIVATE":{"name","candidate","approve"},
        "STRATEGY ROLLBACK":{"name"},
        "STRATEGY STATUS":{"name"},
        "STRATEGY RUN":{"name","request","budget"},
    }
    if set(d)-allowed[command]:
        raise ValueError("unexpected strategy field")
    if command=="STRATEGY EVOLVE":return stage(d,root,invoke)
    if command=="STRATEGY RUN":return run(d,root,invoke)
    return switch(command,d,root)

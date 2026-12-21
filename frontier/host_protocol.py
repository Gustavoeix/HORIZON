"""Compact, scoped host handoff. Nothing in JSON is an executable host callback."""
from logos.morphe import key
from .research import _request, _budget, _verify, plan
from .synergia import schedule

PROFILE = ("gpt-6.2-astra", "ultra")


def prepare(d):
    req = _request(d)
    agents = d.get("agents", 0)
    if type(agents) is not int or agents not in (0,4,6):
        raise PermissionError("explicitly choose zero, four, or six agents")
    if agents and d.get("evaluation"):
        raise PermissionError("delegated runs are not part of isolated evaluation")
    envelope=dict(version=1, goal_digest=key(req), mathematical_input=req,
                  work_budget=_budget(d), agents=agents,
                  obligations=plan(req)["obligations"])
    if agents and envelope["work_budget"] < agents:
        raise ValueError("work budget must allow at least one unit per role")
    if agents:
        envelope["requested_model"],envelope["requested_effort"]=PROFILE
    return envelope


def review_proposal(d, invoke):
    req = _request(d)
    if d.get("goal_digest") != key(req):
        return {"status":"rejected","reason":"proposal belongs to another statement"}
    ans=_verify(invoke,req,d["certificate"],_budget(d))
    return dict(status=ans["status"],scope=key(req),authorized_effects="none")


def native_review(host,d,invoke):
    """Trusted Python bridge; requires explicit profile availability and consent."""
    pack=prepare(d)
    n=pack["agents"]
    if not n:
        return dict(status="local",request=pack)
    if host is None or tuple(getattr(host,"model_profile",()))!=PROFILE:
        raise PermissionError("requested Astra 6.2 Ultra profile is not confirmed")
    roles=("direct proof","countermodel","structure","review","analogy","construction")
    tasks=[dict(request=pack["mathematical_input"],state=pack["goal_digest"],role=x) for x in roles[:n]]
    unique = schedule(host,tasks,n,pack["work_budget"])
    verified=[]
    for proposal in unique:
        if not isinstance(proposal,dict) or set(proposal)!={"goal_digest","certificate"}:
            continue
        status=review_proposal(dict(pack["mathematical_input"],**proposal,
                                    budget=pack["work_budget"]),invoke)["status"]
        if status in ("proved","refuted","maximum","identity"):
            verified.append(dict(status=status,certificate=proposal["certificate"]))
    kinds={x["status"] for x in verified}
    return dict(status="conflict" if {"proved","refuted"}<=kinds else "review",
                accepted=verified, distinct_proposals=len(unique), consent=n)

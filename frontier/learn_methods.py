"""Explicit offline training and frozen routing entry points."""
from tempfile import TemporaryDirectory
from logos import graph_learning as g
from logos.core import parse, registry
from logos.morphe import wire
from .research import _request, _verify, _cert

TRAIN={"contrastive","meta","adapt","distill"}
CASE_FIELDS={"objects","signature","domains","context","goal","maps","graph","examples","samples","family"}


def _valid_case(case):
    if not isinstance(case,dict) or set(case)-CASE_FIELDS:
        raise ValueError("unsupported or reserved training case field")
    return case


def _valid_rows(rows):
    if not isinstance(rows,list):
        raise ValueError("training rows")
    for case, action in rows:
        _valid_case(case)
        if action not in registry:
            raise ValueError("unknown operator")
    return rows


def _approved_model(raw):
    if not isinstance(raw,dict) or len(wire(raw))>190000:
        raise ValueError("policy snapshot size")
    return raw


def learning(d):
    mode=d.get("method")
    if mode not in TRAIN:
        raise ValueError("training method")
    if d.get("evaluation") or d.get("agents"):
        raise PermissionError("training is incompatible with evaluation/delegation")
    seed=_approved_model(d.get("seed_policy",{}))
    b,e=d.get("budget",80),d.get("epochs",4)
    try:
        import torch  # optional import at the offline entry point only
    except ImportError:
        return dict(status="unavailable",reason="CPU PyTorch is optional and is not installed")
    if mode=="contrastive":
        trips=d["triplets"]
        for row in trips:
            for case in row:
                _valid_case(case)
        policy, metrics=g.contrastive(seed,trips,e,b)
    elif mode=="adapt":
        policy=g.adapt(seed,_valid_rows(d["support"]),e,b)
        metrics={"support_only":True}
    elif mode=="meta":
        eps=d["episodes"]
        policy=g.meta_init(seed,[_valid_rows(s) for s in eps],e,b)
        metrics={"support_episodes":len(eps)}
    else:
        policy,metrics=g.distill(_approved_model(d["teacher"]),_valid_rows(d["rows"]),
                              _valid_rows(d["teacher_support"]),e,b)
    return dict(status="trained",method=mode,policy=policy,metrics=metrics,
                deployment="candidate; does not alter a mission or verifier")


def route(d, root, invoke):
    if set(d) - (CASE_FIELDS | {"policy", "operators", "budget", "apply"}):
        raise ValueError("submit a single typed mathematical request and learner options")
    if type(d.get("apply",False)) is not bool:
        raise ValueError("apply must be a Boolean")
    request=_request(d)
    budget=d.get("budget",80)
    if type(budget) is not int or not 1<=budget<=256:
        raise ValueError("learner budget")
    policy=_approved_model(d["policy"])
    permitted=d.get("operators",list(registry))
    if type(permitted) is not list or not set(permitted)<=registry.keys():
        raise ValueError("unknown operator")
    s=parse(request)
    names=[n for n in permitted if registry[n].applicable(s,dict(request,operators=permitted))]
    if policy.get("schema")=="logos-student-v1":
        predicted=g.student_scores(policy,request,budget)
    else:
        from logos.graph_policy import encode, scores
        x=encode(s,request,budget)
        predicted={} if x is None else {n: p/(1+w) - u/5
                  for n,(p,w,u) in scores(policy,x,names).items()}
    actions=sorted(set(names),key=lambda n:(-predicted.get(n,-1.0),n))
    if not d.get("apply"):
        return dict(status="advisory",operators=actions[:8])
    # A policy orders a fixed operation menu; each actual statement must replay.
    if not actions:
        return dict(status="open",reason="no applicable operator")
    with TemporaryDirectory() as tmp:
        result=invoke("DISCOVER",dict(request,budget=budget,operators=actions,
                        strategy=["then",*actions],evaluation=True,unlearned=True,
                        full=True,refresh=True),tmp)
    for candidate in _cert(result):
        r=_verify(invoke,request,candidate,budget)
        if r["status"] in ("proved","refuted","maximum","identity") and r["status"]==result["status"]:
            return dict(status=r["status"],certificate=candidate,
                        recommended=actions[0],verified_operator=candidate["action"],isolated=True)
    return dict(status="open",recommended=actions[0],isolated=True)

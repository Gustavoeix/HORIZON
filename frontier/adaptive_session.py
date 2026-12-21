"""Host/local coordination with replay-first caching and accountable handoff."""
from pathlib import Path
from tempfile import TemporaryDirectory

from logos.morphe import key, wire
from .memory import connect
from .praxis import integrity
from .research import _budget, _cert, _request, _verify, review
from .knowledge_graph import weaken
from .host_protocol import prepare


def _receipt_root(root):
    return Path(root)/"adaptive-v1"


def run(d,root,invoke):
    if (type(d) is not dict or set(d)-{"request","budget","seconds","host_ready","agents",
            "evaluation","refresh"} or len(wire(d))>240000):
        raise ValueError("invalid adaptive session fields")
    if set(d["request"])-{"goal","objects","context","domains","signature"}:
        raise ValueError("submit a single typed MIR sequent")
    request=_request(d["request"]);budget=_budget(d)
    agents=d.get("agents",0)
    if type(agents) is not int or agents not in (0,4,6):
        raise PermissionError("explicit delegation must be zero, four or six")
    if agents and d.get("evaluation"):
        raise PermissionError("delegation cannot use an isolated evaluation arm")
    secs=d.get("seconds",10)
    if type(secs) is not int or not 1<=secs<=120:
        raise ValueError("time cap")
    digest=key([request,integrity()])
    state=None
    if not d.get("evaluation") and not d.get("refresh"):
        cached=weaken(dict(request=request,budget=budget),root,invoke)
        if cached["status"]=="proved":
            return dict(status="proved",route="checked-knowledge",proof=cached,reused=True,
                        local_proof_replayed=True)
        with connect(_receipt_root(root)) as db:
            state=db.get("receipt:"+digest)
        if state and secs<=state["seconds"] and budget<=state["budget"]:
            if state.get("verified"):
                c=state["certificate"]
                if _verify(invoke,request,c,budget)["status"]==state["status"]:
                    return dict(status=state["status"],route="checked-replay",certificate=c,
                                reused=True,local_proof_replayed=True)
            elif d.get("host_ready"):
                return dict(status="handoff",route="host",reason="identical local attempt already exhausted",
                            same_goal=digest,reused=True,
                            outline=prepare(dict(request,budget=budget,agents=agents)))
            else:
                return dict(status="open",route="local",reason="identical local attempt already exhausted",
                            same_goal=digest,reused=True,more_budget_or_strategy_required=True)
    # Pure execution: neither local retries nor a guest plan are allowed to start
    # agents or implicitly consult external services.
    with TemporaryDirectory() as tmp:
        result=invoke("DISCOVER",dict(request,full=True,budget=budget,seconds=secs,
                                evaluation=True,unlearned=True,refresh=True),tmp)
    receipt=dict(status="open",budget=budget,seconds=secs,verified=False,
                 work=sum(x.get("cost",0) for x in result.get("events",[])))
    for cert in _cert(result):
        r=_verify(invoke,request,cert,budget)
        if r["status"] in ("proved","refuted") and r["status"]==result["status"]:
            receipt.update(status=r["status"],certificate=cert,verified=True)
            break
    if not d.get("evaluation"):
        with connect(_receipt_root(root)) as db:
            # Successful proof beats a failed rerun; larger bounds beat smaller misses.
            old=db.get("receipt:"+digest)
            if (not old or receipt["verified"] or not old["verified"]
                and budget>=old["budget"] and secs>=old["seconds"]):
                db.set("receipt:"+digest,receipt)
    if receipt["verified"]:
        return dict(status=receipt["status"],route="local",certificate=receipt["certificate"],
                    local_proof_replayed=True,work=receipt["work"])
    if d.get("host_ready"):
        return dict(status="handoff",route="host",same_goal=digest,
                    outline=prepare(dict(request,budget=budget,agents=agents)),
                    local_review=review(result),work=receipt["work"])
    return dict(status="open",route="local",work=receipt["work"],local_review=review(result))

"""Persistent, auditable bounded investigations of explicitly scoped contracts.

An open research question is metadata. None of these local tasks can close it.
The active pointer changes transactionally only after a full worker and replay.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from logos.morphe import key, wire
from .memory import connect
from .praxis import integrity

KINDS={
    "hall":("GRAPH INVESTIGATE","graph_spec"),
    "incidence":("TRANSFER","incidence_spec"),
    "gluing":("TRANSFER","markov_gluing_spec"),
    "tiling":("SYNTHESIZE","tiling_spec"),
    "power_cycle":("GRAPH POWER CYCLE","power_cycle_spec"),
    "methods35":("MATHEMATICAL METHODS","methods35_spec"),
    "discovery35":("DISCOVERY LAB","discovery35_spec"),
    "premise35":("PREMISE AUDIT","premise_spec"),
    "weighted_cut35":("WEIGHTED CUT","weighted_cut_spec"),
    "duality36":("EXACT LP","lp36_spec"),
    "transfer36":("HOMOLOGY TRANSFER","transfer36_spec"),
    "methods36":("LLL CONSTRUCT","library36_spec"),
    "additive37":("ADDITIVE ENERGY","additive37_spec"),
    "analytic37":("ANALYTIC SERIES","analytic37_spec"),
    "fourier37":("FOURIER HEAT","fourier37_spec"),
    "stability37":("GRAPH STABILITY","stability37_spec"),
    "sdp37":("SEMIDEFINITE","sdp37_spec"),
}
OPS={
    "RESEARCH START":{"mission","question","literature_claim","tasks","budget"},
    "RESEARCH STATUS":{"mission","full"},
    "RESEARCH STEP":{"mission","max_work"},
    "RESEARCH REPLAY":{"mission","checkpoint"},
    "RESEARCH BRANCH":{"mission","name"},
    "RESEARCH EXTEND":{"mission","tasks","extra_work","reason","based_on"},
}
OPEN=frozenset(("open","unverified","unknown","needs_review","resource_limit","suspended","partial"))
EXACT=frozenset(("proved","refuted","verified","computed","tileable","untileable"))


def _labels(x,n):
    if type(x) is not str or not x or len(x)>n:
        raise ValueError("missing or oversized investigation label")
    return x


def _bound(x,a,b):
    if type(x) is not int or not a<=x<=b:
        raise ValueError("investigation budget")
    return x


def _path(root):
    return Path(root)/"research-missions-v1"


def _work_payload(task,budget):
    cmd,k=KINDS[task["kind"]]
    return cmd,{k:task["spec"],"budget":budget}


def _recheck(invoke,task,receipt,budget):
    _,d=_work_payload(task,budget)
    if not isinstance(receipt,dict):
        return "unverified"
    if "certificate" not in receipt or not isinstance(receipt["certificate"],dict):
        return "unverified"
    try:
        with TemporaryDirectory() as tmp:
            out=invoke("VERIFY",dict(d,certificate=receipt["certificate"]),tmp)
    except (ValueError,TypeError,KeyError,IndexError,PermissionError):
        return "unverified"
    got=out.get("status") if isinstance(out,dict) else out
    if got in EXACT:
        return got
    if isinstance(out,dict) and out.get("valid") is True and out.get("status") not in ("rejected","open"):
        return out["conclusion"] if out.get("conclusion") in EXACT else "verified"
    return "unverified"


def _scope(task,receipt,verdict):
    r=receipt if isinstance(receipt,dict) else {}
    return dict(task=task["label"],family=task["kind"],status=verdict,
                class_="scoped result" if verdict in EXACT else "unresolved branch",
                scope=str(r.get("scope","the exact submitted finite or conditional contract"))[:260])


def _head(db,ref):
    h=db.get(ref)
    if not h:
        raise ValueError("unknown research mission")
    state=db.load(h)
    if state["schema"]!="research-mission-v1":
        raise ValueError("checkpoint schema")
    return h,state


def _commit(db,ref,state):
    h=db.put(state)
    db.set(ref,h)
    return h


def start(d,root,invoke):
    ref="head:"+_labels(d["mission"],96)
    question=_labels(d["question"],1000)
    budget=_bound(d.get("budget",50000),1,600000)
    tasks=d["tasks"]
    if type(tasks) is not list or not 1<=len(tasks)<=24:
        raise ValueError("task manifest capacity")
    uniq=set(); entries=[]
    for raw in tasks:
        if type(raw) is not dict or set(raw)!={"kind","label","spec","work"} or raw["kind"] not in KINDS:
            raise ValueError("task schema")
        label=_labels(raw["label"],110);work=_bound(raw["work"],1,100000)
        if not isinstance(raw["spec"],dict):
            raise ValueError("typed task specification required")
        h=key([raw["kind"],raw["spec"]])
        if h in uniq:
            raise ValueError("duplicate task contract")
        uniq.add(h); entries.append(dict(raw,id=h,work=work,label=label))
    lit=None
    if "literature_claim" in d:
        # A bibliography screen is scoped metadata, not a proven premise.
        lit=invoke("LITERATURE",{"claim":d["literature_claim"]},root)
    state=dict(schema="research-mission-v1",parent=None,question=question,
               literature=lit,tasks=entries,cursor=0,total=budget,charged=0,
               results=[],verifier_version=key(integrity()))
    with connect(_path(root)) as db:
        if db.get(ref):
            raise ValueError("research mission already exists")
        h=_commit(db,ref,state)
    return dict(status="started",checkpoint=h,queued=len(entries),budget=budget,
                literature=lit,global_question="open/unassessed")


def step(d,root,invoke):
    ref="head:"+_labels(d["mission"],96)
    cap=_bound(d.get("max_work",100000),1,100000)
    with connect(_path(root)) as db:
        previous,s=_head(db,ref)
    if s["verifier_version"]!=key(integrity()):
        raise ValueError("checkpoint is bound to a different verifier version; replay before migration")
    i=s["cursor"]
    if i==len(s["tasks"]):
        return dict(status="exhausted",checkpoint=previous,global_question="open/unassessed")
    t=s["tasks"][i]; grant=t["work"]
    # Charge the full reservation deterministically, even if a backend saves
    # work. The unit is a per-contract reservation, not a CPU or token estimate.
    if grant>min(cap,s["total"]-s["charged"]):
        return dict(status="open",checkpoint=previous,reason="insufficient reserved budget",next_grant=grant)
    cmd,payload=_work_payload(t,grant)
    with TemporaryDirectory() as tmp:
        r=invoke(cmd,payload,tmp)
    if not isinstance(r,dict) or len(wire(r))>600000:
        raise ValueError("worker receipt boundary")
    v=_recheck(invoke,t,r,grant)
    summary=_scope(t,r,v)
    item=dict(task_id=t["id"],receipt=r,summary=summary,grant=grant)
    n=dict(s,parent=previous,cursor=i+1,charged=s["charged"]+grant,results=s["results"]+[item])
    with connect(_path(root)) as db:
        h,_=_head(db,ref)
        if h!=previous:
            raise ValueError("concurrent mission change; no branch committed")
        h=_commit(db,ref,n)
    return dict(status="advanced",checkpoint=h,result=summary,certified=v in EXACT,remaining=n["total"]-n["charged"],
                global_question="open/unassessed")


def extend(d,root):
    ref="head:"+_labels(d["mission"],96)
    why=_labels(d["reason"],800)
    grant=_bound(d.get("extra_work",0),0,600000)
    extra=d["tasks"]
    if type(extra) is not list or not extra:
        raise ValueError("give explicit follow-up contracts")
    with connect(_path(root)) as db:
        h,old=_head(db,ref)
        if old["verifier_version"]!=key(integrity()):
            raise ValueError("verify version before extending")
        if len(old["tasks"])+len(extra)>24 or old["total"]+grant>600000:
            raise ValueError("mission capacity")
        based=d.get("based_on",[])
        if (type(based) is not list or len(based)>len(old["results"]) or
            any(type(x) is not str or x not in {r["task_id"] for r in old["results"]} for x in based)):
            raise ValueError("reason must reference only existing verified or unresolved observations")
        ids={t["id"] for t in old["tasks"]}; added=[]
        for t in extra:
            if type(t) is not dict or set(t)!={"kind","label","spec","work"} or t["kind"] not in KINDS or type(t["spec"]) is not dict:
                raise ValueError("new task schema")
            i=key([t["kind"],t["spec"]])
            if i in ids:
                raise ValueError("duplicate task contract; branch explicitly if re-testing")
            ids.add(i); _labels(t["label"],110); _bound(t["work"],1,100000)
            added.append(dict(t,id=i))
        s=dict(old,parent=h,tasks=old["tasks"]+added,total=old["total"]+grant,
               revisions=old.get("revisions",[])+[dict(reason=why,based_on=based,added=[t["id"] for t in added])])
        h=_commit(db,ref,s)
    return dict(status="extended",checkpoint=h,added=len(added),remaining=s["total"]-s["charged"],
                global_question="open/unassessed")


def inspect(d,root,invoke,command):
    ref="head:"+_labels(d["mission"],96)
    with connect(_path(root)) as db:
        h,s=_head(db,ref)
        if command=="RESEARCH BRANCH":
            dst="head:"+_labels(d["name"],96)
            if db.get(dst):
                raise ValueError("branch already exists")
            db.set(dst,h)
            return dict(status="branched",checkpoint=h)
        if command=="RESEARCH REPLAY" and "checkpoint" in d:
            # Only ancestors of this mission's active head can be replayed.
            walkers=0
            while h!=d["checkpoint"] and s["parent"] is not None and walkers<64:
                h=s["parent"]; s=db.load(h); walkers+=1
            if h!=d["checkpoint"]:
                raise ValueError("checkpoint not in mission history")
    if command=="RESEARCH REPLAY":
        tasks={t["id"]:t for t in s["tasks"]}
        replay=[dict(task=r["summary"]["task"],
                     status=_recheck(invoke,tasks[r["task_id"]],r["receipt"],r["grant"]))
                for r in s["results"]]
        return dict(status="replayed",checkpoint=h,checks=replay,global_question="open/unassessed")
    v=dict(status="active" if s["cursor"]<len(s["tasks"]) else "exhausted",
           checkpoint=h,question=s["question"],literature=s["literature"],steps=s["cursor"],
           budget=s["total"],charged=s["charged"],global_question="open/unassessed",
           results=[r["summary"] for r in s["results"]])
    if d.get("full") is True:
        if len(wire(s))>900000:
            raise ValueError("request compact status for a large checkpoint")
        v["state"]=s
    return v


def dispatch(command,d,root,invoke):
    if type(d) is not dict or set(d)-OPS[command] or len(wire(d))>220000:
        raise ValueError("research mission request boundary")
    if command=="RESEARCH START":return start(d,root,invoke)
    if command=="RESEARCH STEP":return step(d,root,invoke)
    if command=="RESEARCH EXTEND":return extend(d,root)
    return inspect(d,root,invoke,command)

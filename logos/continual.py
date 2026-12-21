"""Explicit, replay-gated intermission learning; no background writer.

The caller can store the accepted checkpoint in its versioned memory. Every
stage is a candidate only; acceptance replays its paired retention probes.
"""
from collections import defaultdict
from copy import deepcopy
import re

from .attentive_policy import MAX_RECORDS, collect, encode, fingerprint, train, calibrate, predict
from .graph_learning import _case, _names, _SUPPORT_ACTIONS
from .morphe import key
from .zetesis import run

CHECKPOINT="logos-intermission-v1"
STAGE="logos-intermission-stage-v1"
PROBES=16
MISSION_LIMIT=12


def _fingerprints(rows):
    families=set()
    hashes=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"case","family","action"}:
            raise ValueError("intermission record shape")
        a,f=r["action"],r["family"]
        if (type(a) is not str or a not in _SUPPORT_ACTIONS or
            type(f) is not str or not 1<=len(f)<=96):
            raise ValueError("intermission action or family")
        g=encode(r["case"])
        if g is None:
            raise ValueError("intermission graph limit")
        families.add(f); hashes.add(fingerprint(g))
    return families,hashes


def _disjoint(a,b):
    x,y=_fingerprints(a); z,w=_fingerprints(b)
    if x&z or y&w:
        raise ValueError("intermission train/calibration/probe overlap")


def _seal(payload):
    return dict(payload,id=key(payload))


def _verify(payload,schema):
    if (type(payload) is not dict or payload.get("schema")!=schema or
        payload.get("id")!=key({k:v for k,v in payload.items() if k!="id"})):
        raise ValueError("corrupt intermission checkpoint or stage")


def _old(prior):
    if prior is None:
        return [],[],[],None,[]
    _verify(prior,CHECKPOINT)
    archive,calibration,retention,model,missions=(
        prior["archive"],prior["calibration_records"],prior["retention"],prior["model"],prior["missions"])
    if (not 1<=len(archive)<=MAX_RECORDS or not 1<=len(calibration)<=PROBES
        or not 1<=len(retention)<=PROBES or not 1<=len(missions)<MISSION_LIMIT):
        raise ValueError("previous intermission bounds")
    return archive,calibration,retention,model,missions


def _reserved(prior,probes):
    names,hashes=_fingerprints(probes)
    if prior:
        hist=prior["reserved"]
        names.update(hist["families"]); hashes.update(hist["keys"])
    return dict(families=sorted(names),keys=sorted(hashes))


def _check_reserved(train,reserved):
    names,hashes=_fingerprints(train)
    if names&set(reserved["families"]) or hashes&set(reserved["keys"]):
        raise ValueError("historical holdout overlap")


def _balanced(old,new):
    families=defaultdict(list)
    seen=set()
    for r in [*old,*new]:
        f=fingerprint(encode(r["case"]))
        k=(f,r["action"])
        if k in seen:
            continue
        seen.add(k)
        families[r["family"]].append(r)
    if len(seen)>MAX_RECORDS:
        raise ValueError("intermission history capacity; fork before discarding provenance")
    rows=[]
    for j in range(max(map(len,families.values()))):
        rows.extend(families[k][j] for k in sorted(families) if j<len(families[k]))
    return rows


def _guard_record(model,calibration,row,budget):
    a,case=row["action"],row["case"]
    st=_case(case)
    if a=="finite":
        _names(case,st)
    chosen=a; selective="baseline"
    if model is not None:
        pick=predict(model,case,budget,calibration)
        selective=pick["status"]
        if selective=="recommend":
            use=pick["action"]
            if use!="finite":
                chosen=use
            else:
                try:
                    _names(case,st); chosen=use
                except ValueError:
                    selective="scope_fallback"
    d=dict(case,operators=[chosen],evaluation=True)
    out=run(d,{},"ADAPTIVE",budget,0)
    claimed=out["status"] in ("proved","refuted","maximum")
    confirmed=False
    if claimed:
        cert=out["attempts"][-1]
        checked=run(dict(d,certificate=cert),{},"CERTIFICATION",budget,0)
        confirmed=checked["status"]==out["status"]
    return dict(action=chosen,route=selective,status=out["status"],claimed=claimed,
                verified=confirmed,work=sum(x["cost"] for x in out["events"]))


def _probe(prior,model,calibration,probes,budget):
    old=prior["model"] if prior else None
    old_cal=prior["calibration"] if prior else None
    rows=[]
    for r in probes:
        a=_guard_record(old,old_cal,r,budget)
        b=_guard_record(model,calibration,r,budget)
        rows.append(dict(key=fingerprint(encode(r["case"])),family=r["family"],before=a,after=b))
    lost=[r["key"] for r in rows if r["before"]["verified"] and not r["after"]["verified"]]
    invalid=[r["key"] for r in rows if r["after"]["claimed"] and not r["after"]["verified"]]
    delta=sum(r["after"]["verified"]-r["before"]["verified"] for r in rows)
    saved=sum(r["before"]["work"]-r["after"]["work"] for r in rows)
    return dict(probes=rows,lost=lost,invalid=invalid,extra_verified=delta,saved_work=saved,
                eligible=not lost and not invalid and (delta>0 or saved>0))


def stage(previous,mission,records,calibration,retention,budget=80,epochs=4,alpha=.25):
    """Rehearse checked earlier lessons plus a new mission, without committing."""
    archive,previous_cal,previous_probes,seed,missions=_old(previous)
    if type(mission) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,60}",mission) or mission in missions:
        raise ValueError("intermission mission id")
    if (type(records) is not list or not 1<=len(records)<=MAX_RECORDS or
        type(calibration) is not list or not 1<=len(calibration)<=PROBES or
        type(retention) is not list or not 1<=len(retention)<=PROBES):
        raise ValueError("intermission batch bounds")
    if previous is not None and budget!=previous["budget"]:
        raise ValueError("intermission comparison budget changed")
    # Old calibration and old probes never become lessons accidentally.
    _disjoint(archive+records,previous_cal+previous_probes+calibration+retention)
    reserved=_reserved(previous,calibration+retention)
    _check_reserved(archive+records,reserved)
    all_probes=[]
    seen=set()
    for item in previous_probes+retention:
        f=fingerprint(encode(item["case"]))
        if f not in seen:
            all_probes.append(item); seen.add(f)
    if len(all_probes)>PROBES:
        raise ValueError("retention probe capacity")
    _disjoint(calibration,all_probes)
    subjects=_balanced(archive,records)
    audited=collect(subjects,budget)
    if not audited:
        raise ValueError("no verified intermission observations")
    model,how=train(audited,epochs,seed)
    cal=calibrate(model,collect(calibration,budget),alpha)
    report=_probe(previous,model,cal,all_probes,budget)
    candidate=_seal(dict(schema=CHECKPOINT,parent=previous["id"] if previous else None,
                         mission=mission,missions=missions+[mission],model=model,
                         archive=deepcopy(subjects),calibration=cal,calibration_records=deepcopy(calibration),
                         retention=deepcopy(all_probes),budget=budget,reserved=reserved))
    return _seal(dict(schema=STAGE,parent=candidate["parent"],candidate=candidate,
                      training=how,report=report))


def accept(previous,staged,expected_stage,bootstrap=False):
    """Explicit acceptance bound to a staged candidate and the current parent."""
    archive,old_cal,old_probes,_,missions=_old(previous)
    _verify(staged,STAGE); candidate=staged["candidate"]; _verify(candidate,CHECKPOINT)
    parent=previous["id"] if previous else None
    if (expected_stage!=staged["id"] or staged["parent"]!=parent or candidate["parent"]!=parent
        or candidate["missions"]!=missions+[candidate["mission"]]):
        raise ValueError("stale intermission candidate")
    old={fingerprint(encode(r["case"])) for r in old_probes}
    new={fingerprint(encode(r["case"])) for r in candidate["retention"]}
    if not old<=new or not 1<=len(candidate["retention"])<=PROBES:
        raise ValueError("missing old retention probe")
    if not 1<=len(candidate["archive"])<=MAX_RECORDS or not 1<=len(candidate["calibration_records"])<=PROBES:
        raise ValueError("intermission archive capacity")
    _disjoint(candidate["archive"],old_cal+candidate["calibration_records"]+candidate["retention"])
    _disjoint(candidate["calibration_records"],candidate["retention"])
    if candidate["reserved"]!=_reserved(previous,candidate["calibration_records"]+candidate["retention"]):
        raise ValueError("intermission historical holdout changed")
    _check_reserved(candidate["archive"],candidate["reserved"])
    budget=candidate["budget"]
    if previous is not None and budget!=previous["budget"]:
        raise ValueError("intermission comparison budget changed")
    fresh=calibrate(candidate["model"],collect(candidate["calibration_records"],budget),
                    candidate["calibration"]["alpha"])
    if key(fresh)!=key(candidate["calibration"]):
        raise ValueError("intermission calibration replay failed")
    report=_probe(previous,candidate["model"],fresh,candidate["retention"],budget)
    allowed=report["eligible"] or (previous is None and bootstrap is True
                                   and not report["lost"] and not report["invalid"])
    if not allowed:
        return dict(status="kept_previous",checkpoint=previous,report=report)
    return dict(status="accepted",checkpoint=deepcopy(candidate),report=report)


def dispatch_continual(command,d):
    cmd=command.upper().removeprefix("LOGOS ").removeprefix("FRONTIER ")
    allowed={"CONTINUAL STAGE":{"previous","mission","records","calibration","retention",
                               "budget","epochs","alpha"},
             "CONTINUAL ACCEPT":{"previous","staged","expected_stage","bootstrap"}}
    if cmd not in allowed or type(d) is not dict or set(d)-allowed[cmd]:
        raise ValueError("continual command or fields")
    if cmd=="CONTINUAL STAGE":
        return stage(d.get("previous"),d["mission"],d["records"],d["calibration"],d["retention"],
                     d.get("budget",80),d.get("epochs",4),d.get("alpha",.25))
    return accept(d.get("previous"),d["staged"],d["expected_stage"],d.get("bootstrap",False))

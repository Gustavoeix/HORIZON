"""Persistent continual learning with version-bound acceptance and rollback."""
from pathlib import Path
from logos.morphe import key, wire
from .memory import connect

COMMANDS={
    "CONTINUAL MISSION":{"name","mission","records","calibration","retention","budget","epochs","alpha"},
    "CONTINUAL COMMIT":{"name","staged_id","approve","bootstrap"},
    "CONTINUAL ROLLBACK":{"name","approve"},
    "CONTINUAL CURRENT":{"name","full"},
    "CONTINUAL RECOMMEND":{"name","case","budget"},
}


def dispatch(command,d,root):
    if set(d)-COMMANDS[command] or len(wire(d))>240000:
        raise ValueError("intermission store request boundary")
    name=d.get("name","default")
    if type(name) is not str or not name or len(name)>96:
        raise ValueError("intermission slot")
    ref="intermission-head:"+name
    location=Path(root)/"intermission-v1"
    with connect(location) as db:
        prev=db.get(ref)
        expected=key(prev)
        if command=="CONTINUAL CURRENT":
            return dict(status="current" if prev else "empty", id=prev["id"] if prev else None,
                        missions=prev["missions"] if prev else [],
                        **({"checkpoint":prev} if d.get("full") is True else {}))
        if command=="CONTINUAL ROLLBACK":
            if d.get("approve") is not True:
                raise PermissionError("explicit rollback required")
            other=db.get("checkpoint:"+prev["parent"]) if prev and prev["parent"] else None
            if prev and prev["parent"] and other is None:
                raise ValueError("previous immutable checkpoint is missing")
            db.set(ref,other)
            return dict(status="rolled_back",id=other["id"] if other else None)
        if command=="CONTINUAL COMMIT":
            if d.get("approve") is not True:
                raise PermissionError("explicit intermission approval required")
            blob=db.get("stage:"+name+":"+d["staged_id"])
            if blob is None:
                raise ValueError("stage was not computed in this slot")
    if command=="CONTINUAL RECOMMEND":
        if not prev:
            return dict(status="abstain",reason="no approved checkpoint")
        from logos.attentive_policy import predict
        return predict(prev["model"],d["case"],d.get("budget",prev["budget"]),prev["calibration"])
    from logos.continual import stage, accept
    if command=="CONTINUAL MISSION":
        q=stage(prev,d["mission"],d["records"],d["calibration"],d["retention"],
                d.get("budget",80),d.get("epochs",4),d.get("alpha",.25))
        with connect(location) as db:
            if key(db.get(ref))!=expected:
                raise ValueError("intermission head changed during training")
            db.set("stage:"+name+":"+q["id"],q)
        return dict(status="staged",id=q["id"],report=q["report"],parent=q["parent"])
    result=accept(prev,blob,d["staged_id"],d.get("bootstrap",False))
    if result["status"]=="accepted":
        new=result["checkpoint"]
        with connect(location) as db:
            if key(db.get(ref))!=expected:
                raise ValueError("intermission head changed during replay")
            db.set("checkpoint:"+new["id"],new)
            db.set(ref,new)
    return dict(status=result["status"],id=(result["checkpoint"] or {}).get("id"),
                report=result["report"])

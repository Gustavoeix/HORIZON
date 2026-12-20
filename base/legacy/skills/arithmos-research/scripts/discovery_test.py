"""Actual portable AION acceptance, rejection and replay tests."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import aion
import discovery as d
import hermes as h
import logos

def problem(task):
    return dict(original=d.statement(task), task=task,
                obstacle="Exact proof not yet checked", sufficient="Certificate for the complete typed task")
def closed(p, orig, cert=None):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        path=base/"state.json"
        j=base/"journal"
        j.mkdir()
        aion.control(path, orig, packet=p)
        action={"action":"solve"} if cert is None else {"action":"certificate","certificate":cert}
        c=aion.run(path,orig,lambda b:dict(action,parent=b["parent"]),journal=j,max_steps=1)
        assert c["data"]["status"]=="active" and c["data"]["packet"]["state"]["phase"]=="CANDIDATE"
        s=aion.run(path,orig,lambda b:{"action":"audit","parent":b["parent"]},journal=j,max_steps=1)
        assert s["data"]["status"]=="solved" and s["data"]["actions"]==2
        q=s["data"]["packet"]
        assert q["state"]["phase"]=="AUDITED"
        assert aion.load(path,orig)==s
        assert aion.replay(p,orig,j,s["data"]["journal"])==q
        changed=h.unpack(q)
        changed["exact_audit"]["certificate"]="0"*64
        forged=h.seal(changed)
        reject(lambda: d.audit(forged,orig), "does not reconstruct")
        return q["state"]["exact_audit"]["claim"]

def reject(f, reason):
    try:
        f()
    except ValueError as exc:
        assert reason in str(exc), str(exc)
    else:
        raise AssertionError("accepted invalid operation")

goal={"relation":"eq","poly":[[1,[2]],[-1,[0]]]}
good=dict(kind="algebra",domain="Z",variables=["x"],
          equalities=[[[1,[1]],[-1,[0]]]],goal=goal)
orig=problem(good)
p=h.start(orig)
assert closed(p,orig)=="proved"
badgoal=dict(good,equalities=[])
origbad=problem(badgoal)
assert closed(h.start(origbad),origbad)=="refuted"
ineq={"kind":"linear","variables":["x"],
      "constraints":[{"relation":"ge","coefficients":[1,0]}],
      "goal":{"relation":"ge","coefficients":[1,1]}}
assert closed(h.start(problem(ineq)),problem(ineq))=="proved"
square=dict(kind="quadratic",variables=["x"],poly=[[1,[2]],[2,[1]],[1,[0]]])
assert closed(h.start(problem(square)),problem(square))=="proved"
cert=logos.search(good)["certificate"]
assert closed(p,orig,cert)=="proved"
reject(lambda:d.submit(h.start(origbad),origbad,cert),"statement binding mismatch")
tampered=deepcopy(cert)
tampered["evidence"]={"type":"point","values":[0]}
reject(lambda:d.submit(p,orig,tampered),"LOGOS rejected")
manual=dict(orig,original="Erdős–Straus for every integer n≥2")
reject(lambda:d.solve(h.start(manual),manual),"canonical full LOGOS statement")
assumed=dict(orig,assumptions=["external lemma"])
reject(lambda:d.submit(h.start(assumed),assumed,cert),"no external assumptions")
reject(lambda:d.audit(p,orig),"candidate required")
candidate=d.submit(p,orig,cert)
fake=h.unpack(candidate);fake["candidate"]["kind"]="counterexample"
reject(lambda:d.audit(h.seal(fake),orig),"does not match")
reopened=aion.apply_event(candidate,orig,dict(parent=candidate["sha256"],action="challenge",argument="Counterexample to a proposed additional assumption"))
assert "exact_certificate" not in reopened["state"] and reopened["state"]["phase"]=="THEORY"
with tempfile.TemporaryDirectory() as tmp:
    b=Path(tmp)
    state=b/"state"; original=b/"original.json"; initial=b/"packet.json"; j=b/"journal";j.mkdir()
    original.write_text(json.dumps(orig)); initial.write_text(json.dumps(p))
    src=Path(aion.__file__).resolve()
    def cli(cmd,*flags):
        r=subprocess.run([sys.executable,str(src),cmd,str(state),str(original),*map(str,flags)],
                         capture_output=True,text=True,check=True,timeout=10)
        return json.loads(r.stdout)
    assert cli("Arithmos Persistence Start","--packet",initial)["status"]=="active"
    assert cli("backend-solve","--journal",j)["phase"]=="CANDIDATE"
    assert cli("backend-audit","--journal",j)["status"]=="solved"
    reloaded=cli("Arithmos Persistence Status")
    assert reloaded["phase"]=="AUDITED" and reloaded["research"]["percent"]==100
print(json.dumps({"passed":True,"scope":"Canonical LOGOS tasks only",
                  "certificates":["algebra proof","exact counterexample","linear proof","quadratic proof"],
                  "standalone_cli":True,"negative_and_replay_tests":True}))

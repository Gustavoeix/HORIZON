"""Independent MRA controls; only the public harness is used to obtain solver answers.

    python -B benchmarks/adaptive56_independent.py --baseline /path/to/9a1083f --output /tmp/results.json
"""
from copy import deepcopy
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse, json, subprocess, sys

ROOT=Path(__file__).resolve().parents[1]
PIN="67cf785ff1e999aee97441ea126c8f26c1319a7edc608b5afa6a8817b551c1cf"

def lock():
    p=Path(__file__).with_name("adaptive56_audit_lock.json")
    if sha256(p.read_bytes()).hexdigest()!=PIN: raise ValueError("changed lock")
    return {row["id"]:row for row in json.loads(p.read_text())["cases"]}

def packets():
    db=lock()
    f=db["cold-furnace-palette"]
    finite=dict(kind="finite_operator_synthesis",sorts={"Slot":f["slots"],"Ink":f["inks"]},
        inputs=["Slot"],output="Ink",target=f["target"],operations={
            "step":{"inputs":["Slot"],"output":"Slot","table":f["step"]},
            "read":{"inputs":["Slot"],"output":"Ink","table":f["read"]}})
    h=db["water-split"]
    horn=dict(kind="reasoning_bottleneck",hypotheses=h["facts"],rules=[dict(id=f"r{i}",premises=a,conclusion=b) for i,(a,b) in enumerate(h["rules"])],goal=h["goal"],gaps=h["gaps"])
    eq=dict(kind="equational_shortcut",sorts=["Rack","Bin"],
        signature={op:dict(inputs=[s],output=z) for op,s,z in (("wrap","Rack","Bin"),("unwrap","Bin","Rack"),("push","Rack","Rack"),("lift","Bin","Bin"))},
        variables={"t":"Rack"},
        laws=[dict(name="section",variables={"x":"Rack"},left=["unwrap",["wrap","x"]],right="x"),
              dict(name="commute",variables={"x":"Rack"},left=["lift",["wrap","x"]],right=["wrap",["push","x"]])],
        left=["unwrap",["lift",["lift",["wrap","t"]]]],right=["push",["push","t"]])
    rec=dict(kind="recurrence_shortcut",coefficients=[-2,3],initial=[1,3],
             target=[{"base":2,"polynomial":[2]},{"base":1,"polynomial":[-1]}])
    return {"op+":finite,"op-":finite|{"target":f["negative"]},
            "eq+":eq,"eq-":eq|{"laws":eq["laws"][:1]},"gaps":horn,"seq+":rec,"seq-":rec|{"initial":[1,4]}}

def columns(p):
    """Unary shape forces the only Slot terms to be successive powers of step.
    Only read can form an Ink term. Iterate one orbit until literal equality."""
    xs=p["sorts"]["Slot"]
    nxt=dict(zip(xs,p["operations"]["step"]["table"]))
    obs=dict(zip(xs,p["operations"]["read"]["table"]))
    walk=tuple(xs); visited=set(); seen=set()
    while walk not in visited:
        visited.add(walk)
        seen.add(tuple(obs[x] for x in walk))
        walk=tuple(nxt[x] for x in walk)
    return {"slot_columns":len(visited),"ink_columns":len(seen),"realizable":tuple(p["target"]) in seen}

def eval_program(p,dag):
    """Independent evaluation with labels and functions, not solver indices."""
    fs={op:dict(zip(p["sorts"][d["inputs"][0]],d["table"])) for op,d in p["operations"].items()}
    def at(i,x):
        inst=dag["nodes"][i]
        if "var" in inst:
            assert inst=={"var":0}
            return x
        return fs[inst["op"]][at(inst["args"][0],x)]
    return [at(dag["root"],x) for x in p["sorts"]["Slot"]]

def models(use_commute):
    funcs=list(product(range(2),repeat=2)); admissible=bad=0; counter=None
    for wrap,unwrap,push,lift in product(funcs,repeat=4):
        if not all(unwrap[wrap[x]]==x for x in range(2)):continue
        if use_commute and not all(lift[wrap[x]]==wrap[push[x]] for x in range(2)):continue
        admissible+=1
        for t in range(2):
            a,b=unwrap[lift[lift[wrap[t]]]],push[push[t]]
            if a!=b:
                bad+=1
                if counter is None: counter=dict(wrap=wrap,unwrap=unwrap,push=push,lift=lift,t=t,left=a,right=b)
    return {"models_checked":len(funcs)**4,"admissible":admissible,"failing_assignments":bad,"first_countermodel":counter}

def horns(p):
    allg=frozenset(p["gaps"]); powers=[frozenset(c) for k in range(len(allg)+1) for c in combinations(sorted(allg),k)]
    reaches={}
    for subset in powers:
        have=set(subset)|set(p["hypotheses"])
        while True:
            added={r["conclusion"] for r in p["rules"] if set(r["premises"])<=have}-have
            if not added:break
            have.update(added)
        reaches[subset]=p["goal"] in have
    def minimal(ss):
        return sorted((sorted(x) for x in ss if not any(y<x for y in ss)),key=lambda y:(len(y),y))
    return {"evaluated":len(powers),"repairs":minimal([x for x in powers if reaches[x]]),"cuts":minimal([x for x in powers if not reaches[allg-x]])}

def run(baseline=None):
    sys.path.insert(0,str(ROOT))
    from frontier.harness import invoke
    ps=packets()
    m={s:models(s=="eq+") for s in ("eq+","eq-")}
    o={s:columns(ps[s]) for s in ("op+","op-")}
    g=horns(ps["gaps"]); db=lock()
    assert o["op+"]["realizable"] and not o["op-"]["realizable"]
    assert m["eq+"]["admissible"] and m["eq+"]["failing_assignments"]==0 and m["eq-"]["failing_assignments"]>0
    assert g["repairs"]==db["water-split"]["expected_minimal_repairs"] and g["cuts"]==db["water-split"]["expected_minimal_cuts"]
    out={"lock_sha256":PIN,"oracles":o|m|{"gaps":g},"research":{},"host_comparison":None,"provider_tokens":None}
    expected={"op+":"verified","op-":"refuted","eq+":"verified","eq-":"open","gaps":"verified","seq+":"verified","seq-":"refuted"}
    with TemporaryDirectory() as td:
        def call(cmd,payload): return invoke(cmd,payload,td)
        certs={}
        for k,p in ps.items():
            d=call("RESEARCH",dict(forge=p,budget=5000,evaluation=True))
            cert=certs[k]=d.get("certificate")
            assert d["status"]==expected[k],(k,d)
            row=out["research"][k]={"status":d["status"],"work":d["work"]}
            if not cert:
                assert d.get("replay",{}).get("accepted") is not True
                continue
            v=call("VERIFY",dict(forge=p,certificate=cert))
            assert v.get("accepted") and v["polarity"]==("refutation" if expected[k]=="refuted" else "proof")
            row["verified_polarity"]=v["polarity"]
            if k=="gaps":
                assert v["diagnosis"]["repairs"]==g["repairs"] and v["diagnosis"]["cuts"]==g["cuts"]
                assert v["diagnosis"]["mandatory"]==["map"] and v["diagnosis"]["irrelevant"]==["pretty"]
            if k=="op+": assert eval_program(p,cert["receipt"]["program"])==p["target"]
        b=call("RESEARCH",dict(forge=ps["op+"],budget=1,evaluation=True))
        assert b["status"]=="open" and b["certificate"] is None
        out["budget_1_finite"]=b["status"]
        checks={}
        for k,z in (("op+","op-"),("eq+","eq-"),("seq-","seq+")):
            checks[k+"_against_"+z]=not call("VERIFY",dict(forge=ps[z],certificate=certs[k])).get("accepted",False)
        for k in ("op+","op-","eq+","gaps"):
            c=deepcopy(certs[k]); r=c["receipt"]
            if k=="op+": r["program"]["nodes"][-1]["args"]=[0]
            if k=="op-":r["closed"]["Slot"]=[]
            if k=="eq+":r["steps"].pop()
            if k=="gaps":r["repairs"].pop()
            checks[k+"_tampered_inner"]=not call("VERIFY",dict(forge=ps[k],certificate=c)).get("accepted",False)
        for k in ("op+","eq+","gaps"):
            packet=call("FORGE ACCELERATE",{"forge":ps[k],"budget":5000})
            req={"receipt":packet["receipt"],"expected_problem":packet["problem"],"expected_insight":packet["insight"]}
            assert call("FORGE ACCELERATE REPLAY",req).get("accepted") is True
            checks[k+"_tampered_display"]=not call("FORGE ACCELERATE REPLAY",req|{"expected_insight":{}}).get("accepted",False)
        out["rejects"]=checks
        assert all(checks.values()),checks
        gaps=ps["gaps"]["gaps"]
        def assist(binding,order):
            return call("FORGE ACCELERATE ASSIST",dict(frontier=ps["gaps"],bindings=binding,
              candidates=[{"id":"try_"+s,"gap":s} for s in order],budget=5000,policy="adaptive"))
        bindings={s:ps["seq+"] for s in gaps}
        candidates=["pretty","parity","map"]
        arr=[]
        for name,bd in (("false_mandatory",bindings|{"map":ps["seq-"]}),("true_required",bindings)):
            r=assist(bd,candidates)
            assert r["goal_reached"]==(name=="true_required"),(name,r)
            assert "pretty" not in [x.get("gap") for x in r["history"]]
            if name=="true_required":assert set(r["insight"]["discharged"])=={"map","parity"}
            else: assert r["certificate"] is None
            arr.append(dict(case=name,status=r["status"],goal_reached=r["goal_reached"],certificate_present=r["certificate"] is not None,history=[(x.get("gap"),x.get("outcome")) for x in r["history"]],work=r["work"]))
        out["adaptive_selection"]=arr
        portfolios=[]
        # Two supplemental order controls with the same logical and dispatch caps:
        # first a distracting order, then a fair case that already puts both useful
        # candidates first. No timing, token or large-sample efficiency inference.
        for order in (["pretty","parity","map"],["parity","map","pretty"]):
            for policy in ("declared","adaptive"):
                p=dict(kind="adaptive_insight_selection",frontier=ps["gaps"],bindings=bindings,
                    candidates=[{"id":s,"gap":s} for s in order],policy=policy,candidate_limit=2)
                r=call("RESEARCH",{"forge":p,"budget":5000,"evaluation":True})
                success=(policy=="adaptive" or order[0]!="pretty")
                assert (r["status"]=="verified")==success
                if success:
                    cert=r["certificate"]; assert call("VERIFY",dict(forge=p,certificate=cert)).get("accepted")
                    z=deepcopy(cert); z["receipt"]["positive"]["map"]=certs["seq-"]
                    assert not call("VERIFY",dict(forge=p,certificate=z)).get("accepted",False)
                portfolios.append({"declared_order":order,"policy":policy,"dispatch_cap":2,
                                   "status":r["status"],"dispatches":len(r["history"]),"work":r["work"]})
        out["supplemental_order_controls"]=portfolios
        out["nested_refutation_substitution_rejected"]=True
    if baseline is not None:
        p=ps["seq+"]
        res=subprocess.run([sys.executable,"-B","-m","frontier.harness","RESEARCH","-"],input=json.dumps(dict(forge=p,budget=5000,evaluation=True)),capture_output=True,text=True,check=True,cwd=baseline,timeout=35)
        b=json.loads(res.stdout)
        assert b["status"]=="verified" and b["work"]==out["research"]["seq+"]["work"]
        out["matched_previous_recurrence"]={"baseline_commit":"9a1083f14a6d5c5d07215d42c704fc303d371f2a","base_status":b["status"],"base_work":b["work"],"candidate_work":out["research"]["seq+"]["work"]}
    return out

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",type=Path);parser.add_argument("--output",type=Path)
    args=parser.parse_args();raw=json.dumps(run(args.baseline),sort_keys=True,indent=2)+"\n"
    if args.output: args.output.write_text(raw)
    else: print(raw,end="")

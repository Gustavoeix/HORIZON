"""Independent, public-boundary MRA controls. No solver implementation is imported.
Run: python benchmarks/mra55_independent.py [--baseline /path/to/6356b2a] [--output PATH]
"""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import argparse
import json
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "benchmarks/mra55_independent_lock.json"
LOCK_SHA = "e0165a4612f1aaac2f222ca653d56badafdf159946eef135be1792bca037e068"

def recurrence_oracle(p):
    # For each q, (E-q)^(deg(P)+1) kills P(n)q^n. The product of
    # these annihilators with the input recurrence kills their difference.
    # A monic recursion and that many zero initial values imply identity.
    k = len(p["initial"])
    d = k + sum(len(term["polynomial"]) for term in p["target"])
    a = list(map(F,p["initial"]))
    c = list(map(F,p["coefficients"]))
    while len(a) < d:
        a.append(sum(x*y for x,y in zip(c,a[-k:])))
    for n,v in enumerate(a):
        t = sum(F(z["base"])**n * sum(F(x)*n**i for i,x in enumerate(z["polynomial"])) for z in p["target"])
        if t != v:
            return {"true":False, "witness_index":n, "actual":str(v), "target":str(t), "dimension_bound":d}
    return {"true":True, "dimension_bound":d}

def horn_oracle(p):
    # No Dijkstra, cost relaxation, search implementation or solver certificates.
    # Subset closure, whole subset cost. Singleton rule costs paid once.
    best, valid, checked = None, None, 0
    for n in range(len(p["rules"])+1):
        for ss in combinations(p["rules"],n):
            checked += 1
            fs = set(p["hypotheses"])
            while True:
                new = {r["conclusion"] for r in ss if set(r["premises"]) <= fs} - fs
                if not new: break
                fs |= new
            if p["goal"] in fs:
                v = sum(r["cost"] for r in ss)
                if best is None or v < best:
                    best, valid = v, [r["id"] for r in ss]
    return {"min":best, "rules":valid, "subsets":checked}

def packets():
    if sha256(LOCK.read_bytes()).hexdigest()!=LOCK_SHA:
        raise AssertionError("precommitted lock changed")
    db=json.loads(LOCK.read_text())
    for z in db["recurrences"]:
        p = {k:deepcopy(z[k]) for k in ("coefficients","initial","target")} | {"kind":"recurrence_shortcut"}
        oracle=recurrence_oracle(p)
        assert oracle["true"]==(z["oracle"]=="true")
        if not oracle["true"]: assert oracle["witness_index"]==z["first_counterexample"]
        yield z["id"],p,oracle
    for z in db["horn"]:
        p={"kind":"minimum_horn_proof","hypotheses":z["hypotheses"],"goal":z["goal"],
           "rules":[dict(id=i,premises=h,conclusion=g,cost=c) for i,h,g,c in z["rules"]]}
        oracle=horn_oracle(p)
        assert oracle["min"]==z["oracle_min_distinct_edge_cost"]
        yield z["id"],p,oracle

def baseline_compare(path):
    # Same installed Python, problem, cold worker, allowance, no memory, no host.
    # Timings include process startup; no host consumption is imputed.
    p=json.loads((ROOT/"examples/nonlinear-observation-model.json").read_text())["forge"]
    req=json.dumps({"forge":p,"evaluation":True,"budget":1000})
    result={}
    for root,key in ((path,"base"),(ROOT,"new"),(ROOT,"new"),(path,"base")):
        start=perf_counter_ns()
        completed=subprocess.run([sys.executable,"-m","frontier.harness","RESEARCH",req],cwd=root,
                                 capture_output=True,text=True,timeout=50,check=True)
        total=perf_counter_ns()-start
        data=json.loads(completed.stdout)
        assert data["status"]=="verified" and data["replay"]["accepted"]
        result.setdefault(key,[]).append({"status":data["status"],"work":data["work"],
               "wall_ns":total,"host_calls":data.get("host_calls"),"host_tokens":data.get("host_tokens")})
    assert result["base"][0]["work"]==result["new"][0]["work"]
    return result

def generated_horn_crosscheck(api):
    # Exploratory, NOT a second precommitted benchmark. Compare exact answers
    # against subset enumeration retaining cycles, alternative routes and zero costs.
    rng=random.Random(71618)
    report={"seed":71618,"cases":0,"reachable":0,"unreachable":0,"open":0}
    atoms=list("ABCDE")
    for ix in range(24):
        rules=[]
        for j in range(8):
            choices=rng.sample(atoms,rng.randrange(3))
            rules.append(dict(id=f"r{j}",premises=choices,conclusion=rng.choice(atoms),cost=rng.randrange(5)))
        p=dict(kind="minimum_horn_proof",hypotheses=["A"],goal="E",rules=rules)
        op=horn_oracle(p)["min"]
        r=api("RESEARCH",{"forge":p,"budget":10000,"evaluation":True})
        report["cases"]+=1
        report["reachable" if op is not None else "unreachable"]+=1
        if r["status"]=="open":
            report["open"]+=1
            continue
        check=api("VERIFY",{"forge":p,"certificate":r["certificate"]})
        assert check["accepted"] is True
        if op is None:
            assert r["status"]=="refuted"
        else:
            assert r["status"]=="verified" and r["certificate"]["receipt"]["cost"]==op
    return report

def audit(baseline=None):
    sys.path.insert(0,str(ROOT))
    from frontier.harness import invoke
    out={"lock_sha256":LOCK_SHA,"cases":[],"checks":{}}
    with TemporaryDirectory() as temp:
        def call(command,body):
            return invoke(command,body,root=temp)
        def verify(p,c):
            return call("VERIFY",{"forge":p,"certificate":c})
        for name,p,oracle in packets():
            r=call("RESEARCH",{"forge":p,"budget":10000,"evaluation":True})
            low=call("RESEARCH",{"forge":p,"budget":1,"evaluation":True})
            cert=r.get("certificate")
            row={"id":name,"oracle":oracle,"status":r["status"],"work":r["work"],"budget_1_status":low["status"],"budget_1_work":low["work"]}
            out["cases"].append(row)
            assert 0<=low["work"]<=1 and 0<=r["work"]<=10000, (name,"logical cap exceeded")
            if low.get("certificate"):
                assert verify(p,low["certificate"])["accepted"], (name,"invalid low-budget claim")
            if name=="unsupported-cycle":
                assert r["status"] in ("open","refuted"), (name,"circular proof accepted")
                if cert:
                    assert verify(p,cert)["accepted"] is True
                    falsemodel=deepcopy(cert);falsemodel["receipt"]["model"]=["H","V"]
                    assert not verify(p,falsemodel)["accepted"]
                    row["incompatible_model"]="rejected"
                continue
            assert cert and verify(p,cert)["accepted"] is True,(name,"no replayable certificate",r)
            if name=="delayed-error":
                assert r["status"]=="refuted" and cert["receipt"]["index"]==oracle["witness_index"]
            else:
                assert r["status"]=="verified",(name,r)
            if p["kind"]=="minimum_horn_proof":
                inn=cert["receipt"]
                cost=next((inn[k] for k in ("cost","proof_cost","upper_bound") if type(inn.get(k)) is int),None)
                assert cost==oracle["min"],(name,"incorrect cost",inn)
                row["certified_cost"]=cost
                tighter=deepcopy(cert);tighter["receipt"]["cost"]=cost-1;tighter["receipt"]["lower_bound"]=cost-1
                assert not verify(p,tighter)["accepted"],(name,"unsupported smaller optimum")
                dangling=deepcopy(cert);dangling["receipt"]["steps"]=["new_axiom"]
                assert not verify(p,dangling)["accepted"],(name,"self-authorized axiom")
                row["claimed_cheaper_proof_and_unsupplied_axiom"]="rejected"
            # Change contract even when the proof *text* from the old contract is available.
            pc=deepcopy(p)
            if p["kind"]=="recurrence_shortcut": pc["initial"][0]+=3
            else: pc["hypotheses"]=[]
            assert not verify(pc,cert)["accepted"],(name,"crossed target")
            # Binding must also withstand a party replacing the outer (public) digest.
            from frontier.forge.ir import digest
            rebased=deepcopy(cert);rebased["problem"]=digest(pc)
            if name!="delayed-error":
                rebind_inner=deepcopy(rebased)
                rebind_inner["receipt"]["problem"]=digest(pc)
                assert not verify(pc,rebind_inner)["accepted"],(name,"invalid mathematics after two metadata rebindings")
            if name!="delayed-error":  # changing the initial value could keep the false formula false
                assert not verify(pc,rebased)["accepted"],(name,"forged outer binding")
            corrupt=deepcopy(cert);corrupt["receipt"]={}
            assert not verify(p,corrupt)["accepted"]
            assert not verify(p,{"claimed":"verified","problem":digest(p)})["accepted"]
            row["mutated_checks"]="crossed goal, corrupt evidence and claim-only rejected"
            compact=call("FORGE ACCELERATE",{"forge":p,"budget":10000})
            assert type(compact.get("receipt")) is str and "certificate" not in compact
            assert compact.get("problem")==digest(p)
            resolved=call("FORGE ACCELERATE REPLAY",{"receipt":compact["receipt"],"include_certificate":True})
            assert resolved.get("accepted") is True and resolved["problem"]==p and resolved["certificate"]==cert
            assert resolved["insight"]==compact["insight"] and resolved["problem_id"]==digest(p)
            wrong=deepcopy(compact["insight"]); wrong["unsupported_general_theorem"]=True
            assert call("FORGE ACCELERATE REPLAY",{"receipt":compact["receipt"],"expected_insight":wrong})["accepted"] is False
            assert call("FORGE ACCELERATE REPLAY",{"receipt":compact["receipt"],"expected_problem":"0"*64})["accepted"] is False
            row["falsified_display_and_crossed_problem_id"]="rejected"
            assert not call("FORGE ACCELERATE REPLAY",{"receipt":"0"*64})["accepted"]
            assert not verify(p,compact)["accepted"]
            row["compact_replay"]="content id resolves correct problem and proof; standalone summary not a certificate"
            row["insight_returned_on_replay"]="insight" in resolved
        out["exploratory_horn"]=generated_horn_crosscheck(call)
        if baseline is not None:
            out["matched_legacy_control"]=baseline_compare(baseline)
            legacy_files=["logos/apodeixis.py","frontier/forge/proof.py","frontier/forge/engine.py"]
            legacy={f:sha256((ROOT/f).read_bytes()).hexdigest()==sha256((baseline/f).read_bytes()).hexdigest() for f in legacy_files}
            assert all(legacy.values()),legacy
            out["unchanged_legacy_kernels_from_supplied_base"]=legacy
    out["checks"]["notes"]="Only bounded typed contracts; no host model inference, token saving or universal insight claim."
    return out

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    data=json.dumps(audit(args.baseline.resolve() if args.baseline else None),indent=2)+"\n"
    if args.output: args.output.write_text(data)
    else: print(data,end="")

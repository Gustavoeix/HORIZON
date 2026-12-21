"""Frozen local scientific controls for the typed PRAXIS portfolio.

This is not an inference/host benchmark. Run --freeze before measuring.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from frontier.backend_portfolio import invoke_portfolio,replay_portfolio
from frontier.optional_math import invoke_backend

LOCK=Path(__file__).resolve().with_name("scientific_33_lock.json")
REPEATS=2
ARMS=("fixed","auto","quorum2","no_composition")
FIXED={"polynomial_gcd":"sympy","polynomial_common_gcd":"sympy","graph_distance":"networkx",
       "independent_set":"scipy","bounded_linear_witness":"z3","permutation_order":"gap"}

def mul(p,q):
    a=[0]*(len(p)+len(q)-1)
    for i,x in enumerate(p):
        for j,y in enumerate(q): a[i+j]+=x*y
    return a

def make_cases():
    cases=[]
    def add(i,f,d,k,e):
        cases.append(dict(id=i,family=f,request=d,decision=k,expected=e))
    for i,(f,a,b) in enumerate([([-1,1],2,3),([2,-3,1],4,5),([1]+[0]*10+[1],2,3)]):
        add(f"Q{i}","rational-polynomial",dict(operation="polynomial_gcd",a=mul(f,[a,1]),b=mul(f,[b,1])),
            "verified",dict(coefficients=[str(x) for x in f]))
    add("Q3","rational-polynomial",dict(operation="polynomial_gcd",a=[-1,1,2],b=[-2,3,2]),
        "verified",dict(coefficients=["-1/2","1"]))
    for i,(f,shifts) in enumerate([([-2,1],(3,4,5)),([1,0,1],(2,3,4,5))]):
        add(f"C{i}","common-polynomial",dict(operation="polynomial_common_gcd",polynomials=[mul(f,[a,1]) for a in shifts]),
            "verified",dict(coefficients=[str(x) for x in f]))
    add("G0","graph-witness",dict(operation="graph_distance",vertices=5,edges=[[0,1],[1,2],[2,3],[3,4]],source=0,target=4),
        "verified",dict(distance=4,path=[0,1,2,3,4]))
    add("G1","graph-witness",dict(operation="graph_distance",vertices=4,edges=[[0,1],[2,3]],source=0,target=3),
        "verified",dict(distance=None))
    add("G2","graph-witness",dict(operation="independent_set",vertices=5,edges=[[0,1],[1,2],[2,3],[3,4],[4,0]]),
        "verified",dict(maximum=2))
    add("L0","bounded-linear",dict(operation="bounded_linear_witness",lower=[0,0],upper=[4,4],
        rows=[["eq",[1,2],7],["le",[1,-1],0]]),"verified",dict(assignment=[1,3]))
    add("L1","bounded-linear",dict(operation="bounded_linear_witness",lower=[0],upper=[4],
        rows=[["eq",[2],3]]),"open_only",None)
    add("P0","finite-permutation",dict(operation="permutation_order",permutation=[2,3,1,5,4]),"verified",dict(order=6))
    return cases

def manifest():
    return dict(protocol="frontier-33-frozen-local-controls-v1",cases=make_cases(),arms=ARMS,repeats=REPEATS,
      budget={"seconds":12,"max_attempts":8},truth_labels="closed exact controls; no training",
      primary="independently reviewed exact correct closed outcomes; compare availability separately",
      ablation="no_composition disables the newly exposed compound operation and uses same fixed adapter otherwise",
      exclusions="No post-hoc exclusions. Unknown, unavailable and unsupported remain in the denominator.",
      ordering="rotate fixed arm order by case/replicate index",
      telemetry="end-to-end local wall only; tokens and model telemetry are null",
      interpretation="descriptive paired differences within finite fixtures; no significance or host inference claims")

def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def call(arm,c):
    d=dict(c["request"],seconds=12,max_attempts=8)
    op=d["operation"]
    if arm=="fixed":
        return invoke_portfolio(dict(d,backend="auto",allowed_backends=[FIXED[op]])) if op=="polynomial_common_gcd" else invoke_backend(dict(d,backend=FIXED[op]))
    if arm=="no_composition":
        return invoke_backend(dict(d,backend=FIXED[op]))
    return invoke_portfolio(dict(d,backend="auto" if arm=="auto" else "portfolio"))

def adjudicate(c,r):
    if r["status"]!="verified":
        return "abstained"
    expected=c["expected"]
    if expected is None:
        return "false_claim"
    e=r.get("evidence")
    # The path fixture has a unique route; a cycle's many optimal independent
    # sets are all valid. For the latter, check the actual vertices as well.
    if "maximum" in expected:
        try:
            v=e["witness"]; E={tuple(sorted(p)) for p in c["request"]["edges"]}
            valid=(type(v) is list and len(v)==len(set(v))==expected["maximum"]
                   and all(type(i) is int and 0<=i<c["request"]["vertices"] for i in v)
                   and not any(tuple(sorted((x,y))) in E for j,x in enumerate(v) for y in v[j+1:]))
            ok=e["maximum"]==expected["maximum"] and valid
        except (KeyError,TypeError):
            ok=False
    else:
        ok=e==expected
    return "correct" if ok else "false_claim"

def aggregate(rows):
    reps={}
    for repeat in range(REPEATS):
        line={}
        for arm in ARMS:
            sub=[r for r in rows if r["arm"]==arm and r["repeat"]==repeat]
            n=len(sub); y=sum(r["outcome"]=="correct" for r in sub)
            exact=[r["wall_seconds"] for r in sub if r["outcome"]=="correct"]
            line[arm]=dict(total=n,correct=y,false_claims=sum(r["outcome"]=="false_claim" for r in sub),
                abstained=n-y-sum(r["outcome"]=="false_claim" for r in sub),
                median_correct_wall_seconds=median(exact) if exact else None,
                wall_seconds_per_correct_total_cost=sum(r["wall_seconds"] for r in sub)/y if y else None)
        reps[str(repeat)]=line
    paired={}
    for k in ("auto","quorum2","no_composition"):
        base={(r["case"],r["repeat"]):r for r in rows if r["arm"]=="fixed"}
        comp={(r["case"],r["repeat"]):r for r in rows if r["arm"]==k}
        diffs=[]; delta=0; gained=0; lost=0
        for i,v in base.items():
            x=comp[i]; b=(v["outcome"]=="correct"); a=(x["outcome"]=="correct")
            delta+=a-b; gained+=a and not b; lost+=b and not a
            if a and b: diffs.append(x["wall_seconds"]-v["wall_seconds"])
        paired[k]=dict(correct_delta=delta,additional_correct=gained,fewer_correct=lost,
                       paired_wall_delta_seconds_on_common_correct=median(diffs) if diffs else None,
                       common_correct_run_pairs=len(diffs))
    return {"repeats":reps,"paired_vs_fixed":paired}

def check_tampering(c,r):
    receipt=r.get("receipt")
    if type(receipt) is not dict or c["request"]["operation"] not in ("polynomial_gcd","polynomial_common_gcd"):
        return None
    changed=deepcopy(receipt)
    changed["steps"][0]["checked"][0]["evidence"]["coefficients"]=["123","1"]
    substituted=deepcopy(c["request"])
    if "a" in substituted: substituted["a"][0]+=1
    else: substituted["polynomials"][0][0]+=1
    return dict(
        original_replayed=replay_portfolio(c["request"],receipt),
        false_claim_rejected=not replay_portfolio(c["request"],changed),
        other_input_rejected=not replay_portfolio(substituted,receipt),
    )

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze",action="store_true")
    args=p.parse_args()
    plan=manifest()
    d=digest(plan)
    if args.freeze:
        print(json.dumps({"manifest":plan,"sha256":d},indent=2))
        return
    frozen=json.loads(LOCK.read_text(encoding="utf-8"))
    if frozen["sha256"]!=d or digest(frozen["manifest"])!=d:
        raise ValueError("benchmark manifest does not match preregistered lock")
    rows=[]; controls=[]
    for rep in range(REPEATS):
        for i,c in enumerate(plan["cases"]):
            pivot=(rep+i)%len(ARMS)
            for arm in ARMS[pivot:]+ARMS[:pivot]:
                tic=perf_counter()
                answer=call(arm,c)
                wall=perf_counter()-tic
                rows.append(dict(repeat=rep,case=c["id"],family=c["family"],arm=arm,status=answer["status"],
                    outcome=adjudicate(c,answer),wall_seconds=wall,tokens=None,
                    attempts=answer.get("attempts")))
                if arm=="auto" and rep==0:
                    checked=check_tampering(c,answer)
                    if checked is not None: controls.append(dict(case=c["id"],**checked))
    files=[p for d in ("frontier","logos") for p in sorted((ROOT/d).glob("*.py"))]
    source=digest({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    print(json.dumps(dict(protocol_hash=d,source_hash=source,python=platform.python_version(),
        rows=rows,results=aggregate(rows),mathematical_negative_controls=controls,model="not invoked",tokens=None),indent=2))

if __name__=="__main__":
    main()


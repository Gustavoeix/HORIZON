"""Same API, inputs and logical budgets against a separately supplied baseline.

Run: python -B benchmarks/exact_kernel_efficiency.py --baseline PATH/TO/invent52.py
Optional --out FILE. No host/LLM, external dependencies, network or saved state.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import platform
import statistics
import time
from pathlib import Path


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m


def make_cases(ref):
    n=10
    mats={k:[[int(i==j) + (int(i==j+1) if k=="next" else int(i+1==j)) for j in range(n)] for i in range(n)] for k in ("next","previous")}
    x=[1]+[0]*(n-1);y=[0]*(n-1)+[1]
    A=[["1/2","2/3","-1/4","1/6"],["1/3","-3/2","1/7","3/5"],["1/2","-1/2","2","-3/5"],["1/4","3/8","3/2","1/2"]]
    full=ref.discover_actions(mats,x,y,budget=50000)
    assert full["status"]=="verified"
    bad=copy.deepcopy(full["certificate"]);bad["independent_suffixes"][-1]=[]
    return [
        ("sparse_integer_all_seeds","discover",(mats["next"],),dict(budget=50000),"verified"),
        ("dense_rational_all_seeds","discover",(A,),dict(budget=50000),"verified"),
        ("two_named_actions","discover_actions",(mats,x,y),dict(budget=50000),"verified"),
        ("valid_minimality_replay","verify_actions",(mats,x,y,full["certificate"]),{},True),
        ("singular_minimality_witness","verify_actions",(mats,x,y,bad),{},False),
        ("exhausted_search","discover_actions",(mats,x,y),dict(budget=450),"open")]


def run(base,candidate,repeats):
    assert repeats>=3
    old=module(base,"kernel_baseline");new=module(candidate,"kernel_candidate")
    rows=[]
    for name,method,args,kwargs,expected in make_cases(old):
        calls=[getattr(m,method) for m in (old,new)]
        result=[c(*args,**kwargs) for c in calls] # warm up both
        assert result[0]==result[1],name
        outcome=result[0] if isinstance(result[0],bool) else result[0]["status"]
        assert outcome==expected,(name,outcome)
        timings=[[],[]]
        for r in range(repeats):
            for i in ((0,1) if r%2==0 else (1,0)):
                tic=time.perf_counter_ns(); value=calls[i](*args,**kwargs);toc=time.perf_counter_ns()
                assert value==result[0],name
                timings[i].append(toc-tic)
        rows.append(dict(case=name,method=method,outcome=outcome,whole_output_equal=True,
                         logical_work=(result[0].get("work") if isinstance(result[0],dict) else None),
                         baseline_ns=timings[0],candidate_ns=timings[1],
                         ratio_of_medians=round(statistics.median(timings[0])/statistics.median(timings[1]),3)))
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    return dict(scope="bounded rational action kernel; no host comparison",python=platform.python_version(),
                platform=platform.system()+"/"+platform.machine(),clock="perf_counter_ns",tokens=None,
                alternating_order=True,repeats=repeats,baseline_sha256=digest(base),candidate_sha256=digest(candidate),rows=rows)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--out",type=Path);p.add_argument("--repeats",type=int,default=9)
    args=p.parse_args()
    result=run(args.baseline,Path(__file__).resolve().parents[1]/"frontier/forge/invent52.py",args.repeats)
    data=json.dumps(result,indent=2)+"\n"
    if args.out:args.out.write_text(data)
    else:print(data)

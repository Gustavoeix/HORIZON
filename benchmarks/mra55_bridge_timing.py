"""Optional wall-clock audit of the same fixed native deck. No host/model/token inference."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from statistics import median
from time import perf_counter_ns

from mra55_bridge_cost import ROOT, cases


def measure(tree,reps):
    sys.path.insert(0,str(tree))
    from frontier.forge.explore_routes import solve
    ps=cases()
    def batch():
        for _,p in ps:
            solve(p,budget=20000)  # public api includes replay; do not time only the search loop
    batch()
    start=perf_counter_ns()
    for _ in range(reps):
        batch()
    return (perf_counter_ns()-start)/reps/1_000_000


def paired(base,blocks,reps):
    samples=[]
    for i in range(blocks):
        row={}
        for name in (("baseline","candidate") if i%2==0 else ("candidate","baseline")):
            r=subprocess.check_output([sys.executable,"-B",str(Path(__file__).resolve()),
                "--worker",str(base if name=="baseline" else ROOT),"--reps",str(reps)],text=True)
            row[name]=round(float(r),3)
        samples.append(row)
    return dict(unit="milliseconds per 11 native solves including their replay, after untimed warmup",
                separate_processes=True,order="alternating AB/BA",batch_repeats=reps,
                host_inference=False,samples=samples,median_baseline=median(r["baseline"] for r in samples),
                median_candidate=median(r["candidate"] for r in samples))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker",type=Path);p.add_argument("--baseline",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--blocks",type=int,default=6);p.add_argument("--reps",type=int,default=3)
    a=p.parse_args()
    if a.worker:
        print(measure(a.worker.resolve(),a.reps))
    elif a.baseline:
        s=json.dumps(paired(a.baseline.resolve(),a.blocks,a.reps),indent=2)+"\n"
        if a.out:a.out.write_text(s,encoding="utf-8")
        else:print(s,end="")
    else:p.error("pass --baseline")

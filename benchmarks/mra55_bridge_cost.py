"""Compare native bridge work and independently checked receipts in two separate interpreters.

Usage: python benchmarks/mra55_bridge_cost.py --baseline /path/to/parent --out output.json
The predeclared cases are mechanical stress checks, not a blind mathematical benchmark.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def cases():
    from frontier.forge.explore_routes import solve
    def system(i, y=1):
        return {"matrix":[[2,0],[1,i]],"initial":[y,1],"observables":[[1,0]]}
    def problem(a,b):
        return {"kind":"observable_comparison","left":a,"right":b}
    def leaf(a,b):
        p=problem(a,b)
        c=solve(p, budget=50000)["certificate"]
        assert c is not None
        return {"problem":p,"certificate":c}
    def wrap(a,b,edges):
        return {"kind":"discovery_return_bridge","goal":problem(a,b),"evidence":edges}
    pool=[system(i) for i in range(65)]
    a,b,c=pool[:3]
    other=[system(i,-1) for i in range(65)]
    ps=[("single",wrap(a,b,[leaf(a,b)]))]
    for count in (8,32,64):
        edges=[leaf(a,t) for t in pool[1:count+1]]
        ps.append((f"fan_first_{count}",wrap(a,b,edges)))
        ps.append((f"fan_last_{count}",wrap(a,pool[count],edges)))
    chain=[leaf(x,y) for x,y in zip(pool,pool[1:])]
    ps.append(("chain_end",wrap(a,pool[-1],chain)))
    ps.append(("isolated_target",wrap(a,other[0],chain)))
    p=wrap(a,other[0],[*chain[:27],leaf(pool[5],other[5]),
        *(leaf(t,other[0]) for t in other[1:28])])
    ps.append(("countertransport",p))
    forg={"problem":problem(a,c),"certificate":leaf(a,b)["certificate"]}
    ps.append(("forged_shortcut_then_valid",wrap(a,c,[forg,*chain[:16]])))
    return ps


def run_worker(checkout):
    sys.path.insert(0,str(checkout))
    from frontier.forge.explore_routes import solve,verify
    from frontier.forge.ir import digest
    rows={}
    for name,p in cases():
        result=solve(p,budget=20000)
        rec=result["certificate"]
        verdict=verify(p,rec) if rec is not None else None
        if rec is not None:
            assert verdict["accepted"] is True
        rows[name]={"status":result["status"],"input":digest(p),"receipt":digest(rec),
                    "independent_replay":verdict["polarity"] if verdict else None,
                    "work":result["work"],"replayed_leaves":result["replayed_leaves"]}
    return rows


def run(base):
    def worker(tree):
        return json.loads(subprocess.check_output([sys.executable,"-B",str(Path(__file__).resolve()),
            "--worker",str(tree)],cwd=tree,text=True))
    a,b=worker(base),worker(ROOT)
    assert a.keys()==b.keys()
    results=[]
    for name in a:
        x,y=a[name],b[name]
        assert {k:v for k,v in x.items() if k!="work"}=={k:v for k,v in y.items() if k!="work"},name
        assert y["work"]<=x["work"],name
        results.append({"case":name,"input":x["input"],"receipt":x["receipt"],"status":x["status"],
            "replay":x["independent_replay"],"before":x["work"],"after":y["work"]})
    return {"metric":"instrumented bridge work; not tokens, time or total CPU",
            "baseline_module_sha256":hashlib.sha256((base/"frontier/forge/compose54.py").read_bytes()).hexdigest(),
            "cases":results,"total_before":sum(x["before"] for x in results),
            "total_after":sum(x["after"] for x in results),"identical_certificates":True}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline",type=Path);ap.add_argument("--out",type=Path);ap.add_argument("--worker",type=Path)
    args=ap.parse_args()
    if not args.baseline and not args.worker:ap.error("--baseline is required")
    data=run_worker(args.worker.resolve()) if args.worker else run(args.baseline.resolve())
    raw=json.dumps(data,indent=2)+"\n"
    if args.out:args.out.write_text(raw,encoding="utf-8")
    else:print(raw,end="")

"""Differentially check a fixed seeded deck of tiny rational maps and partial budgets."""
import argparse
import json
from pathlib import Path
from random import Random
import sys

from inquiry54_invariant_cost import KERNEL, ROOT, mod


def run(base):
    sys.path.insert(0,str(ROOT))
    a,b=mod(base/KERNEL,"parity54old"),mod(ROOT/KERNEL,"parity54new")
    rng=Random(530054)
    ndiscover=nreplay=0
    statuses={"verified":0,"open":0}
    for idx in range(100):
        n=1+idx%3; degree=1+idx%4
        exps=[(0,)*n]+[tuple(int(i==j) for j in range(n)) for i in range(n)]
        exps += [tuple(2*t for t in e) for e in exps[1:]]
        coeff=[-3,-2,-1,1,2,3,"-3/5","5/7","2/1"]
        terms=lambda:[[rng.choice(coeff),list(e)] for e in rng.sample(exps,rng.randrange(4))]
        maps={str(k):[terms() for _ in range(n)] for k in range(1+idx%2)}
        if idx%3==1:
            # Affine projection supplying an actual invariant, but not its certificate.
            for action in maps.values():action[-1]=[[1,list(exps[n])]]
        p={"kind":a.KIND,"variables":["v"+str(j) for j in range(n)],"maps":maps,"degree":degree}
        if idx%5==0:p["separate"]={"initial":[0]*n,"target":[1]*n}
        o=a.discover(p,100000)
        budgets={100000,0,max(0,o["work"]-1),o["work"]}
        for cap in sorted(budgets):
            r=a.discover(p,cap);s=b.discover(p,cap)
            if r!=s:raise AssertionError((idx,cap,r,s))
            ndiscover+=1
        statuses[o["status"]]+=1
        if o["certificate"] is not None:
            c=o["certificate"]
            rep=a.verify_bounded(p,c)
            for cap in sorted({0,max(0,rep["work"]-1),rep["work"],100000}):
                r=a.verify_bounded(p,c,cap);s=b.verify_bounded(p,c,cap)
                if r!=s:raise AssertionError((idx,cap,r,s))
                nreplay+=1
    return {"seed":530054,"maps":100,"discover_comparisons":ndiscover,
            "replay_comparisons":nreplay,"full_budget_outcomes":statuses,"all_equal":True}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline",type=Path,required=True)
    ap.add_argument("--out",type=Path)
    args=ap.parse_args();data=json.dumps(run(args.baseline.resolve()),indent=2)+"\n"
    if args.out:args.out.write_text(data)
    else:print(data,end="")

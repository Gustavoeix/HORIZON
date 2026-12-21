"""Matched mathematical and timing controls for the exact first-integral kernel.

Usage: python -B benchmarks/inquiry54_invariant_cost.py --baseline /path/to/old/checkout
The baseline is an unmodified release. Both CLI arms use the same frozen host
and dependency tree, differing only in the measured module; other edits cannot
create a spurious speedup. Cold process means cold interpreter, not cold disk.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
KERNEL = Path("frontier/forge/invariants53.py")
BASE_SHA = "a1923272d7ef49d178046645e76f4352769953b2a601f72832f2c9d81cc0917e"


def examples():
    v = json.loads((ROOT / "examples/forge53_vieta_invariant.json").read_text())["forge"]
    x = [[1,[1,0,0]]]; y = [[1,[0,1,0]]]; z = [[1,[0,0,1]]]
    t = [[2,[2,0,0]], [1,[1,1,0]], [-1,[0,2,0]], [1,[0,0,2]], [1,[0,0,0]]]
    dense = {"kind":v["kind"],"variables":["x","y","z"],"degree":4, "maps":{
        "a":[x+t,y+[[-a,e] for a,e in t], z+x],
        "b":[x+[[1,[0,1,1]]],y+[[-1,[0,1,1]]],z+[[1,[0,0,0]]]]},
        "separate":{"initial":[0,0,0],"target":[1,0,1]}}
    return v, dense


def mod(path, alias):
    spec = importlib.util.spec_from_file_location("frontier.forge."+alias,path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def cli(tree, command, packet):
    p = subprocess.run([sys.executable,"-B","-m","frontier.harness",command,"-"],
        input=json.dumps(packet),text=True,capture_output=True,check=True,cwd=tree,
        env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1","PYTHONHASHSEED":"0"},timeout=30)
    out=json.loads(p.stdout)
    out.pop("wall_seconds",None)
    return out


def run(base, repeats, tmp):
    if repeats < 3:
        raise ValueError("at least three repeats per scope")
    sys.path.insert(0,str(ROOT))
    old_path, new_path = base/KERNEL, ROOT/KERNEL
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(old_path)!=BASE_SHA:
        raise ValueError("specified baseline kernel is not the published baseline")
    before, after=mod(old_path,"cost54base"),mod(new_path,"cost54new")
    trees=[tmp/"before",tmp/"after"]
    # Copy the historical host in both arms, isolating cost of this kernel only.
    for tree in trees:
        tree.mkdir()
        for name in ("frontier","logos","nous","knowledge"):
            shutil.copytree(base/name,tree/name,ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(new_path,trees[1]/KERNEL)
    v,dense=examples()
    near=copy.deepcopy(v);near["separate"]["target"]=[0,0,0]
    bad=copy.deepcopy(before.discover(v)["certificate"])
    bad["invariants"][0][-1][0]=2
    good=before.discover(v)["certificate"]
    cases=[("cubic_vieta","research",v,100000,None,"verified"),
           ("dense_quartic","research",dense,100000,None,"verified"),
           ("nonseparating","research",near,100000,None,"open"),
           ("exhausted","research",dense,50,None,"open"),
           ("independent_replay","verify",v,None,good,True),
           ("forged_coefficient","verify",v,None,bad,False)]
    records=[]
    for name,op,p,budget,cert,expected in cases:
        search=op=="research"
        if search:
            payload={"forge":p,"evaluation":True,"budget":budget}
        else:
            payload={"forge":p,"certificate":{"kind":"forge_extensible_discovery/1",
                "problem":cert["source"],"receipt":cert}}
        cmd="FRONTIER RESEARCH" if search else "FRONTIER VERIFY"
        for scope in ("warm_kernel","cold_cli"):
            timings=[[],[]]
            canonical=None
            batch=6 if scope=="warm_kernel" else 1
            for r in range(-1,repeats):
                for i in ((0,1) if r%2==0 else (1,0)):
                    m=(before,after)[i]
                    start=perf_counter_ns()
                    for _ in range(batch):
                        if scope=="cold_cli": result=cli(trees[i],cmd,payload)
                        elif search: result=m.discover(p,budget)
                        else: result=m.verify_bounded(p,cert)
                    elapsed=perf_counter_ns()-start
                    actual=result["status"] if search else result["accepted"]
                    if actual!=expected or (canonical is not None and result!=canonical):
                        raise AssertionError((name,scope,result,canonical))
                    canonical=result
                    if r>=0:timings[i].append(elapsed//batch)
            med=[int(statistics.median(t)) for t in timings]
            records.append({"case":name,"scope":scope,"outcome":expected,"batch_size":batch,
                "logical_work":canonical.get("work"),"old_median_ns":med[0],"new_median_ns":med[1],
                "ratio_old_over_new":round(med[0]/med[1],3),"raw_ns_each":timings,
                "stable_output_equal":True})
    return {"baseline_kernel_sha256":sha(old_path),"candidate_kernel_sha256":sha(new_path),
        "python":platform.python_version(),"repeats":repeats,"warmups_per_arm":1,
        "cold_definition":"fresh CLI interpreter and its isolated worker, ambient OS caches",
        "warm_definition":"same isolated kernel functions in one Python interpreter, no output cache",
        "notes":"Within-host single-kernel ablation; not token usage or host-only comparison.",
        "records":records}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline",required=True,type=Path)
    parser.add_argument("--repeats",type=int,default=7)
    parser.add_argument("--out",type=Path)
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:result=run(a.baseline.resolve(),a.repeats,Path(d))
    text=json.dumps(result,indent=2)+"\n"
    if a.out:a.out.write_text(text)
    else:print(text,end="")

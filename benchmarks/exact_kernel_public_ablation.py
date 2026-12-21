"""Within-host component ablation using the actual FRONTIER RESEARCH/VERIFY commands."""
import argparse
import copy
import hashlib
import json
import platform
import shutil
import tempfile
import statistics
import sys
import time
from pathlib import Path
from unittest.mock import patch

from exact_kernel_efficiency import make_cases, module

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from frontier.harness import invoke
from frontier import forge_runtime


def run(base,repeats,temp):
    assert repeats>=3
    candidate=ROOT/"frontier/forge/invent52.py"
    kernels=[module(base,"old_kernel"),module(candidate,"new_kernel")]
    roots=[temp/"old",temp/"new"]
    # The actual worker is launched with Python -I, so changing sys.modules in
    # the parent would benchmark the same kernel twice. Give each worker its
    # own frozen package tree, differing only in the exact action kernel.
    roots[1].mkdir()
    shutil.copytree(ROOT/"frontier",roots[1]/"frontier",ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(roots[1],roots[0])
    shutil.copyfile(base,roots[0]/"frontier/forge/invent52.py")
    for root in roots:
        for name in ("logos","nous","knowledge"):
            (root/name).symlink_to(ROOT/name,target_is_directory=True)
    # Reuse the *same* problem as the direct, fixed test so no parameter is tuned on timings.
    _,_,(m,x,y),kw,_=make_cases(kernels[0])[2]
    f={"kind":"action_recurrence","actions":m,"seed":x,"observation":y}
    data={"forge":f,"evaluation":True,"budget":kw["budget"]}
    cert=invoke("FRONTIER RESEARCH",data)["certificate"]
    bad=copy.deepcopy(cert);bad["receipt"]["independent_suffixes"][-1]=[]
    suite=[("synthesis","FRONTIER RESEARCH",data,"verified"),
           ("independent_replay","FRONTIER VERIFY",dict(forge=f,certificate=cert),True),
           ("rejected_certificate","FRONTIER VERIFY",dict(forge=f,certificate=bad),False),
           ("budget_exhaustion","FRONTIER RESEARCH",dict(data,budget=450),"open")]
    rows=[]
    for name,cmd,packet,expected in suite:
        timings=[[],[]];stable=None
        for r in range(-1,repeats): # -1 is public warm-up; not measured
            for i in ((0,1) if r%2==0 else (1,0)):
                with patch.object(forge_runtime,"ROOT",roots[i]):
                    tic=time.perf_counter_ns();res=invoke(cmd,packet);toc=time.perf_counter_ns()
                assert res.get("status",res.get("accepted"))==expected
                comparable={k:v for k,v in res.items() if k!="wall_seconds"}
                if stable is not None: assert comparable==stable,(name,comparable,stable)
                stable=comparable
                if r>=0:timings[i].append(toc-tic)
        rows.append(dict(case=name,command=cmd,budget=packet.get("budget"),outcome=expected,
                         stable_output_equal=True,logical_work=stable.get("work"),
                         baseline_ns=timings[0],candidate_ns=timings[1],
                         ratio_of_medians=round(statistics.median(timings[0])/statistics.median(timings[1]),3)))
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    return dict(scope="public command ablation including isolated worker startup: only exact action kernel exchanged",
                warmup_per_arm=1,repeats=repeats,python=platform.python_version(),tokens=None,
                baseline_sha256=digest(base),candidate_sha256=digest(candidate),rows=rows)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--repeats",type=int,default=9);p.add_argument("--out",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        payload=json.dumps(run(args.baseline,args.repeats,Path(d)),indent=2)+"\n"
    if args.out:args.out.write_text(payload)
    else:print(payload)

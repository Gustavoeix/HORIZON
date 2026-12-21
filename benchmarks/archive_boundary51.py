"""Reproduce cold structured-route resource measurements; never invokes a model.

Run from the current checkout:
  python -B benchmarks/archive_boundary51.py /path/to/checkout-at-0ff5c4e
Every pair uses the exact same JSON and budget; alternating order limits order bias.
Median wall time includes parent+worker, CLI I/O and OS scheduling (not token counts).
"""
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parents[1]


def packet():
    return json.loads((HERE/"examples/forge51-cross-domain-scalar.json").read_text())["forge"]


TRACE="""import json,os,sys
archive=set()
def obs(k,a):
 if k=='open' and isinstance(a[0],str) and '/knowledge/' in a[0]:archive.add(a[0])
sys.addaudithook(obs)
from frontier.forge.engine import research,verify
d=json.load(sys.stdin);r=research(d['forge'],budget=d['budget']);assert verify(d['forge'],r['certificate'])['accepted']
print(json.dumps({'archive_files':[{'file':os.path.basename(p),'size':os.stat(p).st_size} for p in sorted(archive)],
 'providers_imported':sorted(set(sys.modules)&{'frontier.forge.'+m for m in ['creative','reform51','algorithms51','learning51','observations']})}))
"""


def run(old, pairs=5):
    data=json.dumps({"forge":packet(),"budget":100,"evaluation":True})
    choices=(Path(old).resolve(),HERE); logs=[[],[]]; certificate=None
    for i in range(pairs):
        for j in ((0,1) if i%2==0 else (1,0)):
            before=perf_counter_ns()
            r=subprocess.run([sys.executable,"-B","-m","frontier.harness","FRONTIER RESEARCH","-"],
                             input=data,text=True,capture_output=True,cwd=choices[j],check=True)
            elapsed=perf_counter_ns()-before
            out=json.loads(r.stdout)
            if out["status"]!="verified" or not out["result"]["holds"]:
                raise ValueError("comparison failed: "+str(out.get("reason")))
            if certificate is None:certificate=out["certificate"]
            if out["certificate"]!=certificate:raise ValueError("changed certificate")
            logs[j].append(elapsed)
    counts=[json.loads(subprocess.run([sys.executable,"-B","-c",TRACE],cwd=p,
               input=data,text=True,capture_output=True,check=True).stdout) for p in choices]
    from platform import python_version
    return {"problem":"matched boundary probability and decision error","data_sha256":sha256(data.encode()).hexdigest(),
            "python":python_version(),"paired_cold_processes_per_version":pairs,"replay":"identical positive certificate, direct replay in both trees",
            "versions":[{"label":k,"wall_ns":ts,"median_wall_ns":int(median(ts)),**c} for k,ts,c in zip(("0ff5c4e","refactor"),logs,counts)],
            "tokens":None,"scope":"Local measurement. Distinct touched historical files (not exact OS I/O bytes); no model involvement."}


if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),indent=2))

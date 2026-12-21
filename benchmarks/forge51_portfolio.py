"""Reproduce portfolio ablations on deterministic development tasks, no host calls.

Run: python -B -m benchmarks.forge51_portfolio
Efficiency is a paired comparison over all 24 input orders, not 24 new tasks.
"""
from itertools import permutations
from pathlib import Path
import json
from statistics import median
from frontier.forge.allocation51 import run
from frontier.forge.ir import digest
ROOT=Path(__file__).resolve().parents[1]

def main():
    source=json.loads((ROOT/"examples/forge51_portfolio.json").read_text())["jobs"]
    rows=[]
    for budget in (24,48,64,96,128):
        data={p:[] for p in ("adaptive","fifo")}; better=equal=worse=0
        for index,jobs in enumerate(permutations(source)):
            scores={}
            for policy in (("adaptive","fifo") if index%2==0 else ("fifo","adaptive")):
                r=run(dict(jobs=list(jobs),budget=budget,quantum=4,policy=policy));m=r["metrics"]
                solved=sum(v["status"]=="verified" for v in r["results"].values())
                data[policy].append((solved,m["logical_charged"],m["wall_ns"],m["cpu_ns"]))
                scores[policy]=solved
            if scores["adaptive"]>scores["fifo"]: better+=1
            elif scores["adaptive"]==scores["fifo"]: equal+=1
            else: worse+=1
        summary={p:dict(verifications=sum(x[0] for x in d),logical_units=sum(x[1] for x in d),
                        median_local_wall_ns=int(median(x[2] for x in d)),median_local_cpu_ns=int(median(x[3] for x in d))) for p,d in data.items()}
        rows.append(dict(budget=budget,adaptive_win_tie_loss=[better,equal,worse],**summary))
    dup=[{"id":str(i),"packet":source[1]["packet"]} for i in range(6)]
    r=run(dict(jobs=dup,budget=256)); m=r["metrics"]
    no=run(dict(jobs=dup,budget=256,reuse=False))["metrics"]
    resumed=run(dict(resume=r["checkpoint"],budget=1))["metrics"]
    out={"scope":"Four previously published development tasks, all input permutations. Not held out. Observations within one Python process; median clocks machine-dependent, not tokens.",
         "source_digest":digest(source),"rows":rows,
         "six_aliases":{"with_reuse_calls":m["search_calls"],"without_reuse_calls":no["search_calls"],
                        "with_reuse_work":m["logical_charged"],"without_reuse_work":no["logical_charged"],
                        "expanded_input_bytes":m["flat_job_bytes"],"factored_catalog_bytes":m["packed_catalog_bytes"],
                        "resume_search_calls":resumed["search_calls"],"resume_boundary_replays":resumed["boundary_replays"]},
         "host_tokens":None,"host_comparison":"not measured"}
    print(json.dumps(out,indent=2))
if __name__=="__main__": main()

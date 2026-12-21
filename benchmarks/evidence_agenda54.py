"""Reproduce scheduler ablation with two non-overlapping workload conditions.

Run from the repository root: python -B -m benchmarks.evidence_agenda54
Existing native example proofs provide incoming receipts, not newly solved
mathematics. Offline construction is identical for the two compared arms.
"""
import json
from pathlib import Path
from frontier.forge import engine
from frontier.forge.schedule54 import run

ROOT = Path(__file__).resolve().parents[1]
def load(name):
    return json.loads((ROOT/"examples"/("forge51_"+name+".json")).read_text())["forge"]
def job(i, p, **opts):
    return dict(id=i,problem=p,**opts)

def benchmark():
    p,q,v,w=(load(x) for x in ("evolved_context","incidence_walk","nested_termination","contextual_rewrite"))
    pc=engine.research(p,budget=100)["certificate"]
    qc=engine.research(q,budget=100)["certificate"]
    bad=dict(pc,receipt={})
    cases={"mixed_evidence":[job("search_word",p),job("search_incidence",q),job("word_receipt",p,certificate=pc),
            job("incidence_receipt",q,certificate=qc),job("crossed",v,certificate=pc),job("bad",p,certificate=bad),
            job("same_bad",p,certificate=bad),job("conditional",v,requires=["word_receipt"]),
            job("bad_premise",w,requires=["bad"])],
           "no_reusable_evidence":[job("word",p),job("incidence",q),job("termination",v),job("context",w)],
           "underfunded":[job("search_word",p),job("search_incidence",q),job("word_receipt",p,certificate=pc),
            job("incidence_receipt",q,certificate=qc),job("termination",v,requires=["word_receipt"])]}
    out={}
    for name,jobs in cases.items():
        cap=22 if name=="underfunded" else 300
        out[name]={"budget":cap}
        for policy in ("declared","adaptive"):
            r=run(dict(policy=policy,jobs=jobs,budget=cap))
            out[name][policy]={"metrics":r["metrics"],
                                "status":{k:v["status"] for k,v in r["results"].items()}}
        if name!="underfunded":
            assert out[name]["adaptive"]["status"]==out[name]["declared"]["status"]
    return out

if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2))

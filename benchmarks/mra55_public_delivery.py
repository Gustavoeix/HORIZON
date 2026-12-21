"""Reproduce native compact output and receipt equivalence, not provider tokens."""
from json import dumps
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from frontier.harness import invoke


def chain(n):
    return {"kind":"minimum_horn_proof","hypotheses":["s0"],"goal":f"s{n}",
            "rules":[{"id":f"r{i}","premises":[f"s{i}"],"conclusion":f"s{i+1}","cost":2} for i in range(n)]}


def run(n=70):
    p=chain(n)
    rows={"full":[],"compact":[]}
    with TemporaryDirectory() as tmp:
        for i in range(7):
            for a in ("compact","full") if i%2 else ("full","compact"):
                start=perf_counter_ns()
                x=invoke("FORGE ACCELERATE",{"forge":p,"budget":10000,"detail":a},tmp)
                elapsed=perf_counter_ns()-start
                assert x["status"]=="verified" and x["insight"]["cost"]==n*2
                size=len(dumps(x,ensure_ascii=True,separators=(",",":")).encode("ascii"))
                rows[a].append((size,elapsed))
                if a=="compact":saved=x
                else:full=x
        rr=invoke("FORGE ACCELERATE REPLAY",
                  {"receipt":saved["receipt"],"expected_problem":saved["problem"],
                   "expected_insight":saved["insight"],"include_certificate":True},tmp)
        assert rr["accepted"] and rr["certificate"]==full["certificate"] and rr["insight"]==full["insight"]
    print(dumps({"scope":"70-rule conditional proof; byte count of JSON; no provider calls",
                 "proof_cost":2*n,
                 "same_proof_and_insight":True,
                 "wall_ns":{k:[t for _,t in v] for k,v in rows.items()},
                 "median_wall_ns":{k:int(median(t for _,t in v)) for k,v in rows.items()},
                 "median_bytes":{k:int(median(s for s,_ in v)) for k,v in rows.items()},
                 "tokens":None},indent=2))


if __name__=="__main__":
    run()

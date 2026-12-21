"""Matched public-command timing for the same ready-to-run plan."""
from statistics import median
from time import perf_counter_ns
import json

from examples.inquiry54_erdos60 import spec_paths
from frontier.harness import invoke


def main():
    spec, routes = spec_paths()
    plan = routes + [{"action":"test","route":r} for r in ("keep_witnesses","keep_witnesses")]
    trials={"serial":[],"batch":[]}
    tails={}
    for i in range(7):
        for m in (("serial","batch") if i%2 else ("batch","serial")):
            t=perf_counter_ns()
            if m=="batch":
                out=invoke("FORGE INQUIRY BATCH",{"spec":spec,"proposals":plan,"budget":20000})
                cp=out["checkpoint"]
            else:
                cp=None
                for p in plan:
                    out=invoke("FORGE INQUIRY",{"spec":spec,"proposal":p,"checkpoint":cp,"budget":20000})
                    cp=out["checkpoint"]
            trials[m].append(perf_counter_ns()-t)
            tails[m]=cp
        assert tails["serial"]==tails["batch"], "different checkpoint"
    assert invoke("FORGE INQUIRY VERIFY",{"spec":spec,"checkpoint":tails["batch"]})["accepted"]
    print(json.dumps({"scope":"five fixed proposals, identical replayable checkpoint; no live model",
                      "calls":{"serial":len(plan),"batch":1},
                      "wall_ns":trials,
                      "median_ns":{k:int(median(v)) for k,v in trials.items()},
                      "provider_tokens":None},indent=2))


if __name__=="__main__":
    main()

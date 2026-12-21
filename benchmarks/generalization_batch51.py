"""Paired native worker timing of the same already-planned proposals."""
import json
from statistics import median
from time import perf_counter_ns
from frontier.harness import invoke
from frontier.forge.dialogue52 import drive
from examples.forge51_host_feedback import SPEC, proposals


def fixed_plan():
    order = []
    def collect(req):
        p = proposals(req)
        if p is not None:
            order.append(p)
        return p
    out = drive(SPEC, collect)
    return order, out["checkpoint"]


def run():
    plan, expected = fixed_plan()
    records = {"serial": [], "batch": []}
    for i in range(7):
        for k in (("serial","batch") if i % 2 else ("batch","serial")):
            t = perf_counter_ns()
            if k == "batch":
                out = invoke("FORGE EXPLORE BATCH",{"spec":SPEC,"proposals":plan})
                cp = out["checkpoint"]
                assert out["proposal_dispatches"] == len(plan) and out["host_calls"] == 0
            else:
                cp = None
                for proposal in plan:
                    cp = invoke("FORGE EXPLORE", {"spec": SPEC, "proposal":proposal,"checkpoint":cp})["checkpoint"]
            assert cp == expected
            records[k].append(perf_counter_ns()-t)
    assert invoke("FORGE EXPLORE VERIFY", {"spec":SPEC,"checkpoint":expected})["accepted"]
    print(json.dumps({"scope":"one fixed native four-proposal sequence, identical checkpoint",
                      "worker_starts":{"serial":len(plan),"batch":1},
                      "wall_ns":records,
                      "median_wall_ns":{k:int(median(v)) for k,v in records.items()},
                      "host_calls":0,"host_tokens":None},indent=2))


if __name__ == "__main__":
    run()

"""Reproduce scoped proof-macro discovery/transfer. Run from the repo root:
python -B -m examples.forge55_macro_transfer
"""
import json
from frontier.forge.macros55 import KIND, APPLY_KIND, discover, verify


def example():
    # For fixed arbitrary real numbers, each rule encodes a familiar implication.
    # FORGE verifies entailment under these rules, not the general real-analysis library.
    source = {"kind":KIND, "hypotheses":[], "goals":[], "rules":[]}
    for j,(x,y,z) in enumerate([(2,3,5),(5,2,3),(7,4,2),(3,6,4)]):
        f,g,h = (f"|{v}{j}|≤{k}" for v,k in zip("fgh",(x,y,z)))
        a,b,c = f"|f{j}g{j}|≤{x*y}", f"|f{j}g{j}h{j}|≤{x*y*z}", f"|f{j}g{j}h{j}|<{x*y*z+1}"
        source["hypotheses"].extend([f,g,h]);source["goals"].append(c)
        for k,(body,head) in enumerate([([f,g],a),([a,h],b),([b],c)]):
            source["rules"].append({"id":f"bound.{j}.{k}","premises":body,"conclusion":head})
    trained = discover(source)
    assert trained["status"] == "verified"
    assert verify(source,trained["certificate"])["accepted"]
    target = {"kind":APPLY_KIND, "operator":trained["certificate"]["operator"],
              "hypotheses":["a≤b","b≤c","c≤d"], "goal":"not(d<a)",
              "rules":[{"id":"compose_left","premises":["a≤b","b≤c"], "conclusion":"a≤c"},
                       {"id":"compose_right","premises":["c≤d","a≤c"],"conclusion":"a≤d"},
                       {"id":"order_law","premises":["a≤d"], "conclusion":"not(d<a)"}]}
    applied = discover(target)
    assert applied["status"] == "verified"
    replay = verify(target, applied["certificate"])
    assert replay["accepted"]
    return {"training":trained["metrics"], "mining_work_units":trained["work"],
            "held_out_application_work_units":applied["work"],
            "operator":trained["certificate"]["operator"], "held_out_replay":replay}


if __name__ == "__main__":
    print(json.dumps(example(),ensure_ascii=False,sort_keys=True,indent=2))

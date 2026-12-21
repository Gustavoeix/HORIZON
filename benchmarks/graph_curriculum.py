"""Paired frozen curriculum control for the opt-in LOGOS DAG policy.
Run python -B benchmarks/graph_curriculum.py. No model calls or corpus.
"""
import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from logos.graph_policy import KEY
from logos.morphe import key
from logos.paideia import replay
from logos.zetesis import run

# This generator and training order are fixed before either arm is evaluated.
# Operators not actually invoked never receive training labels.
def arithmetic(family, op, i, valid):
    a=[op,"x",i]
    b=a if valid else [op,"x",i+1]
    return dict(family=family,goal=["eq",a,b],objects={"x":"Z"},
                operators=["deduce","refute"])


def boolean(family, i, valid):
    p=["implies","p","g"]
    extra=[["implies","g","q"]] if i % 2 else [["implies","q","g"]]
    target="g" if valid else "unused"
    ctx=["p",p] if family=="lesson_implication" else [["and","p","q"],p,*extra]
    for j in range(i):
        ctx.append(["implies","p","u"+str(j)])
    return dict(family=family,goal=target,context=ctx,
                objects=dict.fromkeys(["p","g","q","unused",*[f"u{j}" for j in range(i)]],"Bool"),
                operators=["deduce","sat"])


def cases():
    lessons=[arithmetic("lesson_addition","add",i,v) for i in (0,2,5,9,17,33) for v in (True,False)]
    lessons += [boolean("lesson_implication",i,v) for i in (0,1,2,3,4,5) for v in (True,False)]
    tests=[arithmetic("evaluation_product","mul",i,v) for i in (3,6,12,21) for v in (True,False)]
    tests += [boolean("evaluation_conjunction",i,v) for i in (1,2,3,4) for v in (True,False)]
    return lessons, tests


def report():
    lessons, tests=cases()
    training_budget,evaluation_budget=80,12
    frozen_inputs=key([lessons,tests,training_budget,evaluation_budget])
    assert not {d["family"] for d in lessons}&{d["family"] for d in tests}
    m={}
    events=[]
    for d in lessons:
        for op in d["operators"]:
            trial=run(dict(d,operators=[op],graph_policy=True),m,"LEARNING",training_budget,0)
            events.extend(trial["events"])
    assert key(m)==key(replay(events)), "deterministic policy replay"
    frozen_policy=key(m)
    rows=[]
    for i,d in enumerate(tests):
        for ablate in (["graph_policy"],[]):
            req=dict(d,graph_policy=True,ablate=ablate,evaluation=True,
                     weights=dict(time=0.,risk=0.,explore=0.))
            frozen=deepcopy(m)
            out=run(req,frozen,"ADAPTIVE",evaluation_budget,0)
            assert key(frozen) == frozen_policy
            actions=[e["action"] for e in out["events"]]
            verified=False
            if out["status"] in ("proved","refuted","maximum"):
                cert=out["attempts"][-1]
                proof=run(dict(req,certificate=cert),frozen,"CERTIFICATION",evaluation_budget,0)
                verified=proof["status"]==out["status"]
                assert verified
            work=sum(e["cost"] for e in out["events"])
            assert work <= evaluation_budget
            rows.append(dict(case=i,arm="legacy" if ablate else "dag",status=out["status"],actions=actions,
                             verified=verified,work=work,
                             first_closure=verified and len(actions)==1))
    stats={}
    for a in ("legacy","dag"):
        xs=[r for r in rows if r["arm"]==a]
        stats[a]=dict(n=len(xs),verified=sum(r["verified"] for r in xs),
                      first_closure=sum(r["first_closure"] for r in xs),
                      charged_work=sum(r["work"] for r in xs))
    return dict(input_digest=frozen_inputs,lesson_cases=len(lessons),lesson_attempts=len(events),
                accepted_unique_graph_updates=m.get(KEY,{}).get("n",0),
                evaluation_budget=evaluation_budget,policy_frozen=True,stats=stats,rows=rows)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--summary",action="store_true")
    result=report()
    if parser.parse_args().summary:
        result.pop("rows")
    print(json.dumps(result,indent=2,sort_keys=True))

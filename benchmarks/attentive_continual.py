"""Run fixed proof-audited attention and intermission controls (CPU Torch)."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from frontier.harness import invoke
from logos.morphe import key
from tests.test_attentive_continual import inputs,row


def report():
    import torch
    torch.set_num_threads(1)
    tr,cal,ev=inputs()
    budget=12
    commands=lambda op,**data:invoke("FRONTIER "+op,data)
    learned=commands("ATTENTION TRAIN",records=tr,budget=budget,epochs=5)
    model=learned["model"]
    fitted=commands("ATTENTION CALIBRATE",model=model,records=cal,budget=budget)
    f=commands("ATTENTION EVALUATE",model=model,calibration=fitted,records=ev,budget=budget)
    out=commands("ATTENTION PREDICT",model=model,calibration=fitted,
                 case=ev[-1]["case"],budget=budget)
    stage=commands("CONTINUAL STAGE",mission="seed",records=tr,calibration=cal,
                   retention=ev[:2],budget=budget,epochs=2)
    base=commands("CONTINUAL ACCEPT",staged=stage,expected_stage=stage["id"],bootstrap=True)["checkpoint"]
    new=[row("second-arithmetic",dict(goal=["eq",["sub","x",1],["sub","x",1]],objects={"x":"Z"})),
         row("second-arithmetic",dict(goal=["eq",["sub","x",1],["add","x",1]],objects={"x":"Z"}))]
    candidate=commands("CONTINUAL STAGE",previous=base,mission="round2",records=new,
                       calibration=cal,retention=ev[2:],budget=budget,epochs=2)
    acceptance=commands("CONTINUAL ACCEPT",previous=base,staged=candidate,expected_stage=candidate["id"])
    return dict(torch=torch.__version__,budget=budget,problem_hash=key([tr,cal,ev,new,budget]),
                training=learned["report"],calibration={k:fitted[k] for k in ("rows","novelty","conformal")},
                evaluation=f,explicit_ood=out["reason"],
                intermission=dict(status=acceptance["status"],retention=acceptance["report"],
                                  prior_hash_unchanged=acceptance["checkpoint"]["id"]==base["id"]))


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))

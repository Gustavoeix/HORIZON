"""Designed Boolean mechanism control, not a scientific win over A*."""
import json
from frontier.harness import invoke

def run():
    train=[dict(family="support",objects={"p":"Bool"},goal=["or","p",True]),
           dict(family="support",objects={"p":"Bool"},goal=["or",False,["implies","p","p"]])]
    holdout=[dict(family="nested",objects={"q":"Bool"},goal=["or",["and","q","q"],True]),
             dict(family="nested",objects={"q":"Bool"},goal=["or","q",["and",True,True]])]
    r=invoke("RL TRAIN",dict(cases=train,epochs=32))
    t=invoke("RL EVAL",dict(cases=holdout,policy=r["policy"]))
    return {"training":{k:v for k,v in r.items() if k!="policy"},"test":t,
            "interpretation":"Two deliberately structured controls, plus a real A* reference; no model host was used."}

if __name__=="__main__":
    print(json.dumps(run(),indent=2))

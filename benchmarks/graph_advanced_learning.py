"""Offline deterministic proof-learning control; requires optional CPU torch."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from logos.core import parse
from logos.graph_learning import _Net, adapt, contrastive, distill, meta_init, student_scores, verify_twins
from logos.graph_policy import DIMS, encode, scores
from logos.morphe import key
from logos.zetesis import run


def formula(context,goal):
    return dict(objects=dict.fromkeys(("p","q","r"),"Bool"),context=context,goal=goal)


def corpus():
    pq=["implies","p","q"]; qr=["implies","q","r"]; pr=["implies","p","r"]
    direct=[
        [formula(["p",pq],"q"),formula([["and","p",True],pq],"q"),formula([pq],"q")],
        [formula(["q",qr],"r"),formula(["q",qr],["and","r",True]),formula([qr],"r")],
    ]
    split=[
        [formula([["or","p","q"],pr,qr],"r"),
         formula([["or","q","p"],pr,qr],["and",True,"r"]),
         formula([["or","p","q"],pr],"r")],
        [formula([["and","p","q"],qr],"r"),
         formula([["and","q","p"],qr],["and","r",True]),
         formula([["or","p","q"],qr],"r")],
    ]
    lesson1=[(d,a) for d in [formula([["and","p","q"]],"p"),formula(["r"],"q")]
             for a in ("deduce","finite")]
    lesson2=[(d,a) for d in [formula(["q",qr],"r"),formula(["p"],"r")]
             for a in ("deduce","finite")]
    # Adaptation support differs from both pretraining and final queries.
    adapt_support=[(d,a) for d in [formula(["p",pr],"r"),formula(["r"],"p")]
                   for a in ("deduce","finite")]
    queries=[formula([["and","p",True],pq],"q"),
             formula([["and","q","p"],qr],"r"),
             formula([["or","p","q"],pr],"r"),
             formula([["or","p","q"],qr,pr],"r"),
             formula([["or","p","q"]],"r"),
             formula([["or","p","q"],qr],"r")]
    return direct,split,lesson1,lesson2,adapt_support,queries


def report():
    import torch
    torch.set_num_threads(1)
    extras,held,s1,s2,s3,queries=corpus()
    spec=key([extras,held,s1,s2,s3,queries,16,64])
    assert not {parse(q).id for q,_ in s1+s2+s3}&{parse(q).id for q in queries}
    enhanced,contr=contrastive({},extras,epochs=8)
    geometry={}
    # Only the training triplets backpropagate. The exact untouched triplets
    # below measure embedding separation, not success at solving a new theorem.
    for label,p in (("seed",{}),("trained",enhanced)):
        net=_Net(p)
        with torch.inference_mode():
            vals=[]
            for triplet in held:
                a,b,c=(net.hidden(x)[:DIMS] for x in verify_twins(triplet))
                vals.append(float(((a-c).square().mean()-(a-b).square().mean())))
        geometry[label]=vals
    meta=meta_init(enhanced,[s1,s2],inner=4)
    adapted=adapt(meta,s3,epochs=4)
    student,dist=distill(adapted,s3+s2,s1+s2,epochs=8)
    frozen=[key(p) for p in (enhanced,meta,adapted,student)]
    outcomes={}
    for label,policy in (("meta_initialization",meta),("adapted_support_only",adapted),("student",student)):
        rows=[]
        for case in queries:
            x=encode(parse(case),case,16)
            predicted=student_scores(policy,case,16) if label=="student" else {
                a:v[0] for a,v in scores(policy,x,("deduce","finite")).items()}
            chosen=max(("deduce","finite"),key=lambda a:predicted[a])
            request=dict(case,operators=[chosen],evaluation=True)
            trial=run(request,{},"ADAPTIVE",16,0)
            verified=False
            if trial["status"] in ("proved","refuted"):
                cert=trial["attempts"][0]
                checked=run(dict(request,certificate=cert),{},"CERTIFICATION",16,0)
                verified=checked["status"]==trial["status"]
                assert verified
            rows.append(dict(operator=chosen,status=trial["status"],verified=verified,
                             work=sum(e["cost"] for e in trial["events"])))
        outcomes[label]=dict(cases=rows,verified=sum(r["verified"] for r in rows),
                             work=sum(r["work"] for r in rows))
    assert frozen==[key(p) for p in (enhanced,meta,adapted,student)]
    return dict(torch=torch.__version__,spec_digest=spec,contrastive=contr,
                untouched_twin_geometry=geometry,distillation=dist,
                verified_queries=outcomes,policy_immutable_during_queries=True,
                changed_parameters=dict(contrastive=key(enhanced)!=key({}),
                                        meta=key(meta)!=key(enhanced),adapt=key(adapted)!=key(meta)))

if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))

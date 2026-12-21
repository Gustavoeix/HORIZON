"""Frozen held-family proof guidance controls; use no model inference."""
import argparse,hashlib,json,shutil,sys,tempfile,time
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from frontier.harness import invoke
from benchmarks.frontier_delta import fixture,entails,problem_shape

LOCK=Path(__file__).resolve().with_name("proof_scheduler_33_lock.json")
ARMS=(( "tuned_astar","astar",False),("neural_astar_cold","neural_astar",True),
      ("neural_astar_trained","neural_astar",False),("tuned_mcts","mcts",False),
      ("neural_mcts_cold","neural_mcts",True),("neural_mcts_trained","neural_mcts",False))
IMP=lambda a,b:["implies",a,b]
REPEATS=2
BUDGET=72

def plan():
    seed=[
        fixture("instruction-conjunction",["p","q"],["and","p","q"],["search"]),
        fixture("instruction-view",[["and","p","q"]],"q",["search"]),
        fixture("instruction-given",[],IMP("x",["and","x","x"]),["search"]),
        fixture("instruction-choice",["x"],["or","y","x"],["search"]),
    ]
    tests=[]
    for yes in (True,False):
        tests.append(fixture("target-disj-elimination",[["or","a","b"],IMP("a","c")]+([IMP("b","c")] if yes else []),"c",["search"]))
        chain=["p",IMP("p","q"),IMP("r","s"),IMP("p","t"),IMP("t","u"),IMP("u","t")]
        tests.append(fixture("target-horn-relay",chain+([IMP("q","r")] if yes else []),"s",["search"]))
        tests.append(fixture("target-implication-with-cases",[IMP("h","i")]+([IMP("j","k")] if yes else []),
                   IMP(["or","h","j"],["or","i","k"]),["search"]))
    return dict(protocol="frontier-33-proof-family-controls-v1", training=seed,evaluation=tests,
        arms=ARMS,repeats=REPEATS,budget=BUDGET,seconds=12,oracle="independent exhaustive Boolean truth table plus certificate replay",
        split="training uses one-step logical introductions/projection; hold-out relations use disjunctive cases, Horn relay and nested implication",
        limit="synthetic Boolean families only. Host not invoked; tokens not measured.")

def digest(d):
    return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def run(p):
    train=p["training"]; tests=p["evaluation"]
    assert not {d["family"] for d in train}&{d["family"] for d in tests}
    assert not set(map(problem_shape,train))&set(map(problem_shape,tests))
    assert all(entails(d) for d in train)
    rows=[]
    with tempfile.TemporaryDirectory() as root:
        seed=Path(root)/"seed"; updates=0
        for d in train:
            r=invoke("FRONTIER LEARN",dict(d,algorithm="astar",budget=BUDGET,seconds=12,full=True,train_proof_neural=True),seed)
            if r["status"]!="proved": raise RuntimeError("preregistered certified training did not close")
            receipt=r["attempts"][0]
            check=invoke("FRONTIER VERIFY",dict(d,certificate=receipt,budget=BUDGET,seconds=12),seed)
            if check["status"]!="proved": raise RuntimeError("training certificate failed replay")
            updates+=sum(len(e.get("proof_neural_rows",[])) for e in r["events"])
        if not updates or not invoke("FRONTIER REPLAY",{},seed)["consistent"]:
            raise RuntimeError("trained policy absent or history replay mismatch")
        stamp=invoke("FRONTIER STATUS",{},seed)["policy"]
        for rep in range(REPEATS):
            for i,test in enumerate(tests):
                expected=entails(test)
                pivot=(i+rep)%len(ARMS)
                for arm,algorithm,cold in ARMS[pivot:]+ARMS[:pivot]:
                    path=Path(root)/f"{rep}-{i}-{arm}"
                    shutil.copytree(seed,path)
                    d=dict(test,algorithm=algorithm,budget=BUDGET,seconds=12,full=True,evaluation=True,refresh=True)
                    if cold: d["ablate"]=["proof_neural"]
                    tic=time.perf_counter()
                    row=invoke("FRONTIER SEARCH",d,path)
                    wall=time.perf_counter()-tic
                    if invoke("FRONTIER STATUS",{},path)["policy"]!=stamp:
                        raise RuntimeError("evaluation modified policy")
                    x=row.get("attempts",[{}])
                    e=x[0].get("evidence",{}) if x else {}
                    status=row["status"]; checked=None
                    if status=="proved":
                        checked=invoke("FRONTIER VERIFY",dict(d,certificate=x[0]),path)["status"]=="proved"
                    outcome="abstained" if checked is None else "proved" if checked and expected else "invalid"
                    if algorithm.startswith("neural") and "proof_neural" in e and e["proof_neural"] != (not cold):
                        raise RuntimeError("wrong neural arm binding")
                    rows.append(dict(repeat=rep,case=i,family=test["family"],arm=arm,expected=expected,status=status,
                      outcome=outcome,work=e.get("spent"),learned_scored_moves=e.get("policy_scores"),wall_seconds=wall))
        out={}
        for arm,_,_ in ARMS:
            z=[r for r in rows if r["arm"]==arm]
            out[arm]=dict(proved=sum(r["outcome"]=="proved" for r in z),
                  invalid=sum(r["outcome"]=="invalid" for r in z),
                  total_work=sum(r["work"] for r in z) if all(r["work"] is not None for r in z) else None,
                  wall_median=median(r["wall_seconds"] for r in z))
        paired={}
        for method in ("neural_astar","neural_mcts"):
            warm={(r["repeat"],r["case"]):r for r in rows if r["arm"]==method+"_trained"}
            cold={(r["repeat"],r["case"]):r for r in rows if r["arm"]==method+"_cold"}
            both=[warm[x]["work"]-r["work"] for x,r in cold.items() if r["outcome"]==warm[x]["outcome"]=="proved"]
            paired[method]=dict(common_closed=len(both),median_expansion_delta=median(both) if both else None,
                         solved_count_delta=out[method+"_trained"]["proved"]-out[method+"_cold"]["proved"])
        return {"training_verified":len(train),"training_rows":updates,"rows":rows,"summary":out,"paired":paired}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--freeze",action="store_true")
    a=p.parse_args(); data=plan(); stamp=digest(data)
    if a.freeze:
        print(json.dumps(dict(plan=data,sha256=stamp),indent=2));return
    frozen=json.loads(LOCK.read_text())
    if stamp!=frozen["sha256"] or stamp!=digest(frozen["plan"]): raise RuntimeError("frozen schedule mismatch")
    relevant=[ROOT/"frontier/harness.py"]+sorted((ROOT/"logos").glob("*.py"))
    snapshot=lambda:digest({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in relevant})
    before=snapshot(); out=run(data)
    if before!=snapshot(): raise RuntimeError("proof source changed during benchmark")
    print(json.dumps(dict(protocol_sha256=stamp,source_sha256=before,model="not invoked",tokens=None,**out),indent=2))
if __name__=="__main__":
    main()


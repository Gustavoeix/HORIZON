"""PAIDEIA long-horizon research pilot on exact finite directed reachability.

Independent trajectory replay verifies each charged step and terminal proof.
The learned strategy chooses a continuation, never a theorem's truth value.
"""
from collections import deque
from math import exp, isfinite, log1p
from random import Random

from .morphe import key, wire

MODES=("forward","backward","balance")
SCHEMA="logos-research-paideia-v1"
MAX_BUDGET=256
WIDTH=13
PERIOD=4


def _problem(d):
    if type(d) is not dict or set(d)!={"n","source","target","edges"}:
        raise ValueError("exact directed reachability instance")
    n,s,t=d["n"],d["source"],d["target"]
    if (type(n) is not int or not 2<=n<=64 or type(s) is not int or type(t) is not int
        or not 0<=s<n or not 0<=t<n or s==t or type(d["edges"]) is not list
        or len(d["edges"])>768):
        raise ValueError("graph work scope")
    es=set()
    for a in d["edges"]:
        if (type(a) is not list or len(a)!=2 or any(type(v) is not int or not 0<=v<n for v in a)
            or a[0]==a[1]):
            raise ValueError("simple directed edge")
        es.add(tuple(a))
    if len(es)!=len(d["edges"]):
        raise ValueError("duplicate edges")
    f=[[] for _ in range(n)]; b=[[] for _ in range(n)]
    for i,j in sorted(es):
        f[i].append(j); b[j].append(i)
    return n,s,t,es,(f,b)


def _grant(b):
    if type(b) is not int or not 1<=b<=MAX_BUDGET:
        raise ValueError("bounded trajectory grant")


def fingerprint(d):
    n,s,t,_,arcs=_problem(d)
    colors=[key([i==s,i==t,len(arcs[0][i]),len(arcs[1][i])]) for i in range(n)]
    for _ in range(5):
        colors=[key([colors[v], *[sorted(colors[u] for u in a[v]) for a in arcs]]) for v in range(n)]
    return key(sorted(colors))


def _pending(queues,arcs):
    return tuple(sum(1+len(arcs[k][v])-j for v,j in q) for k,q in enumerate(queues))


def _side(mode,queues,arcs):
    if mode=="forward":
        return 0
    if mode=="backward":
        return 1
    return int(_pending(queues,arcs)[1]<_pending(queues,arcs)[0])


def _view(n,s,t,arcs,queues,seen,remaining):
    f,b=_pending(queues,arcs)
    def bend(x):
        return min(2.,log1p(x)/3.)
    return [1.,bend(n),bend(len(arcs[0][s])),bend(len(arcs[1][t])),
            bend(f),bend(b),bend(f)-bend(b),
            bend(len(seen[0])),bend(len(seen[1])),bend(len(seen[0]))-bend(len(seen[1])),
            bend(remaining),bend(len(queues[0])),bend(len(queues[1]))]


def _certificate(n,s,t,edges,r):
    """Separate mathematical checker for a directed path or a closed cut."""
    if type(r) is not dict:
        return False
    if set(r)=={"path"}:
        p=r["path"]
        return (type(p) is list and 2<=len(p)<=n and p[0]==s and p[-1]==t and
                all(type(v) is int and 0<=v<n for v in p) and len(set(p))==len(p)
                and all((u,v) in edges for u,v in zip(p,p[1:])))
    if set(r)=={"cut"}:
        cut=r["cut"]
        if (type(cut) is not list or any(type(v) is not int or not 0<=v<n for v in cut)
            or len(cut)!=len(set(cut)) or s not in cut or t in cut):
            return False
        qs=set(cut)
        return all(u not in qs or v in qs for u,v in edges)
    return False


def _candidate(seen,n,s,t,queues):
    both=seen[0].keys()&seen[1].keys()
    if both:
        middle=min(both); left=[middle];right=[]
        while left[-1]!=s:
            left.append(seen[0][left[-1]])
        v=middle
        while v!=t:
            v=seen[1][v];right.append(v)
        # If two partial predecessor chains overlap at another vertex, erase
        # closed subwalks rather than report a nonsimple route.
        path=[]
        for u in left[::-1]+right:
            if u in path:
                path=path[:path.index(u)+1]
            else:
                path.append(u)
        return "path",dict(path=path)
    if not queues[0]:
        return "cut",dict(cut=sorted(seen[0]))
    if not queues[1]:
        return "cut",dict(cut=sorted(set(range(n))-seen[1].keys()))
    return "running", None


def _sigmoid(x):
    return 1./(1.+exp(-max(-35.,min(35.,x))))


def _predict(model,view):
    if type(model) is not dict or model.get("schema")!=SCHEMA or type(model.get("weights")) is not dict or set(model["weights"])!=set(MODES):
        raise ValueError("trajectory policy schema")
    for w in model["weights"].values():
        if (type(w) is not list or len(w)!=WIDTH or
            any(type(v) not in (int,float) or abs(v)>40 or not isfinite(v) for v in w)):
            raise ValueError("trajectory policy weights")
    values={p:_sigmoid(sum(a*b for a,b in zip(model["weights"][p],view,strict=True))) for p in MODES}
    return sorted(values,key=lambda p:(-values[p],MODES.index(p)))[0]


def run(d,budget,mode="balance",model=None,prefix=None,replan=True):
    """Produce a full budgeted trajectory. Optional prefix is replayed anew."""
    n,s,t,edges,arcs=_problem(d)
    _grant(budget)
    if mode not in MODES:
        raise ValueError("trajectory mode")
    queues=(deque([(s,0)]),deque([(t,0)]))
    seen=({s:None},{t:None})
    steps=[]; choices=[]; active=mode
    prior=prefix if prefix is not None else []
    if type(prior) is not list or len(prior)>=budget:
        raise ValueError("trajectory prefix")
    for i in range(budget):
        if i<len(prior):
            active=prior[i]["plan"]
        elif i==len(prior) or model is not None and replan and (i-len(prior))%PERIOD==0:
            active=_predict(model,_view(n,s,t,arcs,queues,seen,budget-i)) if model is not None else mode
            choices.append(dict(at=i,plan=active))
        if active not in MODES:
            raise ValueError("trajectory mode")
        side=_side(active,queues,arcs)
        v,j=queues[side][0]
        if j==len(arcs[side][v]):
            queues[side].popleft()
            step=dict(plan=active,side=side,vertex=v,op="seal")
        else:
            u=arcs[side][v][j]
            queues[side][0]=(v,j+1)
            new=u not in seen[side]
            if new:
                seen[side][u]=v
                queues[side].append((u,0))
            # A newly crossing arc is a concrete obstruction to declaring the
            # respective reached region already closed. It is not a refutation
            # of a submitted mathematical theorem.
            step=dict(plan=active,side=side,vertex=v,op="expand",neighbor=u,crossing=new)
        if i<len(prior) and prior[i]!=step:
            raise ValueError("invalid trajectory prefix")
        steps.append(step)
        status,proof=_candidate(seen,n,s,t,queues)
        if status!="running":
            if i+1<len(prior):
                raise ValueError("prefix goes past a verified boundary")
            return dict(status=status,certificate=proof,steps=steps,work=len(steps),choices=choices)
    return dict(status="budget",certificate=None,steps=steps,work=len(steps),choices=choices)


def replay(d,budget,record):
    """Independent validator: reconstruct frontiers from evidence, not run()."""
    n,s,t,E,adj=_problem(d)
    _grant(budget)
    steps=record["steps"]
    if type(steps) is not list or not 1<=len(steps)<=budget or type(record["work"]) is not int or record["work"]!=len(steps):
        raise ValueError("trajectory work accounting")
    held=[{s},{t}]
    front=[[s],[t]]
    curs=[{s:0},{t:0}]
    states=[]
    boundary=None; scanned=set()
    for i,step in enumerate(steps):
        mode,side,v,op=(step[k] for k in ("plan","side","vertex","op"))
        if (mode not in MODES or type(side) is not int or side not in (0,1)
            or type(v) is not int or v not in front[side] or front[side][0]!=v):
            raise ValueError("unexpected frontier")
        queues=[[(x,curs[k][x]) for x in q] for k,q in enumerate(front)]
        states.append(_view(n,s,t,adj,queues,held,budget-i))
        required=_side(mode,queues,adj)
        if side!=required:
            raise ValueError("mislabeled continuation")
        j=curs[side][v]; neighbors=adj[side][v]
        if op=="seal":
            if set(step)!={"plan","side","vertex","op"} or j!=len(neighbors):
                raise ValueError("premature closure")
            front[side].pop(0)
        elif op=="expand":
            u=step.get("neighbor")
            if (set(step)!={"plan","side","vertex","op","neighbor","crossing"} or
                j>=len(neighbors) or type(u) is not int or u!=neighbors[j] or
                type(step["crossing"]) is not bool or step["crossing"]!=(u not in held[side])):
                raise ValueError("bad expansion or boundary obstruction")
            scanned.add((v,u) if side==0 else (u,v))
            curs[side][v]+=1
            if u not in held[side]:
                curs[side][u]=0;held[side].add(u);front[side].append(u)
        else:
            raise ValueError("unknown trajectory operation")
        if (held[0]&held[1]) or not front[0] or not front[1]:
            boundary="path" if held[0]&held[1] else "cut"
            if i!=len(steps)-1:
                raise ValueError("trajectory passed terminal boundary")
    if boundary is None:
        if len(steps)!=budget or record["status"]!="budget" or record["certificate"] is not None:
            raise ValueError("incomplete trajectory is not a failed full grant")
    else:
        claim=record["certificate"]
        if (record["status"]!=boundary or type(claim) is not dict or set(claim)!={boundary}
            or not _certificate(n,s,t,E,claim)):
            raise ValueError("terminal certificate mismatch")
        if boundary=="path" and any((u,v) not in scanned for u,v in zip(claim["path"],claim["path"][1:])):
            raise ValueError("unreplayed path edge")
        if boundary=="cut" and not any(
            not front[k] and set(claim["cut"])==(held[0] if k==0 else set(range(n))-held[1])
            for k in (0,1)
        ):
            raise ValueError("cut not reconstructed by terminal frontier")
    return dict(status=boundary or "budget",states=states,work=len(steps),
                confidence="exact finite instance" if boundary else "unknown after checked budget exhaustion")


def _dataset(rows):
    if type(rows) is not list or not 1<=len(rows)<=24:
        raise ValueError("bounded exact experiment dataset")
    families=set(); shapes=set()
    for r in rows:
        if (type(r) is not dict or not {"family","instance"}<=set(r) or set(r)-{"family","instance","trajectories"} or type(r["family"]) is not str
            or not 1<=len(r["family"])<=80):
            raise ValueError("trajectory fixture")
        h=fingerprint(r["instance"])
        if h in shapes:
            raise ValueError("notation-equivalent fixture collision")
        families.add(r["family"]);shapes.add(h)
    return families,shapes


def train(rows,budget=36,epochs=10,base=None):
    """Learn discounted continuation values from fully replayed endpoint rewards."""
    _grant(budget)
    families,shapes=_dataset(rows)
    if type(epochs) is not int or not 1<=epochs<=32:
        raise ValueError("trajectory learning epochs")
    if base is not None:
        _predict(base,[0.]*WIDTH)
        if base.get("budget")!=budget:
            raise ValueError("continuation seed work grant differs")
        if families&set(base["families"]) or shapes&set(base["shapes"]):
            raise ValueError("continuation training overlap")
    weights={m:list(base["weights"][m]) if base else [0.]*WIDTH for m in MODES}
    examples=[]; accepted=[]; checked_budget=0; checked_proofs=0; origins={"generated_control":0,"submitted_rechecked":0}
    for row in rows:
        d=row["instance"]
        if "trajectories" in row:
            candidates=row["trajectories"]
            if type(candidates) is not list or not 1<=len(candidates)<=12:
                raise ValueError("bounded submitted trajectory batch")
            origin="submitted_rechecked"
        else:
            head=run(d,budget,"balance")
            replay(d,budget,head)
            prefixes=[[]]
            if len(head["steps"])>PERIOD and budget>PERIOD:
                prefixes.append(head["steps"][:PERIOD])
            candidates=[dict(position=len(p),mode=m,trace=run(d,budget,m,prefix=p)) for p in prefixes for m in MODES]
            origin="generated_control"
        seen=set()
        for candidate in candidates:
            if type(candidate) is not dict or set(candidate)!={"position","mode","trace"}:
                raise ValueError("explicit trajectory continuation record")
            start,m,trace=(candidate[k] for k in ("position","mode","trace"))
            r=replay(d,budget,trace)
            if (type(start) is not int or not 0<=start<len(trace["steps"]) or m not in MODES or
                any(s["plan"]!=m for s in trace["steps"][start:])):
                raise ValueError("unbound continuation choice")
            signature=key([start,m,trace["steps"][:start]])
            if signature in seen:
                raise ValueError("duplicate continuation observation")
            seen.add(signature)
            checked_budget+=r["status"]=="budget"
            checked_proofs+=r["status"] in ("path","cut")
            origins[origin]+=1
            reward=0. if r["status"]=="budget" else .97**(r["work"]-start)
            examples.append((m,r["states"][start],reward))
            accepted.append(dict(instance=fingerprint(d),prefix_length=start,mode=m,origin=origin,
                                 trace_hash=key(trace),scope=r["status"],work=r["work"]))
    seq=list(examples); rng=Random(1983)
    for epoch in range(epochs):
        rng.shuffle(seq)
        for m,x,y in seq:
            w=weights[m];p=_sigmoid(sum(a*b for a,b in zip(w,x,strict=True)))
            scale=.32*(y-p)/(1+.1*epoch)
            for j,xj in enumerate(x):
                w[j]=max(-40.,min(40.,.997*w[j]+scale*xj))
    return dict(model=dict(schema=SCHEMA,weights=weights,budget=budget,
                           families=sorted(families|set(base["families"] if base else [])),
                           shapes=sorted(shapes|set(base["shapes"] if base else []))),
                receipt=dict(checked_proofs=checked_proofs,checked_budget_exhaustions=checked_budget,
                             decisions=len(examples),counterfactual_prefixes=sum(a["prefix_length"]>0 for a in accepted),
                             traces=accepted,origins=origins))


def compare(base,support,holdout,budget=36):
    groups=[_dataset(r) for r in (base,support,holdout)]
    for i,(f,h) in enumerate(groups):
        if any(f&j or h&k for j,k in groups[:i]):
            raise ValueError("training/support/holdout family or notation overlap")
    cold=train(base,budget)
    warm=train(support,budget,epochs=6,base=cold["model"])
    arms=(("fixed-balance","balance",None,True),
          ("fixed-forward","forward",None,True),
          ("cold-root-only","balance",cold["model"],False),
          ("cold-replan","balance",cold["model"],True),
          ("warm-replan","balance",warm["model"],True))
    snapshots=key([cold["model"],warm["model"]])
    results=[]
    for q in holdout:
        d=q["instance"]
        if "trajectories" in q:
            raise ValueError("holdout must be an unlabeled instance")
        row=dict(family=q["family"],fingerprint=fingerprint(d),instance=d,arms={})
        for label,mode,m,rp in arms:
            trace=run(d,budget,mode,model=m,replan=rp)
            checked=replay(d,budget,trace)
            plans=[q["plan"] for q in trace["choices"]]
            row["arms"][label]=dict(status=checked["status"],work=checked["work"],
                                  switches=sum(a!=b for a,b in zip(plans,plans[1:])),trace=trace)
        results.append(row)
    if snapshots!=key([cold["model"],warm["model"]]):
        raise AssertionError("held-out evaluation changed model")
    summary={}
    for label,*_ in arms:
        rs=[r["arms"][label] for r in results]
        summary[label]=dict(proofs=sum(x["status"]!="budget" for x in rs),
                            work=sum(x["work"] for x in rs),
                            switches=sum(x["switches"] for x in rs))
    return dict(scope="finite directed path or closed-cut certificates only",budget=budget,
                base=cold["receipt"],support=warm["receipt"],models=[cold["model"],warm["model"]],
                heldout=len(results),summary=summary,results=results)


def dispatch(command,d):
    cmd=command.upper().removeprefix("FRONTIER ").removeprefix("LOGOS ")
    permits={"RESEARCH LEARN":{"records","budget","epochs","base"},
             "RESEARCH EVAL":{"base","support","holdout","budget"},
             "RESEARCH REPLAY":{"instance","trace","budget"},
             "RESEARCH TRAJECTORY":{"instance","mode","budget"}}
    if cmd not in permits or type(d) is not dict or set(d)-permits[cmd] or len(wire(d))>600000:
        raise ValueError("bounded research learning command")
    b=d.get("budget",36)
    if cmd=="RESEARCH LEARN":
        return train(d["records"],b,d.get("epochs",10),d.get("base"))
    if cmd=="RESEARCH EVAL":
        return compare(d["base"],d["support"],d["holdout"],b)
    if cmd=="RESEARCH REPLAY":
        return replay(d["instance"],b,d["trace"])
    trace=run(d["instance"],b,d.get("mode","balance"))
    return dict(trace=trace,replay=replay(d["instance"],b,trace))

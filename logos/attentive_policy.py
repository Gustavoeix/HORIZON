"""Experimental notation-invariant hierarchical proof-graph attention.

CPU Torch creates advisory probabilities only. Typed source and proof
verification remain separate from the neural model.
"""
from collections import defaultdict
from hashlib import blake2s
from math import ceil, isfinite, log1p
from random import Random

from .core import registry
from .graph_learning import _SUPPORT_ACTIONS, _case, feedback
from .morphe import binders, key, sort

WIDTH, VOCAB, ROLES = 12, 192, 19
MAX_NODES, MAX_EDGES, MAX_DEPTH = 160, 640, 32
MAX_RECORDS = 48
FORMAT = "logos-attentive-policy-v1"


def _bin(text):
    return int.from_bytes(blake2s(text.encode(),digest_size=4).digest(),"big")%VOCAB


class _Cap(Exception):
    pass


def encode(case):
    """Anonymous role graph; binder and free-variable identity are structural."""
    state=_case(case)
    env=case.get("objects",{}); sig=case.get("signature",{})
    labels=[]; groups=[]; edges=[]; memo={}
    base_types={"Z","N","Q","R","Bool"}

    def node(label,group=0, arcs=(), identity=None):
        cached=(label,group,arcs,identity)
        if cached in memo:
            return memo[cached]
        if len(labels)>=MAX_NODES or len(edges)+2*len(arcs)>MAX_EDGES:
            raise _Cap
        k=len(labels); labels.append(label); groups.append(group)
        memo[cached]=k
        for r,j in arcs:
            edges.extend([(k,j,r),(j,k,r+9)])
        return k

    def type_arc(typ):
        if typ in base_types:
            return ()
        return ((8,node("nominal-sort",identity=("sort",typ))),)

    def display(typ):
        return typ if typ in base_types else "Nominal"

    def walk(t,lexical=(),depth=0):
        if depth>MAX_DEPTH:
            raise _Cap
        if type(t) is int:
            name=("zero" if t==0 else ("positive" if t>0 else "negative")+str(min(abs(t).bit_length(),8)))
            return node("integer:"+name,identity=("literal",t))
        if type(t) is str:
            for i,(symbol,typ) in enumerate(lexical):
                if symbol==t:
                    return node("bound:"+display(typ)+":"+str(i),
                                arcs=type_arc(typ))
            typ=env[t]
            return node("free:"+display(typ), arcs=type_arc(typ), identity=("free",t))
        op=t[0]
        if op in binders:
            subtree=walk(t[3],((t[1],t[2]),)+lexical,depth+1)
            return node("binder:"+op+":"+display(t[2]),arcs=((3,subtree),)+type_arc(t[2]))
        args=[walk(v,lexical,depth+1) for v in t[1:]]
        typ=sort(t,{**env,**dict(reversed(lexical))},sig)
        arcs=tuple((min(i,2),j) for i,j in enumerate(args))+type_arc(typ)
        if op in sig:
            # Operator declaration identity is carried by an anonymous shared
            # node, not by its function name in the vocabulary.
            sorts=tuple(sig[op])
            decl=node("declaration:"+"/".join(map(display,sorts)),
                      arcs=tuple(r for typ_ in sorts for r in type_arc(typ_)),
                      identity=("operator",op))
            arcs=arcs+((7,decl),)
            label="application"
        else:
            label=op
        return node(label+":"+display(typ),arcs=arcs)

    try:
        goal=node("goal",1,((4,walk(state.G[0])),))
        prems=[node("premise",2,((5,walk(p)),)) for p in state.gamma]
        root=node("sequent",3,tuple([(6,goal)]+[(7,p) for p in prems]))
    except (_Cap,RecursionError):
        return None
    return dict(labels=labels,groups=groups,edges=edges,root=root)


def fingerprint(graph):
    """Permutation-invariant WL fingerprint (conservative when it collides)."""
    colors=[key([a,b]) for a,b in zip(graph["labels"],graph["groups"],strict=True)]
    adj=defaultdict(list)
    for i,j,r in graph["edges"]:
        adj[i].append((r,j))
    for _ in range(5):
        colors=[key([v,sorted((r,colors[j]) for r,j in adj[i])]) for i,v in enumerate(colors)]
    return key([colors[graph["root"]],sorted(colors)])


def _check_snapshot(snapshot):
    if type(snapshot) is not dict or snapshot.get("schema")!=FORMAT:
        raise ValueError("attention snapshot schema")
    actions=snapshot["actions"]
    if (type(actions) is not list or len(actions)!=len(set(actions)) or
            not 1<=len(actions)<=len(_SUPPORT_ACTIONS) or set(actions)-_SUPPORT_ACTIONS):
        raise ValueError("attention snapshot actions")
    expected={"embed":(VOCAB,WIDTH),"group":(4,WIDTH),"q":(2,WIDTH,WIDTH),
              "k":(2,WIDTH,WIDTH),"v":(2,WIDTH,WIDTH),"bias":(2,ROLES),
              "pool":(3,WIDTH),"combine":(4,WIDTH),"head":(len(actions),WIDTH+2)}
    if type(snapshot.get("weights")) is not dict or set(snapshot["weights"])!=expected.keys():
        raise ValueError("attention snapshot weights")
    def shape(v, dims):
        if not dims:
            return type(v) in (int,float) and abs(v)<=8. and isfinite(v)
        return type(v) is list and len(v)==dims[0] and all(shape(x,dims[1:]) for x in v)
    for k,v in snapshot["weights"].items():
        if not shape(v,expected[k]):
            raise ValueError("attention snapshot parameters")
    source=snapshot["source"]
    if (type(source) is not list or not 1<=len(source)<=MAX_RECORDS or any(
        type(row) is not dict or type(row.get("key")) is not str or len(row["key"])!=64
        or type(row.get("family")) is not str or not 1<=len(row["family"])<=96
        or type(row.get("signature")) is not list or not 1<=len(row["signature"])<=MAX_NODES
        or any(type(t) is not int or not 0<=t<VOCAB for t in row["signature"]) for row in source
    )):
        raise ValueError("attention snapshot provenance")
    return actions


def _initial(actions):
    rng=Random(734671)
    def arr(shape,magnitude=.15):
        if len(shape)==1:
            return [rng.uniform(-magnitude,magnitude) for _ in range(shape[0])]
        return [arr(shape[1:],magnitude) for _ in range(shape[0])]
    return dict(embed=arr([VOCAB,WIDTH]),group=arr([4,WIDTH]),q=arr([2,WIDTH,WIDTH]),
                k=arr([2,WIDTH,WIDTH]),v=arr([2,WIDTH,WIDTH]),bias=arr([2,ROLES],.05),
                pool=arr([3,WIDTH]),combine=arr([4,WIDTH]),
                head=arr([len(actions),WIDTH+2],.1))


class _Attention:
    def __init__(self,actions,values):
        import torch
        self.t=torch
        self.actions=actions
        self.w={k:torch.nn.Parameter(torch.tensor(v,dtype=torch.float64,device="cpu")) for k,v in values.items()}

    def features(self,graph,budget):
        t=self.t; w=self.w
        roles=t.tensor(graph["groups"],dtype=t.long,device="cpu")
        size=len(roles)
        ids=t.tensor([_bin(x) for x in graph["labels"]],dtype=t.long,device="cpu")
        h=w["embed"][ids]+w["group"][roles]
        edges=t.zeros((size,size,ROLES),dtype=t.float64,device="cpu")
        for a,b,r in graph["edges"]:
            edges[a,b,r]=1.
        ix=t.arange(size)
        edges[ix,ix,18]=1.
        allowed=edges.sum(-1)>0
        # Two graph attention stages with reverse edges permit both local
        # syntax composition and top-down feedback from the proof obligation.
        for k in range(2):
            q=h@w["q"][k]; kk=h@w["k"][k]; v=h@w["v"][k]
            signals=q@kk.T/WIDTH**.5 + edges@w["bias"][k]
            att=signals.masked_fill(~allowed,float("-inf")).softmax(-1)
            h=(h+att@v).tanh()
        pieces=[]
        for k in range(3):
            group=h[roles==k]
            if len(group):
                pieces.append(((group@w["pool"][k]).softmax(0).unsqueeze(-1)*group).sum(0))
            else:
                pieces.append(h.new_zeros(WIDTH))
        pieces.append(h[graph["root"]])
        # A second attention level pools the separate term/goal/premise/root
        # channels. Within each channel reductions are order-independent.
        stacks=t.stack(pieces)
        weights=(stacks*w["combine"]).sum(-1).softmax(0)
        out=(stacks*weights.unsqueeze(-1)).sum(0)
        return t.cat((out,h.new_tensor([log1p(budget)/8.,1.])))

    def prob(self,graph,budget,action):
        return (self.w["head"][self.actions.index(action)]@self.features(graph,budget)).sigmoid()

    def export(self):
        return {k:v.detach().tolist() for k,v in self.w.items()}


def collect(requests,budget=80):
    """Re-execute submitted cases, certify closures, ignore censored misses."""
    if (type(requests) is not list or not 1<=len(requests)<=MAX_RECORDS
            or type(budget) is not int or not 1<=budget<=256):
        raise ValueError("bounded learning batch")
    out=[]; seen=set(); families={}
    for row in requests:
        if (type(row) is not dict or set(row)!={"family","case","action"}
                or type(row["family"]) is not str or not 1<=len(row["family"])<=96):
            raise ValueError("family/case/action record")
        family,d,a=row["family"],row["case"],row["action"]
        if type(a) is not str or a not in _SUPPORT_ACTIONS:
            raise ValueError("unsupported bounded support action")
        graph=encode(d)
        if graph is None:
            continue
        fingerprint_=fingerprint(graph); pair=(fingerprint_,a)
        if families.setdefault(fingerprint_,family)!=family:
            raise ValueError("notation-equivalent record assigned multiple families")
        if pair in seen:
            # Equivalent observations must not multiply evidence.
            continue
        try:
            x=feedback([(d,a)],budget)[0]
        except ValueError as e:
            if str(e)=="no audited support feedback":
                continue
            raise
        seen.add(pair)
        out.append(dict(family=family,key=fingerprint_,signature=sorted({_bin(z) for z in graph["labels"]}),
                        action=a,graph=graph,verified=x[2],work=x[3],budget=budget))
    return out


def train(rows,epochs=4,seed=None):
    """Train actual attention tensors; internal rows come from collect()."""
    if not 1<=len(rows)<=MAX_RECORDS or type(epochs) is not int or not 1<=epochs<=16:
        raise ValueError("bounded attention training")
    import torch
    from torch.nn.functional import binary_cross_entropy_with_logits
    previous=_check_snapshot(seed) if seed is not None else ()
    actions=sorted({r["action"] for r in rows}|set(previous))
    values=_initial(actions)
    if seed is not None:
        weights=seed["weights"]
        values.update({k:v for k,v in weights.items() if k!="head"})
        for a in previous:
            values["head"][actions.index(a)]=weights["head"][previous.index(a)]
    net=_Attention(actions,values)
    optimizer=torch.optim.SGD(net.w.values(),lr=.28)
    def objective():
        losses=[]
        for r in rows:
            h=net.features(r["graph"],r["budget"])
            logit=net.w["head"][actions.index(r["action"])]@h
            losses.append(binary_cross_entropy_with_logits(logit,h.new_tensor(float(r["verified"]))))
        return torch.stack(losses).mean()
    before=float(objective().detach())
    for _ in range(epochs):
        optimizer.zero_grad(); loss=objective()
        if not torch.isfinite(loss).item():
            raise ValueError("nonfinite attention loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(list(net.w.values()),2.)
        optimizer.step()
        with torch.no_grad():
            for p in net.w.values():
                p.clamp_(-8.,8.)
    archive={}
    for record in [*(seed.get("source",[]) if seed else []),
                   *({k:r[k] for k in ("family","key","signature")} for r in rows)]:
        archive[record["key"]]=record
    if len(archive)>MAX_RECORDS:
        # Never forget training provenance silently; discard/fork is explicit.
        raise ValueError("attention source capacity")
    model=dict(schema=FORMAT,actions=actions,weights=net.export(),source=list(archive.values()))
    return model,dict(loss_before=before,loss_after=float(objective().detach()),observations=len(rows))


def _distance(sig,source):
    return min((1.-len(sig & p)/len(sig | p) for p in source),default=1.)


def _quantile(values,alpha):
    rank=ceil((len(values)+1)*(1-alpha))
    return 1. if rank>len(values) else sorted(values)[rank-1]


def calibrate(model,rows,alpha=.25):
    """Split-conformal nonconformity and a separate structural novelty gate."""
    if type(alpha) not in (int,float) or not .05<=alpha<=.5 or not 1<=len(rows)<=MAX_RECORDS:
        raise ValueError("calibration bounds")
    actions=_check_snapshot(model)
    source=model["source"]
    grants={r["budget"] for r in rows}
    if len(grants)!=1:
        raise ValueError("different calibration grants")
    if ({r["family"] for r in rows}&{r["family"] for r in source} or
        {r["key"] for r in rows}&{r["key"] for r in source}):
        raise ValueError("train/calibration overlap")
    net=_Attention(actions,model["weights"])
    residuals=[]; novel=[]
    with net.t.inference_mode():
        for r in rows:
            if r["action"] not in actions:
                raise ValueError("untrained calibration action")
            p=float(net.prob(r["graph"],r["budget"],r["action"]))
            residuals.append(1.-p if r["verified"] else p)
            novel.append(_distance(set(r["signature"]),[set(z["signature"]) for z in source]))
    return dict(schema="logos-calibration-v1",model=key(model),rows=len(rows),alpha=alpha,budget=next(iter(grants)),
                conformal=_quantile(residuals,alpha), novelty=_quantile(novel,alpha),
                calibration_keys=sorted({r["key"] for r in rows}),
                calibration_families=sorted({r["family"] for r in rows}))


def predict(model,case,budget,calibration=None):
    """Selective recommendation, never a mathematical verdict."""
    if type(budget) is not int or not 1<=budget<=256:
        raise ValueError("attention inference budget")
    actions=_check_snapshot(model); d=encode(case)
    if d is None:
        return {"status":"abstain","reason":"representation_capacity"}
    x=sorted({_bin(a) for a in d["labels"]}); f=fingerprint(d)
    source=model["source"]
    novelty=_distance(set(x),[set(r["signature"]) for r in source])
    st=_case(case); net=_Attention(actions,model["weights"])
    with net.t.inference_mode():
        scores={a:float(net.prob(d,budget,a)) for a in actions if registry[a].applicable(st,case)}
    base=dict(scores=scores,novelty=novelty,fingerprint=f)
    if not scores:
        return dict(base,status="abstain",reason="no_applicable_action")
    if calibration is None:
        return dict(base,status="abstain",reason="uncalibrated")
    if (calibration.get("schema")!="logos-calibration-v1" or calibration.get("model")!=key(model)
            or any(type(calibration.get(k)) not in (int,float) or
                   not 0.<=calibration[k]<=1. for k in ("novelty","conformal"))):
        raise ValueError("calibration/model mismatch")
    if budget!=calibration.get("budget"):
        return dict(base,status="abstain",reason="budget_outside_calibration")
    q=calibration["conformal"]
    sets={a:[y for y in (0,1) if (p if y==0 else 1.-p)<=q] for a,p in scores.items()}
    base["sets"]=sets
    if novelty>calibration["novelty"]:
        return dict(base,status="abstain",reason="out_of_distribution")
    choices=[a for a in scores if sets[a]==[1]]
    return (dict(base,status="recommend",action=max(choices,key=lambda a:scores[a])) if choices
            else dict(base,status="abstain",reason="ambiguous_or_negative"))

def evaluate_holdout(model,calibration,rows):
    """Freeze model, calibration and evaluation; report abstention explicitly."""
    _check_snapshot(model)
    if not rows or {r["key"] for r in rows}&(
        {r["key"] for r in model["source"]}|set(calibration["calibration_keys"])
    ) or {r["family"] for r in rows}&(
        {r["family"] for r in model["source"]}|set(calibration["calibration_families"])
    ):
        raise ValueError("held-out overlap or no checked observations")
    net=_Attention(model["actions"],model["weights"])
    source=[set(z["signature"]) for z in model["source"]]
    q=calibration["conformal"]
    if calibration["model"]!=key(model) or any(r["budget"]!=calibration["budget"] for r in rows):
        raise ValueError("mismatched holdout checkpoint")
    details=[]
    with net.t.inference_mode():
        for r in rows:
            a=r["action"]
            if a not in net.actions:
                raise ValueError("untrained evaluation action")
            p=float(net.prob(r["graph"],r["budget"],a))
            ys=[y for y in (0,1) if (p if y==0 else 1.-p)<=q]
            dist=_distance(set(r["signature"]),source)
            abstain=dist>calibration["novelty"] or len(ys)!=1
            details.append(dict(family=r["family"],target=r["verified"],p=p,set=ys,dist=dist,
                                abstain=abstain,covered=r["verified"] in ys))
    n=len(details)
    sel=[r for r in details if not r["abstain"]]
    return dict(n=n,coverage=sum(r["covered"] for r in details)/n,selected=len(sel),
                selective_error=(sum(not r["covered"] for r in sel)/len(sel) if sel else None),
                brier=sum((r["p"]-r["target"])**2 for r in details)/n,cases=details)


def dispatch_attentive(command,d):
    cmd=command.upper().removeprefix("LOGOS ").removeprefix("FRONTIER ")
    allowed={
        "ATTENTION TRAIN":{"records","budget","epochs","seed"},
        "ATTENTION CALIBRATE":{"model","records","budget","alpha"},
        "ATTENTION PREDICT":{"model","case","budget","calibration"},
        "ATTENTION EVALUATE":{"model","records","budget","calibration"},
    }
    if cmd not in allowed or type(d) is not dict or set(d)-allowed[cmd]:
        raise ValueError("attention command or fields")
    b=d.get("budget",80)
    if cmd=="ATTENTION PREDICT":
        return predict(d["model"],d["case"],b,d.get("calibration"))
    rows=collect(d["records"],b)
    if cmd=="ATTENTION TRAIN":
        model,report=train(rows,d.get("epochs",4),d.get("seed"))
        return dict(model=model,report=report)
    if cmd=="ATTENTION CALIBRATE":
        return calibrate(d["model"],rows,d.get("alpha",.25))
    return evaluate_holdout(d["model"],d["calibration"],rows)

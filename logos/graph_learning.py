"""Offline verified contrastive, episodic and distillation learning for LOGOS.

The experiment outputs policy/learner snapshots; it cannot certify mathematics,
mutate a mission, or change any host-model weights. Torch is an optional CPU tool.
"""
from copy import deepcopy
from itertools import product
from math import exp, isfinite, log1p, sqrt
from random import Random

from .aporia import evaluate
from .core import parse, registry
from .graph_policy import DIMS, KEY, ROLES, VOCAB, _embedding, encode, scores
from .morphe import free, key, wire
from .zetesis import run

_MAX_CASES, _MAX_EPOCHS = 32, 16
STUDENT_WIDTH = 10
_CASE_FIELDS = {"goal","context","objects","signature","domains"}
_SUPPORT_ACTIONS = {"deduce","reverse","search","finite","refute","egraph","congruence"}


def _case(d):
    if (type(d) is not dict or set(d)-_CASE_FIELDS or "goal" not in d
            or len(wire(d))>32000 or len(d.get("objects",{}))>24
            or len(d.get("context",[]))>64):
        raise ValueError("typed learning case only")
    return parse(d)


def _weights(seq, n, limit=2.):
    return (type(seq) is list and len(seq)==n and all(
        type(v) in (int,float) and abs(v)<=limit and isfinite(v) for v in seq))


def _seed(seed):
    if type(seed) is not dict:
        raise ValueError("policy snapshot")
    model=seed.get(KEY,{})
    if not model:
        return {}
    if type(model) is not dict or set(model)!={"emb","rel","heads","seen","n"}:
        raise ValueError("graph policy shape")
    emb,rel,heads,seen=(model[k] for k in ("emb","rel","heads","seen"))
    if (type(emb) is not dict or len(emb)>VOCAB
            or any(k not in {str(t) for t in range(VOCAB)} or not _weights(v,DIMS)
                   for k,v in emb.items())
            or type(rel) is not list or len(rel)!=ROLES or any(not _weights(r,DIMS) for r in rel)
            or type(heads) is not dict or set(heads)-registry.keys()
            or type(seen) is not list or len(seen)>2048
            or any(type(k) is not str or len(k)>128 for k in seen)):
        raise ValueError("graph policy parameters")
    for row in heads.values():
        if (type(row) is not dict or set(row)!={"p","work","n"}
                or type(row["n"]) is not int or not 0<=row["n"]<=1000000
                or not _weights(row["p"],DIMS+2,limit=1000.)
                or not _weights(row["work"],DIMS+2,limit=1000.)):
            raise ValueError("graph policy head")
    return model


def _limits(epochs, budget):
    if type(epochs) is not int or not 1 <= epochs <= _MAX_EPOCHS:
        raise ValueError("experiment epochs")
    if type(budget) is not int or not 1 <= budget <= 256:
        raise ValueError("experiment budget")


class _Net:
    """Float64 message-passing parameters with the production DAG wire layout."""

    def __init__(self, seed, actions=()):
        import torch
        self.t = torch
        src = _seed(seed)
        def param(data):
            return torch.nn.Parameter(torch.tensor(data, dtype=torch.float64, device="cpu"))
        self.emb = param([src.get("emb",{}).get(str(i),_embedding(i)) for i in range(VOCAB)])
        self.rel = param(src.get("rel", [[.7]*DIMS for _ in range(ROLES)]))
        self.heads = {}
        self.counts = {}
        known = src.get("heads",{})
        for a in sorted(set(actions)|known.keys()):
            rng=Random("logos-graph-head:"+a)
            row=known.get(a, {})
            self.heads[a]=(param(row.get("p",[rng.uniform(-.08,.08) for _ in range(DIMS+2)])),
                           param(row.get("work",[0.]*(DIMS+2))))
            self.counts[a]=row.get("n",0)
        self.orig = deepcopy(seed)
        self.seen = list(src.get("seen",[]))

    def parameters(self):
        return [self.emb,self.rel,*[q for vals in self.heads.values() for q in vals]]

    def hidden(self,x):
        t=self.t
        h=[]
        for token,arcs in x["nodes"]:
            v=self.emb[token]
            if arcs:
                v=v+t.stack([self.rel[r]*h[j] for r,j in arcs]).sum(dim=0)/max(1.,sqrt(len(arcs)))
            h.append(v.tanh())
        z=.8*h[x["root"]]+.2*t.stack(h).mean(dim=0)
        return t.cat((z,t.tensor([log1p(x["budget"])/12.,1.],dtype=t.float64,device="cpu")))

    def update(self,loss,rate):
        if not self.t.isfinite(loss).item():
            raise ValueError("nonfinite experiment objective")
        params=self.parameters()
        grads=self.t.autograd.grad(loss,params,allow_unused=True)
        with self.t.no_grad():
            for q,g in zip(params,grads,strict=True):
                if g is not None:
                    q.sub_(rate*g.clamp(-4,4))
            self.emb.clamp_(-2.,2.)
            self.rel.clamp_(-1.35,1.35)
        return float(loss.detach())

    def train_step(self,batch,rate):
        from torch.nn import functional as f
        losses=[]
        for x,action,outcome,cost in batch:
            h=self.hidden(x)
            p,w=self.heads[action]
            losses.append(f.binary_cross_entropy_with_logits(p@h,h.new_tensor(float(outcome)))+
                          .25*f.binary_cross_entropy_with_logits(w@h,h.new_tensor(log1p(cost)/12.)))
        return self.update(self.t.stack(losses).mean(),rate)

    def snapshot(self):
        orig=deepcopy(self.orig)
        orig[KEY]=dict(emb={str(i):q for i,q in enumerate(self.emb.detach().tolist())},
                       rel=self.rel.detach().tolist(), seen=self.seen,
                       n=sum(self.counts.values()),
                       heads={a:dict(p=p.detach().tolist(),work=w.detach().tolist(),n=self.counts[a])
                              for a,(p,w) in self.heads.items()})
        return orig


def _names(d,s):
    env=d.get("objects",{})
    if (len(env)>6 or any(a!="Bool" for a in env.values())
            or d.get("signature") or d.get("domains")):
        raise ValueError("semantic twins currently support at most six Boolean objects")
    if not set().union(*(free(v) for v in s.gamma+s.G))<=env.keys():
        raise ValueError("undeclared Boolean variable")
    # Reject binders and apparently Boolean relations over arithmetic terms.
    def prop(t):
        if isinstance(t,str):
            return t in env
        return (isinstance(t,tuple) and t[0] in ("true","false","not","and","or","implies","eq")
                and all(prop(x) for x in t[1:]))
    if not all(prop(q) for q in s.gamma+s.G):
        raise ValueError("unsupported Boolean fragment")
    return sorted(env)


def _truth(d,budget):
    s=_case(d)
    names=_names(d,s)
    if 2**len(names)>budget:
        raise ValueError("truth table over experiment budget")
    polarity=[]
    for bits in product((False,True),repeat=len(names)):
        m=dict(zip(names,bits))
        polarity.append(not all(evaluate(h,m,d) for h in s.gamma) or evaluate(s.G[0],m,d))
    req=dict(d,operators=["finite"])
    out=run(req,{},"ADAPTIVE",budget,0)
    expected="proved" if all(polarity) else "refuted"
    if out["status"]!=expected:
        raise ValueError("truth checker disagrees with certificate engine")
    cert=out["attempts"][-1]
    if run(dict(req,certificate=cert),{},"CERTIFICATION",budget,0)["status"]!=expected:
        raise ValueError("semantic certificate replay failed")
    x=encode(s,d,budget)
    if x is None:
        raise ValueError("unsupported semantic DAG size")
    return names,tuple(polarity),expected,x


def verify_twins(cases,budget=64):
    """Exact semantic equivalence + checked contrasting truth/falsity."""
    _limits(1,budget)
    if len(cases)!=3:
        raise ValueError("contrastive triplet")
    a,p,n=(_truth(d,budget) for d in cases)
    if (a[:2]!=p[:2] or a[0]!=n[0] or a[2]==n[2]):
        raise ValueError("positive must be equivalent and negative must reverse validity")
    return a[3],p[3],n[3]


def contrastive(seed, triplets, epochs=4, budget=64):
    """Train encodings with a smooth triplet-ranking loss; leave heads unchanged."""
    _limits(epochs,budget)
    if not 1<=len(triplets)<=_MAX_CASES:
        raise ValueError("number of contrastive triplets")
    verified=[verify_twins(q,budget) for q in triplets]
    model=_Net(seed)
    def objective():
        from torch.nn.functional import softplus
        def loss(row):
            a,p,n=(model.hidden(x)[:DIMS] for x in row)
            return softplus(.35+(a-p).square().mean()-(a-n).square().mean())
        return model.t.stack([loss(z) for z in verified]).mean()
    before=float(objective().detach())
    for _ in range(epochs):
        model.update(objective(),.35)
    after=float(objective().detach())
    return model.snapshot(),dict(verified_triplets=len(verified),loss_before=before,loss_after=after)


def feedback(rows,budget):
    """Build support/batch feedback using actual checked single-operator runs."""
    _limits(1,budget)
    if not 1<=len(rows)<=_MAX_CASES:
        raise ValueError("number of support observations")
    batch,seen=[],set()
    for case,action in rows:
        if type(action) is not str or action not in _SUPPORT_ACTIONS:
            raise ValueError("unsupported bounded support action")
        st=_case(case)
        d=dict(case,operators=[action])
        x=encode(st,d,budget)
        if x is None:
            continue
        if action=="finite":
            _names(d,st)
        out=run(d,{},"ADAPTIVE",budget,0)
        if not out["events"]:
            continue
        e=out["events"][0]
        if e["reward"]:
            if run(dict(d,certificate=out["attempts"][0]),{},"CERTIFICATION",budget,0)["status"]!=out["status"]:
                raise ValueError("support certificate replay failed")
        elif not e["bounded_miss"]:
            continue
        k=key([st.id,action,budget])
        if k not in seen:
            seen.add(k)
            batch.append((x,action,e["reward"],e["cost"]))
    if not batch:
        raise ValueError("no audited support feedback")
    return batch


def adapt(seed, support, epochs=2, budget=80):
    """Adapt a clone solely on checked support; no query input exists."""
    _limits(epochs,budget)
    batch=feedback(support,budget)
    model=_Net(seed,(a for _,a,_,_ in batch))
    for _ in range(epochs):
        model.train_step(batch,.25)
    for _,a,_,_ in batch:
        model.counts[a]+=1
    return model.snapshot()


def meta_init(seed, episodes, inner=2, budget=80):
    """First-order Reptile initialization using support sets, not query answers."""
    _limits(inner,budget)
    if not 1<=len(episodes)<=12:
        raise ValueError("number of support episodes")
    batches=[feedback(support,budget) for support in episodes]
    model=_Net(seed,(a for b in batches for _,a,_,_ in b))
    for b in batches:
        branch=_Net(model.snapshot())
        for _ in range(inner):
            branch.train_step(b,.25)
        with model.t.no_grad():
            for u,v in zip(model.parameters(),branch.parameters(),strict=True):
                u.add_(.4*(v-u))
        for _,a,_,_ in b:
            model.counts[a]+=1
    return model.snapshot()


def _signature(x):
    return {token for token,_ in x["nodes"]}


def _student_features(x):
    vals=[0.]*8
    for token,arcs in x["nodes"]:
        vals[token%8]+=1+len(arcs)/4.
    return [log1p(n)/4. for n in vals] + [log1p(x["budget"])/12.,1.]


def teacher_weight(x, source, unc):
    """Downweight predictions on novel structures or sparse teacher evidence."""
    signature=_signature(x)
    similarity=max((len(signature & s)/len(signature | s) for s in source),default=0.)
    return .65 * similarity**2 * max(0.,1.-2.*unc)


def distill(teacher, rows, teacher_support, epochs=6, budget=80):
    """Compact, novel-state-aware student from verified and teacher soft labels."""
    _limits(epochs,budget)
    _seed(teacher)
    import torch
    from torch.nn.functional import binary_cross_entropy_with_logits as loss
    batch=feedback(rows,budget)
    known=[_signature(x) for x,_,_,_ in feedback(teacher_support,budget)]
    actions=sorted({a for _,a,_,_ in batch})
    data=[];mixes=[]
    for x,a,y,_ in batch:
        teacher_row=scores(teacher,x,[a]).get(a)
        w=teacher_weight(x,known,teacher_row[2]) if teacher_row else 0.
        target=(1.-w)*y+w*teacher_row[0] if teacher_row else float(y)
        data.append((_student_features(x),actions.index(a),target))
        mixes.append(w)
    X=torch.tensor([z for z,_,_ in data],dtype=torch.float64,device="cpu")
    indexes=torch.tensor([i for _,i,_ in data],dtype=torch.long,device="cpu")
    Y=torch.tensor([y for _,_,y in data],dtype=torch.float64,device="cpu")
    params=torch.nn.Parameter(torch.zeros((len(actions),STUDENT_WIDTH),dtype=torch.float64,device="cpu"))
    def objective():
        return loss((params[indexes]*X).sum(dim=1),Y)
    before=float(objective().detach())
    for _ in range(epochs):
        g,=torch.autograd.grad(objective(),params)
        with torch.no_grad():
            params.sub_(.4*g)
    student=dict(schema="logos-student-v1",heads=dict(zip(actions,params.detach().tolist(),strict=True)))
    return student,dict(verified_feedback=len(batch),teacher_mix=mixes,
                        loss_before=before,loss_after=float(objective().detach()))


def student_scores(student,case,budget):
    _limits(1,budget)
    if (type(student) is not dict or student.get("schema")!="logos-student-v1"
            or type(student.get("heads")) is not dict or set(student["heads"])-_SUPPORT_ACTIONS
            or any(not _weights(row,STUDENT_WIDTH,limit=1000.) for row in student["heads"].values())):
        raise ValueError("student schema")
    x=encode(_case(case),case,budget)
    if x is None:
        return {}
    feats=_student_features(x)
    return {a:1./(1.+exp(-max(-24.,min(24.,sum(f*w for f,w in zip(feats,row,strict=True))))))
            for a,row in student["heads"].items()}

"""Exact finite binary decision and sensor-design certificates.
    
All inputs and proofs refer only to the stated finite observation problem.
Generating a capacity matching or checking a decoder needs no historical
corpus, model, fitted parameters or annotated example. See the separate
learning51 archive for provenance and reproduction.
"""
from __future__ import annotations
import re
from fractions import Fraction as Q

BOUND = 128
SKETCH = "fiber-error-matching/v1"

def _q(v):
    if type(v) is int and v.bit_length()<=256: return Q(v)
    if type(v) is not str or len(v)>640 or not re.fullmatch(r'-?\d+(?:/[1-9]\d*)?',v,re.ASCII):
        raise ValueError("bounded exact rational required")
    x=Q(v)
    if max(x.numerator.bit_length(),x.denominator.bit_length())>2048: raise ValueError("rational bound")
    return x


def _atoms(inst):
    if type(inst) is not dict or set(inst)!={"atoms"} or type(inst["atoms"]) is not list or not 0<len(inst["atoms"])<=BOUND:
        raise ValueError("need 1..128 weighted observations")
    out=[]
    for row in inst["atoms"]:
        if (type(row) is not list or len(row)!=3 or type(row[0]) is not str or not 0<len(row[0])<=128 or
            type(row[1]) is not int or row[1] not in (0,1)):
            raise ValueError("ill-typed observation or target")
        x=_q(row[2])
        if x<0 or max(x.numerator.bit_length(),x.denominator.bit_length())>128:
            raise ValueError("weights must be nonnegative and within input bound")
        out.append((row[0],row[1],x))
    # Prevent arithmetic growth from adversarial denominators at a short boundary.
    from math import lcm
    d=1
    for _,_,w in out:
        d=lcm(d,w.denominator)
        if d.bit_length()>1024: raise ValueError("common denominator bound")
    return out


def ambiguity51(instance):
    atoms=_atoms(instance); groups={}
    for i,(obs,bit,w) in enumerate(atoms):
        groups.setdefault(obs,[[],[]])[bit].append([i,w])
    pairs=[];amount=Q(0);dec={}
    for obs,(left,right) in sorted(groups.items()):
        w0,w1=(sum((r[1] for r in f),Q(0)) for f in (left,right))
        dec[obs]=int(w1>w0)
        i=j=0
        while i<len(left) and j<len(right):
            u,x=left[i];v,y=right[j];m=min(x,y)
            if m:
                pairs.append([u,v,str(m)]);amount+=m
            left[i][1]-=m;right[j][1]-=m
            i+=int(not left[i][1]);j+=int(not right[j][1])
    return {"kind":SKETCH,"pairs":pairs,"lower_bound":str(amount),"achieving_decoder":dec}


def verify_ambiguity51(instance,cert):
    """A primal decoder and a capacity-respecting dual matching meet exactly.
    Does not find pairs, estimate a probability or trust a proof status.
    """
    try:
        atoms=_atoms(instance)
        if type(cert) is not dict or set(cert)!={"kind","pairs","lower_bound","achieving_decoder"} or cert["kind"]!=SKETCH:return False
        p=cert["pairs"]; d=cert["achieving_decoder"]; claimed=_q(cert["lower_bound"])
        if type(p) is not list or len(p)>len(atoms) or type(d) is not dict or set(d)!={a for a,_,_ in atoms}:return False
        if any(type(v) is not int or v not in (0,1) for v in d.values()):return False
        used=[Q(0) for _ in atoms]; total=Q(0)
        for row in p:
            if type(row) is not list or len(row)!=3:return False
            i,j,w=row
            if type(i) is not int or type(j) is not int or not (0<=i<len(atoms) and 0<=j<len(atoms)):return False
            a,x,_=atoms[i];b,y,_=atoms[j];m=_q(w)
            if a!=b or x==y or m<=0:return False
            used[i]+=m;used[j]+=m;total+=m
        error=sum((q for a,b,q in atoms if d[a]!=b),Q(0))
        return total==claimed==error and all(m<=a[2] for m,a in zip(used,atoms))
    except (ValueError,TypeError,ArithmeticError):return False


def _design(data):
    if type(data) is not dict or set(data)!={"worlds","costs","max_error"}:raise ValueError("explicit sensor design required")
    c=data["costs"]; worlds=data["worlds"]; eps=_q(data["max_error"])
    if type(c) is not list or not 1<=len(c)<=6 or type(worlds) is not list or not 0<len(worlds)<=BOUND:raise ValueError("finite design bounds")
    costs=list(map(_q,c))
    if eps<0 or any(k<0 for k in costs):raise ValueError("negative cost/error tolerance")
    for r in worlds:
        if type(r) is not list or len(r)!=3 or type(r[0]) is not str or len(r[0])!=len(c) or any(x not in "01" for x in r[0]):raise ValueError("binary sensor readouts")
    _atoms({"atoms":worlds})
    return len(c),costs,worlds,eps


def _subproblem(worlds,mask):
    return {"atoms":[[''.join(c for i,c in enumerate(obs) if mask>>i&1) or '_',label,w] for obs,label,w in worlds]}


def select_sensor51(data):
    """Compose quotient-by-visible-sensors -> capacity bound -> minimum cost.
    Every rejected cheaper probe needs a lower certificate; an accepted design
    needs an achieving decision, not a heuristic or a sufficiency conjecture.
    """
    k,c,worlds,e=_design(data); priced=lambda m:sum((x for i,x in enumerate(c) if m>>i&1),Q(0))
    rejected=[]
    for m in sorted(range(1<<k),key=lambda m:(priced(m),m)):
        cert=ambiguity51(_subproblem(worlds,m))
        if _q(cert["lower_bound"])<=e:
            return {"mask":m,"cost":str(priced(m)),"certificate":cert,
                    "cheaper":[[n,w] for n,w in rejected if priced(n)<priced(m)]}
        rejected.append((m,cert))
    return {"mask":None,"cost":None,"certificate":None,"cheaper":[list(r) for r in rejected]}


def verify_sensor51(data,report):
    try:
        k,c,w,eps=_design(data)
        if type(report) is not dict or set(report)!={"mask","cost","certificate","cheaper"}:return False
        z=report["mask"]; rows=report["cheaper"]
        if type(rows) is not list or len(rows)>1<<k:return False
        goals={i:sum((v for j,v in enumerate(c) if i>>j&1),Q(0)) for i in range(1<<k)}
        if z is not None:
            if type(z) is not int or z not in goals or _q(report["cost"])!=goals[z]:return False
            cert=report["certificate"]
            if not verify_ambiguity51(_subproblem(w,z),cert) or _q(cert["lower_bound"])>eps:return False
            goals={m:s for m,s in goals.items() if s<goals[z]}
        elif report["cost"] is not None or report["certificate"] is not None:return False
        seen=set()
        for row in rows:
            if type(row) is not list or len(row)!=2:return False
            m,cert=row
            if type(m) is not int or m not in goals or m in seen or not verify_ambiguity51(_subproblem(w,m),cert) or _q(cert["lower_bound"])<=eps:return False
            seen.add(m)
        return seen==set(goals)
    except (KeyError,TypeError,ValueError,ArithmeticError):return False


CAPABILITIES=({"id":"matched_observation_lower_bound","object_type":"observation_space","relation_type":"weighted_labeled_observations","target_type":"unavoidable_error","cost":1},
              {"id":"minimum_discriminating_sensors","object_type":"sensor_design","relation_type":"weighted_sensor_worlds","target_type":"minimum_probe_cost","cost":2})


def _request(p):
    if type(p) is not dict or not set(p)<={"kind","objects","relations","target","assumptions"} or p.get("assumptions",[])!=[]:raise ValueError("unsupported assumptions")
    t=p["target"]; obj=p["objects"]; rel=p["relations"]
    if type(t) is not dict or set(t)!={"type","on"} or type(obj) is not dict or set(obj)!={t["on"]} or type(rel) is not list or len(rel)!=1:raise ValueError("unsupported target or scope")
    r=rel[0];o=obj[t["on"]]
    if type(r) is not dict or r.get("on")!=t["on"] or type(o) is not dict or set(o)!={"type"}:raise ValueError("inconsistent focus")
    for n,s in enumerate(CAPABILITIES):
        if (t["type"],o["type"],r.get("type"))!=(s["target_type"],s["object_type"],s["relation_type"]):continue
        d={k:v for k,v in r.items() if k not in {"type","on"}}
        if n==0:
            _atoms(d);work=len(d["atoms"])
        else:
            k,c,w,e=_design(d);work=len(w)*(1<<k)
        return n,d,work
    raise ValueError("unsupported relation")


def discover(problem,*,budget,ablate=()):
    try:
        n,d,work=_request(problem)
        if type(budget) is not int or budget<work or any(x in ablate for x in ("historical_learning","source_learning","learning51",CAPABILITIES[n]["id"])):
            return {"status":"open","verified":False,"work_used":0,"reason":"source-operator ablation or preflight budget"}
        cert=select_sensor51(d) if n else ambiguity51(d)
        ok=verify_sensor51(d,cert) if n else verify_ambiguity51(d,cert)
        return {"status":"verified" if ok else "open","verified":ok,"work_used":work,"certificate":cert if ok else None,
                "result":{"minimum_probe_cost":cert["cost"],"mask":cert["mask"]} if n else {"minimum_error":cert["lower_bound"]}}
    except (KeyError,TypeError,ValueError,ArithmeticError):
        return {"status":"open","verified":False,"work_used":0,"reason":"outside finite observation contract"}


def verify_candidate(problem,certificate):
    try:
        n,d,_=_request(problem)
        return verify_sensor51(d,certificate) if n else verify_ambiguity51(d,certificate)
    except (KeyError,TypeError,ValueError,ArithmeticError):return False

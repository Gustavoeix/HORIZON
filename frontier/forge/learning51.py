"""Source-grounded collision certificates, finite decision problems and experimental design.

The two source annotations were read by a human/host; the compiler does not
translate arbitrary prose. All probabilities/weights and hypothesis checks
are exact and the solver's certificate is replayed without its matching logic.
"""
from __future__ import annotations
import gzip
import hashlib
import itertools
import json
import re
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path

HOME = Path(__file__).resolve().parents[2]
INDEX = "6c2a5f093115ecf5dde74ee93f1d7a0c5fa3f6b1e9d900f079ebb3f19556566a"
REV = "25d68c071b4859f800ddbe07a3d51f37830104d2"
BLOB = "37305e19574ff62ea248fe2b255cb94d726bffba"
SOURCE = "preprints/L1-Embeddings-of-Graphs-of-Bounded-Treewidth-September-23-2026/build/02-cut-laws.tex"
BOUND = 128
GUARDS=("finite atoms","exact nonnegative weights","binary target","decision constant on equal observations")
ROWS = (
 ("c803975eefa9d0239d4ee24875bd237d0df8a836267a2c06c9381ce3281ab02a",16246,461,"aeb636e9eb1abd22673cbf8555ba6d0ce727f4fa3e406a39bbeaa69d34c5d0d7",
  "6a1f3738cf0685dfeb12876993ba0c531cccb789891be23c2d58dc0f2d8427a2","lem:height-gap",["eq:uncertainty-symmetrization"],"opposite threshold halves"),
 ("a09919860c24229b664bfc055f179efe5db02b895444a45908a098a19acaa592",17302,866,"c29790d1748b79910f10a2713b7da33270d916153ba3241740c35cecfc3ae1d7",
  "18565c8fc044c62b937bb20dc922808d289e375da8f9598e7a32e83d43084823","lem:launch-gap",["eq:uncertainty-symmetrization","eq:launch-uncertainty","eq:sweep-separation","eq:paired-separation"],"opposite perturbations at a common threshold"))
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


def _ir(source):
    # Typed shared term DAG. Source-specific constructors are quoted, not Python.
    obj={"sort":"paired experiment","origin":source}
    return ["lower-bound",["sum",["weight",obj]],["if-equal",["observation",obj]],
            ["if-opposite",["target",obj]],["capacity",obj],["hypotheses",*GUARDS]]


def antiunify51(left,right):
    """Least general generalization on this closed, typed acyclic term language.
    Equal differences reuse their variable; unlike assumptions cannot be erased.
    """
    memo={}
    def go(a,b,depth):
        if depth>16: raise ValueError("term depth")
        if a==b:return a
        if type(a) is list and type(b) is list and a and b and a[0]==b[0] and len(a)==len(b):
            return [a[0],*(go(x,y,depth+1) for x,y in zip(a[1:],b[1:]))]
        if type(a) is dict and type(b) is dict and set(a)==set(b)=={"sort","origin"} and a["sort"]==b["sort"]=="paired experiment":
            k=(a["origin"],b["origin"]); memo.setdefault(k,"p"+str(len(memo)))
            return {"sort":a["sort"],"var":memo[k]}
        raise ValueError("incompatible typed dependencies or guards")
    return go(left,right,0)


def _kernel_proof():
    # Counterfactual decoder value d is the same on both atoms. Since targets
    # differ, their two error coefficients add to 1, for arbitrary matched m>=0.
    return [[a,b,d,int(a!=d),int(b!=d)] for a,b in ((0,1),(1,0)) for d in (0,1)]


def _recheck_kernel(proof):
    expected={(a,b,d) for a in (0,1) for b in (0,1) if a!=b for d in (0,1)}
    if type(proof) is not list or len(proof)!=4: return False
    for r in proof:
        if type(r) is not list or len(r)!=5 or any(type(x) is not int for x in r): return False
        a,b,d,x,y=r
        if (a,b,d) not in expected or x!=abs(a-d) or y!=abs(b-d) or x+y!=1:return False
        expected.remove((a,b,d))
    return not expected


def _compile(rows):
    if tuple(r[0] for r in rows)!=tuple(r[0] for r in ROWS):raise ValueError("two authenticated independent proof spans required")
    schema=antiunify51(_ir(rows[0][-1]),_ir(rows[1][-1]))
    p={"sort":"paired experiment","var":"p0"}
    expected=["lower-bound",["sum",["weight",p]],["if-equal",["observation",p]],["if-opposite",["target",p]],["capacity",p],["hypotheses",*GUARDS]]
    if schema!=expected or not _recheck_kernel(_kernel_proof()):raise ValueError("unsupported/unverified proof graph")
    return {"id":SKETCH,"schema":schema,"proof":_kernel_proof(),
            "operator":"match-then-certify","source_ids":[r[0] for r in rows]}


@lru_cache(maxsize=2)
def _load_index(root):
    z=(Path(root)/"knowledge/source40.links.gz").read_bytes()
    if hashlib.sha256(z).hexdigest()!=INDEX:raise ValueError("historical index changed")
    idx=json.loads(gzip.decompress(z))
    for h,off,size,body,*_ in ROWS:
        if idx.count(["M336",h,SOURCE,BLOB,"proof",off,size,body])!=1:raise ValueError("unlinked source")
    return len(idx),len({row[0] for row in idx})


def _historical(root):
    _load_index(str(Path(root).resolve()))
    return _compile(ROWS)


def ambiguity51(instance,*,root=None):
    program=_historical(root or HOME)
    if program["operator"]!="match-then-certify" or program["id"]!=SKETCH:
        raise ValueError("no matching operator was admitted")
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


def _sweep(heights,M,z,observed):
    # Exact cell integration. Endpoints have zero Lebesgue mass, not sampled.
    cuts=sorted({-M,M,*heights}); out=[]
    for u,v in zip(cuts,cuts[1:]):
        t=(u+v)/2
        bits=[int(a>t) for a in heights];label=''.join(str(bits[i]) for i in observed) or '_'
        out.append([label,bits[z],str(v-u)])
    return out


def replay_source51(mode,h,observed,z,M,delta,*,root=None):
    """Compile one rational finite instance of the SOURCE uncertainty conclusion.
    The distance/separation claim of the second lemma is NOT admitted here.
    """
    if type(h) is not list or not 1<=len(h)<=12 or type(observed) is not list or len(observed)>12 or len(set(observed))!=len(observed):
        raise ValueError("finite indexed height family required")
    if any(type(i) is not int or not 0<=i<len(h) for i in [*observed,z]):raise ValueError("bad coordinate")
    M=_q(M);a=list(map(_q,h))
    if M<=0 or any(abs(x)>M for x in a):raise ValueError("cutoff")
    if mode=="height-gap":
        t=_q(delta)
        if not (0<t<=M-abs(a[z])) or any(abs(a[i]-a[z])<t for i in observed):raise ValueError("uncertified empty band")
        atoms=_sweep(a,M,z,observed);bound=t
    elif mode=="paired-launch":
        if type(delta) is not list or len(delta)!=len(h):raise ValueError("perturbation dimensions")
        g=list(map(_q,delta));f=[x+y for x,y in zip(a,g)];k=[x-y for x,y in zip(a,g)]
        if any(g[i] for i in observed) or any(abs(x)>M for x in f+k):raise ValueError("observations moved or cutoff")
        atoms=_sweep(f,M,z,observed)+_sweep(k,M,z,observed);bound=2*abs(g[z])
    else:raise ValueError("unknown source fragment")
    # Complement every complete binary assignment and average its measure.
    sym=[]
    for obs,b,w in atoms:
        ww=str(_q(w)/2)
        sym.extend([[obs,b,ww],[obs.translate(str.maketrans("01","10")),1-b,ww]])
    instance={"atoms":sym};cert=ambiguity51(instance,root=root)
    if not verify_ambiguity51(instance,cert) or _q(cert["lower_bound"])<bound:raise ArithmeticError("source uncertainty certificate rejected")
    return {"fragment":mode,"source_lower_bound":str(bound),"instance":instance,"certificate":cert}


def _source_risk_replay(profiles,observed,z,M,inst):
    """Direct integration by intersecting half-lines, independent of the sweep's cells."""
    table={}
    for o,b,x in _atoms(inst):table[o,b]=table.get((o,b),Q(0))+x
    for bits in itertools.product((0,1),repeat=len(observed)):
        o=''.join(map(str,bits)) or '_'
        for bit in (0,1):
            q=Q(0)
            for f in profiles:
                for flip in (0,1):
                    lo,hi=-M,M
                    for k,v in zip([*observed,z],[*bits,bit]):
                        if v^flip:hi=min(hi,f[k])
                        else:lo=max(lo,f[k])
                    q+=max(Q(0),hi-lo)/2
            if q!=table.pop((o,bit),Q(0)):return False
    return not table


def source_controls51(root=None):
    # Different branch geometries, empty observation, coincident heights,
    # perturbed target on both sides of multiple observed thresholds.
    cases=[("height-gap",[-2,0,3],[0,2],1,4,2),
           ("height-gap",[0],[],0,2,2),
           ("paired-launch",[0,0,1],[0,2],1,4,[0,3,0]),
           ("paired-launch",[1,1,1],[0,2],1,3,[0,0,0])]
    ans=[]
    for mode,h,p,z,M,v in cases:
        r=replay_source51(mode,h,p,z,M,v,root=root)
        fs=[list(map(Q,h))] if mode=="height-gap" else [[Q(x)+k*Q(y) for x,y in zip(h,v)] for k in (-1,1)]
        if not _source_risk_replay(fs,p,z,Q(M),r["instance"]):raise ArithmeticError("source re-integration failed")
        ans.append({"source":mode,"attained_error":r["certificate"]["lower_bound"],"proposed_lower_bound":r["source_lower_bound"]})
    return ans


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


def select_sensor51(data,*,root=None):
    """Compose quotient-by-visible-sensors -> historical bound -> minimum cost.
    Every rejected cheaper probe needs a lower certificate; an accepted design
    needs an achieving decision, not a heuristic or a sufficiency conjecture.
    """
    k,c,worlds,e=_design(data); priced=lambda m:sum((x for i,x in enumerate(c) if m>>i&1),Q(0))
    rejected=[]
    for m in sorted(range(1<<k),key=lambda m:(priced(m),m)):
        cert=ambiguity51(_subproblem(worlds,m),root=root)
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


def _brute51(worlds):
    # All deterministic decisions evaluated without fiber grouping or matching.
    atoms=_atoms({"atoms":worlds}); names=sorted({a for a,b,w in atoms})
    if len(names)>12:raise ValueError("brute baseline bound")
    best=None
    for d in itertools.product((0,1),repeat=len(names)):
        val=sum((w for a,b,w in atoms if b!=d[names.index(a)]),Q(0))
        best=val if best is None else min(best,val)
    return best,len(atoms)*(1<<len(names))


def transfer_benchmark51(root=None):
    # Fixed after reading both historical proofs. These are transfer controls,
    # not blinded or independently sampled evidence of research performance.
    inputs=[{"atoms":[["red",0,"1/3"],["red",1,"1/2"],["blue",1,2],["red",0,"1/4"]]},
            {"atoms":[[str(i%5),(i//3)%2,1+(i%4)] for i in range(16)]}]
    out=[]
    for inst in inputs:
        c=ambiguity51(inst,root=root);ref,trials=_brute51(inst["atoms"])
        if not verify_ambiguity51(inst,c) or _q(c["lower_bound"])!=ref:raise ArithmeticError("decoder baseline disagreement")
        out.append({"exact_risk":str(ref),"atom_count":len(inst["atoms"]),"matching_edges":len(c["pairs"]),
                    "enumerated_decision_atom_evaluations":trials})
    # Recover a hidden binary property with two cheap probes instead of the
    # expensive direct probe. Duplicate worlds and unequal priors are allowed.
    design={"costs":[2,3,9],"max_error":0,
            "worlds":[["000",0,"1/2"],["011",1,2],["101",1,1],["110",0,3]]}
    d=select_sensor51(design,root=root)
    if not verify_sensor51(design,d):raise ArithmeticError("failed minimum probe certificate")
    if d["mask"]!=3 or _q(d["cost"])!=5:raise ArithmeticError("wrong control result")
    return {"decoder_instances":out,"minimum_sensor_cost":d["cost"],"sensor_mask":d["mask"],
            "cheaper_designs_certified":len(d["cheaper"]),"general_utility_shown":False,
            "comparison":"Exhaustive decision enumeration avoided; summing minority weights by fiber is already linear. No gain over that classical rule claimed."}


def audit_corpus51(root=None,source_path=None):
    """Fresh index join and optional complete original source reattachment.
    Upstream copyrighted text is not vendored; see pinned references in result.
    """
    root=Path(root or HOME)
    _load_index.cache_clear()  # explicit audits reauthenticate bytes after any in-process edits
    count,papers=_load_index(str(root.resolve()));schema=_historical(root)
    if source_path is not None:
        from frontier.recover40 import parse
        path=Path(source_path)
        if path.suffix!=".tex" or path.stat().st_size>2_000_000:raise ValueError("expected bounded pinned TeX")
        src=dict(parse(path,BLOB))
        for h,off,size,body,statement,label,refs,origin in ROWS:
            p=src[h];s=src[statement]
            if (p["kind"]!="proof" or (p["offset"],p["size"])!=(off,size) or p["references"]!=refs or
                s["kind"]!="lemma" or "\\label{"+label+"}" not in s["body"] or
                not (s["offset"]<off and not any(s["offset"]<r["offset"]<off for r in src.values())) or
                hashlib.sha256(json.dumps(p["body"],ensure_ascii=False).encode()).hexdigest()!=body):
                raise ValueError("pinned proof, dependencies or statement mismatch")
    controls=source_controls51(root)
    transfers=transfer_benchmark51(root)
    return {"revision":REV,"repository":"openai/math","path":SOURCE,"git_blob":BLOB,
            "source_linked_records":count,"manuscripts":papers,"parsed_statements_in_this_pass":2,
            "source_replayed_this_invocation":source_path is not None,
            "source_authentication":"original blob + parsed theorem/proof" if source_path is not None else "pinned historical index; original file not re-read this invocation",
            "manual_semantic_annotations":2,"extracted_fragments":2,"independently_replayed_rational_fragment_instances":len(controls),
            "verified_common_pointwise_inference_rules":1,"full_historical_proofs_verified":0,
            "executable_historical_operators":1,"validated_generalizations_in_finite_scope":1,
            "transfer_domains":["finite decision theory","minimum-cost binary sensor design"],"uninterpreted_rows_this_pass":count-2,
            "proof_fragments":[{"paper":"M336","trajectory":r[0],"statement_hash":r[4],"statement_label":r[5],"proof_offset":r[1],
                "proof_length":r[2],"proof_digest":r[3],"source_dependencies":r[6],"construction":r[7]} for r in ROWS],
            "learned_contract":schema,"source_controls":controls,"transfer_controls":transfers,
            "scope":"Rational finite threshold-instance reconstruction and a general binary pointwise certificate rule. Neither original universal real lemma is formally certified here. No full proofs or corpus-wide semantic assimilation.",
            "accounting":"Two source-selected host interpretations; no model calls in the runtime. Compiled at most one reusable schema. The two source spans come from one manuscript."}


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


def _minority51(atoms):
    """Classical linear baseline, not the certificate generator."""
    groups={}
    for o,b,w in atoms:groups.setdefault(o,[Q(0),Q(0)])[b]+=w
    return sum((min(a,b) for a,b in groups.values()),Q(0))


def library_controls51(root=None,source_path=None):
    """Paired local timings, no model bills. All four libraries get the same
    bounded exhaustive fallback and frozen tasks. Legacy type checks are real;
    timings are observations, not reproducible constants or calibrated costs.
    """
    from time import perf_counter_ns as ns
    from . import library as old
    from statistics import median
    root=Path(root or HOME); start=ns();_load_index.cache_clear()
    extraction=audit_corpus51(root,source_path=source_path); cold=ns()-start
    # Previously stored coefficient modules cannot apply to observation spaces;
    # do not compare against inventories those snapshots did not contain.
    goal={"kind":"polynomial_antidifference","variables":["k"],"index":"k","terms":[["1",[0]]]}
    proof={"kind":"polynomial_difference_identity","variables":["k"],"index":"k","primitive":[["1",[1]]]}
    existing=old.learn(old.empty(),goal,proof)
    tasks=[
        {"atoms":[["one",0,2],["one",1,3]]},
        {"atoms":[[str(i%6),(i+i//5)%2,1+i%3] for i in range(24)]},
        {"atoms":[[str(i%7),(i//4)%2,1+(i*i)%5] for i in range(35)]},
    ]
    # A positive applicability control for the source-only library: the input
    # includes the original height data, not a label asserting applicability.
    source_args=("paired-launch",[-4,-2,0,2,4,0],[0,1,2,3,4],5,8,[0,0,0,0,0,5])
    source_case=replay_source51(*source_args,root=root)
    tasks.append(source_case["instance"])
    budget=320
    configs={}
    for name in ("empty","existing","new_specialized","generalized"):
        measurements=[];work=[];scores=[];used=[]
        for ix,inst in enumerate(tasks):
            times=[]; w=0; answer=None; method=None
            for _ in range(5):
                start=ns();atoms=_atoms(inst)
                if name!="empty":
                    try:old.reuse(existing,{"kind":"finite_decision_problem","atoms":inst["atoms"]})
                    except ValueError:pass
                specialized=None
                if name=="new_specialized" and ix==len(tasks)-1:
                    run=replay_source51(*source_args,root=root)
                    if run["instance"]==inst: specialized=run["certificate"]
                if specialized is not None:
                    if not verify_ambiguity51(inst,specialized):raise ArithmeticError("source replay rejected")
                    answer=specialized["lower_bound"];w=3*len(atoms)+len(specialized["pairs"])
                    method="source applicable: reconstruct threshold worlds and replay";end=ns()
                elif name=="generalized":
                    pre=ns();cert=ambiguity51(inst,root=root);after=ns()
                    if not verify_ambiguity51(inst,cert):raise ArithmeticError("replay rejected")
                    end=ns();answer=cert["lower_bound"];w=3*len(atoms)+len(cert["pairs"]);method="verified primal/dual"
                else:
                    w=len(atoms)*(1<<len({a for a,_,_ in atoms}))
                    if w<=budget:
                        exact,_=_brute51(inst["atoms"]);answer=str(exact);method="all decision rules"
                    else:
                        w=0;answer=None;method="rejected exhaustive cost at preflight"
                    end=ns()
                times.append(end-start)
            if answer is not None and _q(answer)!=_minority51(_atoms(inst)):raise ArithmeticError("wrong transfer")
            scores.append(answer);work.append(w);measurements.append(int(median(times)));used.append(method)
        configs[name]={"solved":sum(a is not None for a in scores),"answers":scores,"method":used,
                       "work":work,"median_total_ns_in_5_runs":measurements}
    classical=[]
    for inst in tasks:
        times=[]
        for _ in range(5):
            start=ns();a=_minority51(_atoms(inst));times.append(ns()-start)
        classical.append({"answer":str(a),"median_total_ns":int(median(times))})
    return {"same_inputs":len(tasks),"common_budget":budget,"score":"verified exact value or open",
            "work_model":"fallback counts atom/decision evaluations; generalized counts 3 atom passes plus certificate matches. Counts are not interchangeable CPU measurements.",
            "configurations":configs,"classical_minority_baseline":classical,"cold_local_audit_ns":cold,
            "source_file_reread":extraction["source_replayed_this_invocation"],
            "interpretation":"One source applicability control and three transfer decision tables. On transfer inputs specialists without generalization have no typed route. Alternative linear-time classical aggregation also solves all cases; not an improvement over that algorithm.",
            "unmeasured":["host reading/annotation time and tokens","historical acquisition cost","network fetch cost","future storage and maintenance","Astra comparison"]}

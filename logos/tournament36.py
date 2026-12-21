"""Resumable tournament with independently checked inter-strategy cuts."""
from dataclasses import replace
import json

from . import deep_search
from .dialektike import propose_cuts
from .mixed_search import _formula, _read_frame
from .morphe import key, wire

_LANES = ("deduction", "bidirectional", "abduction")
_MAX_LEMMAS = 6
_MAX_CANDIDATES = 8
_MAX_SEEN = 3072
_MAX_CURSOR_BYTES = 166000
_MAX_HISTORY = 48
_MAX_ROUNDS = 256


def _root(s):
    return key([s.O, s.gamma, s.G])


def _request(s, d):
    methods = d.get("tournament_strategies", list(_LANES))
    candidates = d.get("tournament_lemmas", [])
    quantum = d.get("tournament_quantum", 24)
    patience = d.get("tournament_patience", 2)
    if (not isinstance(methods, (list, tuple)) or not methods
        or any(type(m) is not str or m not in _LANES for m in methods)
        or len(set(methods)) != len(methods)
        or not isinstance(candidates, (list, tuple)) or len(candidates) > _MAX_CANDIDATES
        or type(quantum) is not int or not 1 <= quantum <= 256
        or type(patience) is not int or not 1 <= patience <= 8):
        raise ValueError("bounded tournament options")
    try:
        supplied = [_formula(s.O, x) for x in candidates]
    except KeyError:
        raise ValueError("ill-typed tournament lemma") from None
    # Only existing typed condition formulas serve as automatic conjectures.
    hinted = propose_cuts(s.gamma, s.G[0]) if "abduction" in methods else ()
    proposals = tuple(x for x in dict.fromkeys((*supplied,*hinted))
                      if x not in s.gamma and x != s.G[0])[:_MAX_CANDIDATES]
    engine = {k:d[k] for k in ("ablate","search_bridges","search_lemmas") if k in d}
    return tuple(methods), proposals, quantum, patience, engine


def replay(s, certificate):
    """Verify typed cut chain and optionally the original goal. No tournament run."""
    try:
        if (not isinstance(certificate,dict) or type(certificate.get("schema")) is not int
            or certificate["schema"]!=1 or certificate.get("root")!=_root(s)):
            return None
        bank=certificate.get("lemmas")
        if not isinstance(bank,(list,tuple)) or len(bank)>_MAX_LEMMAS:
            return None
        context=s.gamma
        findings=[]
        for row in bank:
            if not isinstance(row,dict) or set(row)!={"lemma","proof"}:
                return None
            lemma=_formula(s.O,row["lemma"])
            if lemma in context or lemma==s.G[0]:
                return None
            if not deep_search.verify(replace(s,gamma=context,G=(lemma,)),row["proof"]):
                return None
            findings.append(lemma)
            context=context+(lemma,)
        terminal=certificate.get("residual")
        if terminal is None:
            return dict(status="partial",lemmas=findings) if findings else None
        if not deep_search.verify(replace(s,gamma=context),terminal):
            return None
        return dict(status="proved",lemmas=findings,goal=s.G[0])
    except (TypeError,ValueError,KeyError,IndexError,RecursionError):
        return None


def verify(s, certificate):
    verdict=replay(s,certificate)
    return bool(verdict and verdict["status"]=="proved")


def _certificate(s, lemmas, closure=None):
    return dict(schema=1,root=_root(s),lemmas=lemmas,residual=closure)


def _lane(kind, i=0):
    return dict(kind=kind,candidate=i,rounds=0,spent=0,novel=0,quiet=0,
                status="active",cursor=None)


def _lanes(methods, proposals, s, bank):
    known=set(s.gamma)|{_formula(s.O,b["lemma"]) for b in bank}
    routes=[_lane(k) for k in methods]
    if len(bank)<_MAX_LEMMAS:
        routes.extend(_lane("lemma",i) for i,t in enumerate(proposals) if t not in known)
    return routes


def _engine(route, options):
    out=dict(options)
    out.update(deep_policy="adaptive",
               deep_bidirectional=route["kind"]=="bidirectional",
               search_abduction=route["kind"]=="abduction")
    return out


def _shape(a):
    # External cursors are hints. The final derivation is always independently
    # checked; invalid shapes are rejected before the scheduling step.
    return (isinstance(a,dict) and a.get("status") in ("active","open","stagnant","memory")
            and a.get("kind") in (*_LANES,"lemma")
            and all(type(a.get(k)) is int and a[k]>=0
                    for k in ("candidate","rounds","spent","novel","quiet"))
            and (a.get("cursor") is None or isinstance(a["cursor"],dict)))


def _restore(s, d, checkpoint):
    methods, candidates, quantum, patience, options=_request(s,d)
    bind=key([_root(s),methods,candidates,quantum,patience,options])
    if checkpoint:
        if (not isinstance(checkpoint,dict) or checkpoint.get("binding")!=bind
            or checkpoint.get("route")!="strategy_tournament36"
            or len(wire(checkpoint))>_MAX_CURSOR_BYTES):
            raise ValueError("tournament cursor binding")
        z=json.loads(wire(checkpoint))
        if (not isinstance(z.get("bank"),list) or len(z["bank"])>_MAX_LEMMAS
            or not isinstance(z.get("lanes"),list) or len(z["lanes"])>len(_LANES)+_MAX_CANDIDATES
            or not all(_shape(a) and (a["kind"]!="lemma" or a["candidate"]<len(candidates))
                       and (a["kind"]=="lemma" or a["kind"] in methods) for a in z["lanes"])
            or not isinstance(z.get("seen"),list) or len(z["seen"])>_MAX_SEEN
            or any(type(h) is not str or len(h)!=64 for h in z["seen"])
            or len(set(z["seen"]))!=len(z["seen"])
            or not isinstance(z.get("history"),list) or len(z["history"])>_MAX_HISTORY
            or any(type(z.get(k)) is not int or not 0 <= z[k] <= _MAX_ROUNDS
                   for k in ("rounds","retired","memory_retires","generation"))):
            raise ValueError("tournament cursor format")
        if z["bank"] and replay(s,_certificate(s,z["bank"])) is None:
            raise ValueError("unverified reference lemma in tournament cursor")
    else:
        z=dict(route="strategy_tournament36",binding=bind,bank=[],lanes=_lanes(methods,candidates,s,[]),
               seen=[],history=[],rounds=0,retired=0,memory_retires=0,generation=0)
    return z,methods,candidates,quantum,patience,options


def _select(z):
    live=[a for a in z["lanes"] if a["status"]=="active"]
    if not live:
        return None
    fair=z["rounds"]%6==5
    if fair:
        return min(live,key=lambda a:(a["rounds"],a["spent"]))
    # A novel lane gets an initial trial; subsequent score is a simple work-
    # normalized novelty rate, not a claim that search discovery proves more.
    return max(live,key=lambda a:(a["rounds"]==0,
                (a["novel"]+1)/(a["spent"]+4)-.05*a["quiet"],-a["spent"]))


def _checked_local_lemma(s, deep, candidates):
    cur=deep.get("cursor")
    if not isinstance(cur,dict):
        return None
    # A closed local subgoal from a narrower/fresh scope cannot be exported.
    nodes=cur.get("nodes",{})
    for h,n in sorted(nodes.items(),key=lambda kv:-kv[1]["birth"]):
        if n["status"]!="proved":
            continue
        env, ctx, lemma=_read_frame(n["frame"])
        if env!=s.O or ctx!=s.gamma or lemma not in candidates:
            continue
        cert=deep_search._extract(dict(cur,root=h))
        if deep_search.verify(replace(s,G=(lemma,)),cert):
            return dict(lemma=lemma,proof=cert)
    return None


def _novel(r, seen):
    if "certificate" in r:
        ids=[x["id"] for x in r["certificate"]["steps"]]
    else:
        ids=sorted(r.get("cursor",{}).get("nodes",{}))
    new=[x for x in ids if x not in seen]
    room=max(0,_MAX_SEEN-len(seen))
    seen.update(new[:room])
    return min(room,len(new))


def _cap(z):
    # Preserve original proved lemmas. Drop the most expensive unresolved
    # frontier only if a portable bounded cursor cannot otherwise be emitted.
    while len(wire(z))>_MAX_CURSOR_BYTES:
        live=[a for a in z["lanes"] if a.get("cursor") is not None]
        if not live:
            return False
        victim=max(live,key=lambda a:len(wire(a["cursor"])))
        victim["cursor"]=None
        victim["status"]="memory"
        z["memory_retires"]+=1
    return True


def run(s, d, budget=256, checkpoint=None):
    """Resume independent lanes and combine only certified intermediate results."""
    if type(budget) is not int or not 1<=budget<=100000:
        raise ValueError("tournament budget")
    z,methods,candidates,quantum,patience,opts=_restore(s,d,checkpoint)
    used=0
    seen=set(z["seen"])
    while used<budget and z["rounds"]<_MAX_ROUNDS:
        a=_select(z)
        if a is None:
            break
        ctx=s.gamma+tuple(_formula(s.O,p["lemma"]) for p in z["bank"])
        current=replace(s,gamma=ctx)
        lemma_lane=a["kind"]=="lemma"
        target=candidates[a["candidate"]] if lemma_lane else s.G[0]
        unit=min(quantum,budget-used)
        stage=replace(current,G=(target,))
        r=deep_search.run(stage,_engine(a,opts),unit,a["cursor"])
        spent=max(1,r["spent"])
        if spent>unit:
            raise ValueError("tournament lane exceeded its allowance")
        used+=spent
        z["rounds"]+=1
        a["spent"]+=spent;a["rounds"]+=1
        novel=_novel(r,seen)
        z["seen"]=sorted(seen)
        a["novel"]+=novel
        gain=None
        if r["status"]=="proved":
            if not deep_search.verify(stage,r["certificate"]):
                raise ValueError("unverified tournament closure")
            if not lemma_lane:
                done=_certificate(s,z["bank"],r["certificate"])
                if not verify(s,done):
                    raise ValueError("composed proof does not replay")
                z["history"].append(dict(lane=a["kind"],spent=spent,novel=novel,outcome="proved"))
                return _result(z,used,"proved",done)
            gain=dict(lemma=target,proof=r["certificate"])
        elif len(z["bank"])<_MAX_LEMMAS:
            open_targets=tuple(x for x in candidates if x not in ctx)
            if open_targets:
                gain=_checked_local_lemma(current,r,open_targets)
        if gain is not None and len(wire(_certificate(s,[*z["bank"],gain])))>_MAX_CURSOR_BYTES//2:
            a["status"]="memory";a["cursor"]=None
            z["memory_retires"]+=1
            outcome="lemma_exceeds_portable_bank"
        elif gain is not None:
            if len(z["bank"])>=_MAX_LEMMAS:
                raise ValueError("tournament lemma cap")
            z["bank"].append(gain)
            checked=replay(s,_certificate(s,z["bank"]))
            if not checked:
                raise ValueError("invented lemma did not replay in scope")
            z["generation"]+=1
            z["lanes"]=_lanes(methods,candidates,s,z["bank"])
            outcome="verified_lemma"
        elif r["status"]!="suspended":
            a["cursor"]=None;a["status"]="open"
            outcome="local_open"
        else:
            a["quiet"]=a["quiet"]+1 if not novel else 0
            if a["quiet"]>=patience:
                a["cursor"]=None;a["status"]="stagnant"
                z["retired"]+=1
                outcome="stagnant_without_novelty"
            else:
                a["cursor"]=r["cursor"]
                outcome="pending"
        z["history"].append(dict(lane=a["kind"],spent=spent,novel=novel,outcome=outcome))
        z["history"]=z["history"][-_MAX_HISTORY:]
        if not _cap(z):
            break
    partial=_certificate(s,z["bank"]) if z["bank"] else None
    pending=z["rounds"]<_MAX_ROUNDS and _select(z) is not None and _cap(z)
    result=_result(z,used,"suspended" if pending else "open",partial)
    if pending:
        result["cursor"]=z
    else:
        result["reason"]="round cap" if z["rounds"]>=_MAX_ROUNDS else "no portable productive pending lane"
    return result


def _result(z, work, status, evidence):
    out=dict(status=status,spent=work,scope="exact typed submitted sequent",
             rounds=z["rounds"],verified_lemmas=len(z["bank"]),
             novelty=len(z["seen"]),retired=z["retired"],memory_retires=z["memory_retires"],
             trace=z["history"][-_MAX_HISTORY:])
    if evidence is not None:
        out["certificate"]=evidence
    return out

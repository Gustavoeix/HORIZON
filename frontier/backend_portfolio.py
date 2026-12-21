"""Scoped PRAXIS portfolio: route, compose, and independently replay exact claims."""
from hashlib import sha256
from math import gcd, lcm
from time import monotonic
import json

from .optional_math import ALIASES, MATRIX, certify, invoke_backend, qparse, request_for, vec

SCHEMA = "frontier-praxis-portfolio-v1"
PLAN = {
    "polynomial_gcd": ("sympy", "flint", "gp", "singular", "sage"),
    "graph_distance": ("networkx",),
    "independent_set": ("scipy",),
    "bounded_linear_witness": ("z3", "cvc5"),
    "permutation_order": ("gap",),
}

def _digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def _instance(request):
    op=request.get("operation")
    if op in PLAN:
        return request_for(request,op)
    if op=="polynomial_common_gcd":
        polys=request.get("polynomials")
        if type(polys) is not list or not 2<=len(polys)<=8:
            raise ValueError("common gcd requires 2–8 polynomials")
        return {"operation":op,"polynomials":[vec(p,-2**32,2**32,25) for p in polys]}
    raise ValueError("unsupported typed portfolio operation")

def _candidate(q,e):
    if type(e) is not dict:
        return None
    match q["operation"]:
        case "polynomial_gcd": return e["coefficients"]
        case "graph_distance": return None if e.get("distance") is None else e["path"]
        case "independent_set": return e["witness"]
        case "bounded_linear_witness": return e["assignment"]
        case "permutation_order": return e["order"]
        case _: return None

def _recheck(q,e):
    try:
        return type(e) is dict and certify(q,_candidate(q,e))==e
    except (KeyError,TypeError,ValueError,ZeroDivisionError,ArithmeticError):
        return False

def _semantic_key(q,e):
    # Witnesses to the same existential claim may legitimately differ.
    op=q["operation"]
    if op=="bounded_linear_witness":
        return True
    k={"polynomial_gcd":"coefficients","graph_distance":"distance",
       "independent_set":"maximum","permutation_order":"order"}[op]
    return e[k]

def _order(q,allowed):
    names=list(PLAN[q["operation"]])
    if q["operation"]=="polynomial_gcd" and max(len(q["a"]),len(q["b"]))>=13:
        names[0],names[1]=names[1],names[0]
    return [b for b in names if allowed is None or b in allowed]

def _bounded_int(d,k,a,b,value):
    v=d.get(k,value)
    if type(v) is not int or not a<=v<=b:
        raise ValueError("portfolio "+k)
    return v

def _allowed(d):
    raw=d.get("allowed_backends")
    if raw is None:
        return None
    if type(raw) is not list or not raw or len(raw)>len(MATRIX) or any(type(x) is not str for x in raw):
        raise ValueError("portfolio allowed_backends")
    values=[ALIASES.get(x,x) for x in raw]
    if len(values)!=len(set(values)) or any(x not in MATRIX for x in values):
        raise ValueError("unknown or repeated portfolio backend")
    return set(values)

def _primitive(e):
    # Q[x] gcd is unchanged by nonzero rational rescaling.
    c=[qparse(x) for x in e["coefficients"]]
    den=lcm(*(x.denominator for x in c))
    ints=[int(x*den) for x in c]
    g=gcd(*ints)
    return [x//g for x in ints] if g else [0]

def _fold_request(a,b):
    return request_for(dict(a=a,b=b),"polynomial_gcd")

def _step(q,allowed,quorum,meter):
    names=_order(q,allowed)
    if len(names)<quorum:
        return {"status":"open","reason":"structural backend quorum unavailable"}
    accepted=[]
    for name in names:
        remaining=meter["deadline"]-monotonic()
        if remaining<1 or meter["left"]<=0:
            break
        meter["left"]-=1
        raw=invoke_backend(dict(q,backend=name,seconds=max(1,min(30,int(remaining)))))
        status=raw["status"]
        row={"backend":name,"status":status}
        meter["attempts"].append(row)
        if status!="verified":
            continue
        e=raw.get("evidence")
        if not _recheck(q,e):
            row["status"]="invalid_evidence"
            return {"status":"conflict","reason":"backend output failed independent replay"}
        if accepted and _semantic_key(q,e)!=_semantic_key(q,accepted[0]["evidence"]):
            row["status"]="disagreed_after_replay"
            return {"status":"conflict","reason":"individually replayed evidence disagreed"}
        accepted.append({"backend":name,"evidence":e})
        if len(accepted)==quorum:
            return {"status":"verified","step":{"input_sha256":_digest(q),"checked":accepted}}
    return {"status":"open","reason":"verified quorum not reached",
            "accepted_backends":[w["backend"] for w in accepted]}

def replay_portfolio(d,receipt):
    """Recheck mathematical content without invoking any external program.

    Recorded engine names are metadata, not attestation. This replays proof
    scope/evidence, not provenance or statistical independence of engines.
    """
    try:
        q=_instance(d)
        if (type(receipt) is not dict or receipt.get("schema")!=SCHEMA
                or receipt.get("input_sha256")!=_digest(q) or type(receipt.get("steps")) is not list):
            return False
        steps=receipt["steps"]
        quorum=receipt.get("quorum")
        if type(quorum) is not int or not 1<=quorum<=3:
            return False
        poly=q["operation"]=="polynomial_common_gcd"
        if len(steps)!=(len(q["polynomials"])-1 if poly else 1):
            return False
        a=q["polynomials"][0] if poly else None
        final=None
        for i,stage in enumerate(steps):
            sub=_fold_request(a,q["polynomials"][i+1]) if poly else q
            if type(stage) is not dict or stage.get("input_sha256")!=_digest(sub):
                return False
            c=stage.get("checked")
            if type(c) is not list or len(c)!=quorum:
                return False
            if any(type(w) is not dict or w.get("backend") not in PLAN[sub["operation"]]
                   or not _recheck(sub,w.get("evidence")) for w in c):
                return False
            first=c[0]["evidence"]
            if len({w["backend"] for w in c})!=quorum or any(
                _semantic_key(sub,w["evidence"])!=_semantic_key(sub,first) for w in c
            ):
                return False
            final=first
            if poly:
                a=_primitive(final)
        return receipt.get("evidence")==final
    except (KeyError,TypeError,ValueError,ZeroDivisionError,ArithmeticError):
        return False

def invoke_portfolio(d):
    q=_instance(d)
    backend=d.get("backend","auto")
    if backend=="replay":
        receipt=d.get("receipt")
        return {"status":"verified","level":"E2","evidence":receipt["evidence"]} if replay_portfolio(d,receipt) else {"status":"rejected"}
    if backend not in ("auto","portfolio"):
        raise ValueError("portfolio backend")
    allowed=_allowed(d)
    quorum=_bounded_int(d,"quorum",1,3,2 if backend=="portfolio" else 1)
    budget=_bounded_int(d,"max_attempts",1,24,12)
    seconds=_bounded_int(d,"seconds",1,60,20)
    meter={"deadline":monotonic()+seconds,"left":budget,"attempts":[]}
    poly=q["operation"]=="polynomial_common_gcd"
    previous=q["polynomials"][0] if poly else None
    steps=[]
    for i in range(len(q["polynomials"])-1 if poly else 1):
        try:
            sub=_fold_request(previous,q["polynomials"][i+1]) if poly else q
        except ValueError:
            return {"status":"open","reason":"intermediate outside single-operation bounds","attempts":meter["attempts"]}
        answer=_step(sub,allowed,quorum,meter)
        if answer["status"]!="verified":
            return dict(answer,attempts=meter["attempts"],closed_steps=i)
        steps.append(answer["step"])
        if poly:
            previous=_primitive(steps[-1]["checked"][0]["evidence"])
    evidence=steps[-1]["checked"][0]["evidence"]
    receipt={"schema":SCHEMA,"input_sha256":_digest(q),"quorum":quorum,"steps":steps,"evidence":evidence}
    if not replay_portfolio(d,receipt):
        raise AssertionError("portfolio replay mismatch")
    return {"status":"verified","level":"E2","receipt":receipt,"evidence":evidence,"attempts":meter["attempts"]}


"""Reusable MRA finite operator, without extending the trusted primitive set."""
from .ir import digest, wire
from . import operator56 as op

KIND = "finite_operator_macro_synthesis"
TAG = "finite_checked_macro.v1"


def _frame(p):
    wire(p)
    if (type(p) is not dict or set(p)!={"kind","definition","source_certificate","symbol","target"}
        or p["kind"]!=KIND or type(p["symbol"]) is not str):
        raise ValueError("exact operator definition, fresh symbol and next target required")
    a,b=p["definition"],p["target"]
    if type(a) is not dict or type(b) is not dict:
        raise ValueError("finite contracts must be objects")
    if (a.get("sorts")!=b.get("sorts") or a.get("operations")!=b.get("operations")
        or p["symbol"] in b.get("operations",{})):
        raise ValueError("the local grammar extension must be fresh in the same finite algebra")
    return a,b


def verify(p,c):
    try:
        a,b=_frame(p)
        if (type(c) is not dict or set(c)!={"kind","source","target_certificate"}
                or c["kind"]!=TAG or c["source"]!=digest(p)):
            raise ValueError("macro proof is not linked to this problem")
        old=op.verify(a,p["source_certificate"])
        final=op.verify(b,c["target_certificate"])
        if (old.get("accepted") is True and final.get("accepted") is True
                and old.get("polarity")==final.get("polarity")=="proof"):
            return {"accepted":True,"polarity":"proof","scope":(
                "both finite definitions replayed; the final program uses only original primitives"),
                "work":old.get("work",0)+final.get("work",0)}
        raise ValueError("unverified definition or final original-vocabulary program")
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError,RecursionError) as e:
        return {"accepted":False,"reason":str(e)[:180]}


def discover(p,*,budget=10000):
    try:
        a,b=_frame(p)
        r=op.macro_search(a,p["source_certificate"],p["symbol"],b,budget=budget)
        if r.get("status")!="verified":
            return r
        return r | {"certificate":{"kind":TAG, "source":digest(p),
                                    "target_certificate":r["certificate"]}}
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError,RecursionError) as e:
        return {"status":"open","work":0,"certificate":None,"reason":str(e)[:180]}

REINTERPRET = "finite_operator_reinterpretation"
REINTERPRET_TAG = "finite_checked_reinterpretation.v1"


def _reinterpret_frame(p):
    wire(p)
    if (type(p) is not dict or set(p)!={"kind","source","source_certificate","target","rename"}
            or p["kind"]!=REINTERPRET or type(p["rename"]) is not dict):
        raise ValueError("provide source, source proof, target and an explicit symbol correspondence")
    return p["source"],p["source_certificate"],p["target"],p["rename"]


def _recheck(p, budget):
    src, proof, dst, names = _reinterpret_frame(p)
    start=op.verify(src,proof,budget=budget)
    spent=start.get("work",0)
    if start.get("accepted") is not True or start.get("polarity")!="proof":
        return {"accepted":False,"work":spent,"reason":"original definition did not replay"}
    checked=op.apply_operator(dst,proof["program"],names,budget=budget-spent)
    return checked | {"work":spent+checked.get("work",0)}


def verify_reinterpretation(p,c):
    try:
        if (type(c) is not dict or set(c)!={"kind","source","target_certificate"}
                or c["kind"]!=REINTERPRET_TAG or c["source"]!=digest(p)):
            raise ValueError("wrong contract or reinterpretation receipt")
        r=_recheck(p,op.MAX_WORK)
        if r.get("accepted") is not True or wire(r["certificate"])!=wire(c["target_certificate"]):
            raise ValueError("exact renamed program failed the target truth table")
        return {"accepted":True,"polarity":"proof","work":r["work"],
                "scope":"the supplied program checks on both finite structures; no isomorphism is asserted"}
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError,RecursionError) as e:
        return {"accepted":False,"reason":str(e)[:180]}


def discover_reinterpretation(p,*,budget=10000):
    try:
        r=_recheck(p,budget)
        if r.get("accepted") is not True:
            return {"status":"open","work":r.get("work",0),"certificate":None,
                    "reason":"the proposed reused program was not verified; other programs are not ruled out"}
        c={"kind":REINTERPRET_TAG,"source":digest(p),"target_certificate":r["certificate"]}
        return {"status":"verified","work":r["work"],"certificate":c}
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError,RecursionError) as e:
        return {"status":"open","work":0,"certificate":None,"reason":str(e)[:180]}

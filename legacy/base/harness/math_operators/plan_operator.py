"""Data-only adapter for ARITHMOS 6 handoff-plan -> finite research operators.

Matching hashes detect accidental substitutions, NOT authenticity of a supplied file.
No use of the mission database; report only. A finite answer does not prove a lemma.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path


def _require(test, message):
    if not test:
        raise ValueError(message)


def _hash(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, allow_nan=False,
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def focus_key(proposition):
    p = proposition
    _require(isinstance(p, dict) and set(p) == {"claim", "quantifiers", "hypotheses", "scope"}, "malformed proposition")
    h, scope = p["hypotheses"], p["scope"]
    _require(isinstance(h, list) and len(h) <= 12 and all(type(v) is str and v.strip() for v in h), "invalid hypotheses")
    _require(type(scope) is dict and set(scope) == {"coverage", "universe", "bounds"} and
             scope["coverage"] in ("general", "finite", "point"), "invalid scope")
    _require(all(isinstance(v, str) and v.strip() for v in (p["claim"], p["quantifiers"], scope["bounds"], scope["universe"])), "missing statement text")
    norm = lambda text: " ".join(text.split())
    return _hash(dict(p, claim=norm(p["claim"]), quantifiers=norm(p["quantifiers"]),
                      hypotheses=sorted(norm(x) for x in h)))


def binding(plan, key):
    """Convenience form for manual mapping from an exported, non-authoritative plan."""
    return {"plan_hash": _hash(plan), "original_action": plan["action"],
            "portfolio": plan["portfolio"], "lemma_digest": plan["lemma_digest"], "focus_key": key}


def _dispatch(name, data):
    if name == "glue":
        from .glue import solve
    elif name == "reserve":
        from .reserve import solve
    elif name == "induction":
        from .induction import solve
    else:
        raise ValueError("unknown operator; choices: glue, reserve, induction")
    return solve(data)


def apply(plan, request):
    _require(isinstance(plan, dict) and isinstance(request, dict), "expected JSON objects")
    _require(set(request) == {"binding","operator","mapping","inputs"}, "expected binding, operator, mapping, inputs")
    _require(plan.get("next_action_only") is True and plan.get("launches") is False and
             plan.get("closes_mission") is False, "not a read-only research handoff")
    _require(plan.get("action") in ("propose_focus", "switch_or_hold"), "no precise eligible blocker, or plan is held/quarantined")
    _require(isinstance(plan.get("portfolio"), str) and bool(plan["portfolio"].strip()) and
             isinstance(plan.get("lemma_digest"), str) and re.fullmatch("[0-9a-f]{64}", plan["lemma_digest"]), "invalid plan identity")
    b = request["binding"]
    _require(isinstance(b, dict) and isinstance(b.get("focus_key"),str) and
             b == binding(plan, b["focus_key"]), "stale or mismatched export binding")
    cs = plan.get("candidates")
    _require(isinstance(cs,list) and all(isinstance(c,dict) for c in cs), "malformed candidates")
    matches = [c for c in cs if c.get("focus_key") == b["focus_key"]]
    _require(len(matches) == 1, "missing or ambiguous focus key")
    c = matches[0]
    _require(focus_key(c.get("proposition")) == b["focus_key"], "scope/statement digest mismatch")
    _require(type(c.get("can_stage_same_scope")) is bool and isinstance(c.get("bridge_obligations"), list) and
             all(type(v) is str and v.strip() for v in c["bridge_obligations"]), "invalid scope gate or bridges")
    _require(isinstance(request["inputs"],dict), "operator inputs must be an explicit JSON object")
    _require(isinstance(request["mapping"],str) and bool(request["mapping"].strip()) and len(request["mapping"]) <= 1800,
             "describe how the finite instance relates to the actual target")
    result = _dispatch(request["operator"], request["inputs"])
    return {"binding": b, "operator": request["operator"], "instance_digest": _hash(request["inputs"]),
            "original_proposition": c["proposition"], "original_can_stage_same_scope": c["can_stage_same_scope"],
            "original_bridges": c["bridge_obligations"], "mapping_unverified": request["mapping"],
            "operator_result": result, "mission_write": False, "launches": False, "proof_credit": False,
            "required_review": "Validate the stated mapping; prove coverage, scope and all bridges separately. Re-read the current plan before acting."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("request",type=Path,nargs="?")
    p.add_argument("--focus",help="print binding template for this exact exported candidate; runs no operator")
    a=p.parse_args()
    try:
        plan=json.loads(a.plan.read_text(encoding="utf-8"))
        if a.focus:
            _require(any(c.get("focus_key")==a.focus for c in plan.get("candidates",[])), "focus not found")
            out=binding(plan,a.focus)
        else:
            _require(a.request is not None,"request path needed")
            out=apply(plan,json.loads(a.request.read_text(encoding="utf-8")))
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
    except (KeyError,ValueError,TypeError,OSError) as ex:
        p.exit(2, f"Operator not completed: {ex}\n")

if __name__=="__main__":
    main()

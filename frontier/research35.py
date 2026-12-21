"""Public, bounded entry points for the 3.5 research extensions."""
from importlib import import_module
from logos.morphe import wire

CONTRACTS = {
    "WEIGHTED CUT": ("weighted_cut_spec", "logos.probabilistic_cut35"),
    "MATHEMATICAL METHODS": ("methods35_spec", "logos.methods35"),
    "DISCOVERY LAB": ("discovery35_spec", "logos.discovery35"),
    "PREMISE AUDIT": ("premise_spec", "logos.premise_minimization"),
}


def _verdict(x):
    if type(x) is bool:
        return "proved" if x else "rejected"
    if isinstance(x, dict):
        x = x.get("status", "rejected")
    return x if x in ("proved", "refuted", "verified", "rejected") else "rejected"


def dispatch(command, d):
    if len(wire(d)) > 256000 or any(k.startswith("_") for k in d) or d.get("agents"):
        raise ValueError("research extension input boundary")
    if command in {"INFER SEPARATOR", "INFER SEPARATOR VERIFY"}:
        from logos.discovery35 import infer_separator_cycles, verify_inferred_separator
        budget = d.get("budget",100000)
        if type(budget) is not int or not 1 <= budget <= 100000:
            raise ValueError("separator work cap")
        if command == "INFER SEPARATOR":
            if set(d) - {"graph", "budget", "max_probes", "max_separator"}:
                raise ValueError("typed graph and probe settings only")
            return infer_separator_cycles(d["graph"], budget, d.get("max_probes",512), d.get("max_separator",6))
        if set(d) - {"graph", "budget", "certificate"} or type(d.get("certificate")) is not dict:
            raise ValueError("separator verification requires a graph and certificate")
        return verify_inferred_separator(d["graph"], d["certificate"], budget)
    if command in {"DISCOVERY REPAIR", "DISCOVERY REPAIR VERIFY"}:
        from logos.discovery35 import repair_separator_cycles, verify_separator_repair
        budget = d.get("budget",30000)
        if type(budget) is not int or not 1 <= budget <= 100000:
            raise ValueError("per-trial repair work cap")
        if command == "DISCOVERY REPAIR":
            trials = d.get("max_trials",6)
            if set(d) - {"discovery35_spec", "budget", "max_trials"} or type(trials) is not int or not 1 <= trials <= 12:
                raise ValueError("bounded repair trial options")
            return repair_separator_cycles(d["discovery35_spec"], budget, trials)
        if set(d) - {"discovery35_spec", "budget", "evidence"} or type(d.get("evidence")) is not dict:
            raise ValueError("repair verification requires evidence")
        return verify_separator_repair(d["discovery35_spec"], d["evidence"], budget)
    if command == "KOSMOS RESEARCH":
        from logos.kosmos35 import invoke
        # JSON cannot mint authorizations for external retrieval or monitoring.
        return invoke(d)
    if command in {"DEEP SEARCH", "DEEP VERIFY"}:
        from logos import deep_search, morphe
        if set(d) - {"problem", "budget", "cursor", "certificate"} or type(d.get("problem")) is not dict:
            raise ValueError("submit a single typed proof problem")
        p = d["problem"]
        s = morphe.read(p)
        if command == "DEEP VERIFY":
            if set(d) != {"problem", "certificate"} or type(d["certificate"]) is not dict:
                raise ValueError("submit a typed problem and actual certificate")
            return dict(status="proved" if deep_search.verify(s, d["certificate"]) else "rejected")
        if "certificate" in d:
            raise ValueError("certificates belong to DEEP VERIFY")
        return deep_search.run(s, p, d.get("budget",4096), d.get("cursor"))
    if command in {"RESEARCH LEARN", "RESEARCH EVAL", "PAIDEIA TRACE", "PAIDEIA TRACE REPLAY"}:
        from logos.research_paideia import dispatch
        return dispatch({"PAIDEIA TRACE":"RESEARCH TRAJECTORY", "PAIDEIA TRACE REPLAY":"RESEARCH REPLAY"}.get(command, command), d)
    chosen = [v for k,v in CONTRACTS.items() if v[0] in d and command in (k,"VERIFY")]
    if len(chosen) != 1:
        raise ValueError("submit exactly one supported mathematical contract")
    field, implementation = chosen[0]
    if set(d) - {field, "budget", "certificate", "evaluation"}:
        raise ValueError("unsupported mathematical contract option")
    mod = import_module(implementation)
    if command == "VERIFY":
        if type(d.get("certificate")) is not dict:
            raise ValueError("verification requires an actual certificate")
        return dict(status=_verdict(mod.verify(d[field], d["certificate"])))
    if "certificate" in d:
        raise ValueError("certificates belong to VERIFY")
    return mod.solve(d[field], budget=d.get("budget",100000))

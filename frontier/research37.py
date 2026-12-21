"""Scoped exact mathematical operations added by the 3.7 release."""
from importlib import import_module
from logos.morphe import wire

CONTRACTS = {
    "ADDITIVE ENERGY": ("additive37_spec", "logos.additive37"),
    "ANALYTIC SERIES": ("analytic37_spec", "logos.analytic37"),
    "FOURIER HEAT": ("fourier37_spec", "logos.fourier37"),
    "GRAPH STABILITY": ("stability37_spec", "logos.stability37"),
    "SEMIDEFINITE": ("sdp37_spec", "logos.sdp37"),
}
GROUNDING = frozenset({"GROUNDING STATUS", "GROUNDING SOURCE", "GROUNDING TRAJECTORY", "GROUNDING VERIFY", "GROUNDING TRAIN"})
SPECS = frozenset(x[0] for x in CONTRACTS.values())
ALL_NEW = SPECS | {"library36_spec", "transfer36_spec", "lp36_spec",
                   "methods35_spec", "premise_spec", "weighted_cut_spec", "discovery35_spec"}


def handles(command, d):
    return command in CONTRACTS or command in {"ANALYTIC ENCLOSURE"} or command in GROUNDING or command in {"VERIFY","DISCOVER"} and bool(SPECS & d.keys())


def dispatch(command, d):
    if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
        raise ValueError("request capacity or hidden option")
    if command == "ANALYTIC ENCLOSURE":
        command = "ANALYTIC SERIES"
    if command in GROUNDING:
        from logos.grounding37 import dispatch
        return dispatch(command,d)
    selected = d.keys() & ALL_NEW
    if len(selected)!=1:
        raise ValueError("submit exactly one typed mathematical contract")
    for public,(field,modname) in CONTRACTS.items():
        if field in d and command in (public,"VERIFY","DISCOVER"):
            if set(d) - {field,"budget","certificate","evaluation"}:
                raise ValueError("unsupported mathematical contract option")
            mod=import_module(modname)
            if command=="VERIFY":
                if type(d.get("certificate")) is not dict:
                    raise ValueError("independent replay requires actual evidence")
                res=mod.verify(d[field],d["certificate"])
                if field=="sdp37_spec" and isinstance(res,dict):
                    status=res.get("status")
                    if status in {"optimal_sdp","certified_bounds"}:
                        return res if res.get("valid") is True else dict(status="rejected")
                    if status in {"rejected","open"}:
                        return res
                if not isinstance(res,str) or res not in {"proved","refuted","verified","rejected","open"}:
                    raise ValueError("unknown verifier status")
                return dict(status=res)
            if "certificate" in d:
                raise ValueError("submit proof evidence to VERIFY")
            return mod.solve(d[field],budget=d.get("budget",100000))
    raise ValueError("wrong command for the submitted mathematical contract")

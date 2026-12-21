"""Typed public routes for the 3.6 additions, without changing historical routes."""
from importlib import import_module
from logos.morphe import wire

CONTRACTS = {
    "EXACT LP": ("lp36_spec","logos.duality36"),
    "HOMOLOGY TRANSFER": ("transfer36_spec","logos.transfer36"),
    "LLL CONSTRUCT": ("library36_spec","logos.library36"),
}
EXTRAS={"TOURNAMENT36","TOURNAMENT36 REPLAY","FORMAL36",
        "PAIDEIA36 TRAIN","PAIDEIA36 ADAPT","PAIDEIA36 EVAL","PAIDEIA36 TRACE","PAIDEIA36 REPLAY"}


def handles(command, d):
    return command in CONTRACTS or command in EXTRAS or (command=="TRANSFER" and "transfer36_spec" in d) or (
        command=="VERIFY" and any(field in d for field,_ in CONTRACTS.values()))


def dispatch(command, d):
    if len(wire(d)) > 256000 or any(k.startswith("_") for k in d) or d.get("agents"):
        raise ValueError("research command payload boundary")
    if command == "TRANSFER":
        command = "HOMOLOGY TRANSFER"
    if command == "FORMAL36":
        from shutil import which
        from logos.formal36 import invoke
        return invoke(d,lean_binary=which("lean"))
    if command in {"TOURNAMENT36","TOURNAMENT36 REPLAY"}:
        from logos import tournament36, morphe
        if type(d.get("problem")) is not dict:
            raise ValueError("typed proof problem required")
        p=d["problem"]; s=morphe.read(p)
        if command=="TOURNAMENT36":
            if set(d)-{"problem","budget","cursor"}:
                raise ValueError("unexpected tournament field")
            return tournament36.run(s,p,d.get("budget",1024),d.get("cursor"))
        if set(d)!={"problem","certificate"} or type(d["certificate"]) is not dict:
            raise ValueError("typed problem and tournament certificate required")
        r=tournament36.replay(s,d["certificate"])
        return r if isinstance(r,dict) else dict(status="rejected")
    if command.startswith("PAIDEIA36 "):
        from logos.paideia36 import dispatch as learn
        return learn(command,d)
    chosen=[v for k,v in CONTRACTS.items() if command in (k,"VERIFY") and v[0] in d]
    if len(chosen)!=1:
        raise ValueError("supply exactly one supported mathematical contract")
    field,mod=chosen[0]
    if set(d)-{field,"certificate","budget","evaluation"}:
        raise ValueError("extra result-affecting field")
    tool=import_module(mod)
    if command=="VERIFY":
        if type(d.get("certificate")) is not dict:
            raise ValueError("verification requires a certificate")
        return dict(status=tool.verify(d[field],d["certificate"]))
    if "certificate" in d:
        raise ValueError("certificate belongs to VERIFY")
    return tool.solve(d[field],budget=d.get("budget",100000))

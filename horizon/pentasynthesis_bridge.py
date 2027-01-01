"""Optional finite investigations. Import the pinned dependency only in a worker."""

from frontier.forge_runtime import _bounded, _call, _number

ENGINE = "pentasynthesis"
VERSION = "0.1.0"


def dispatch(command, request):
    _bounded(request)
    action = "check" if command.endswith("CHECK") else (
        "verify" if command.endswith("VERIFY") else "run"
    )
    keys = {"check": set(), "run": {"problem"}, "verify": {"problem", "certificate"}}
    supplied = set(request) - {"engine", "seconds", "agents"}
    if request.get("engine", ENGINE) != ENGINE or supplied != keys[action]:
        raise ValueError("wrong PENTASYNTHESIS request fields")
    payload = {"action": action, **{k: request[k] for k in supplied}}
    result = _call(ENGINE, payload, _number(request.get("seconds", 30), 120))
    if action == "verify" and "accepted" not in result:
        result["accepted"] = False
    return result


def execute(action, problem=None, certificate=None):
    """Executed by the existing isolated worker, never by the parent CLI."""
    try:
        import pentasynthesis as ps
    except ModuleNotFoundError as exc:
        if exc.name != ENGINE:
            raise
        return {"status": "unavailable", "reason": "Install the pentasynthesis extra"}
    if getattr(ps, "__version__", None) != VERSION:
        return {"status": "unavailable", "reason": "Expected pentasynthesis " + VERSION}
    if action == "check":
        return ps.check()
    if action == "verify":
        ok = ps.verify(problem, certificate)
        return {"accepted": ok, "status": "verified" if ok else "rejected",
                "text_status": "open", "engine": ENGINE}
    if action != "run":
        raise ValueError("unknown PENTASYNTHESIS action")
    packet = ps.run(problem)
    if not ps.verify(problem, packet):
        raise ValueError("PENTASYNTHESIS internal verification failed")
    result = packet["result"]
    if problem["kind"] == "erdos261":
        gap = ("Establish a finite exit for every other origin."
               if result["status"] == "witness"
               else "Prove eventual exit or a permanent obstruction beyond the horizon.")
    elif problem["kind"] == "erdos647":
        gap = ("Check all remaining offsets on one common integer."
               if result["status"] == "identified"
               else "Only the supplied sample was excluded. Prove coverage or change construction.")
    elif problem["kind"] == "moments":
        gap = "Justify the support on the intended domain and establish the required moments."
    else:
        gap = "Show that the model preserves acceptance and transitions on the intended domain."
    return {"engine": ENGINE, "status": "finite_result", "text_status": "open",
            "scope": packet["scope"], "outcome": result["status"],
            "direction": {"obstacle": gap}, "certificate": packet}

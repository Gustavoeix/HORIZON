"""Optional finite tasks, word recurrences and evolutionary polynomial proofs. Import the pinned dependency only in a worker."""

from frontier.forge_runtime import _bounded, _call, _number

ENGINE = "pentasynthesis"
VERSION = "0.3.0"


def dispatch(command, request):
    _bounded(request)
    action = "check" if command.endswith("CHECK") else (
        "verify" if command.endswith("VERIFY") else "run"
    )
    keys = {"check": set(), "run": {"problem"}, "verify": {"problem", "certificate"}}
    supplied = set(request) - {"engine", "seconds", "agents"}
    problem = request.get("problem")
    if action == "run" and isinstance(problem, dict) and problem.get("kind") == "swarm":
        if "method" in supplied:
            keys[action].add("method")
            if type(request["method"]) is not dict:
                raise ValueError("expected residual program")
        elif "search" in supplied:
            options = request["search"]
            allowed = {"steps", "active", "budget", "fuel", "seed", "exhaustive",
                       "economy", "scripts", "resume", "with_state"}
            if type(options) is not dict or options.keys() - allowed:
                raise ValueError("invalid swarm options")
            if type(options.get("with_state", False)) is not bool:
                raise ValueError("invalid checkpoint option")
            keys[action].add("search")
    if action != "check" and isinstance(problem, dict) and problem.get("kind") == "discover":
        if action == "run" and "search" in supplied:
            options = request["search"]
            if type(options) is not dict or options.keys() - {"seed", "reuse", "rounds"}:
                raise ValueError("invalid discovery options")
            keys[action].add("search")
        if "edits" in supplied:
            keys[action].add("edits")
            if type(request["edits"]) is not list:
                raise ValueError("expected edit pairs")
            if "width" in supplied:
                _number(request["width"], 31)
                keys[action].add("width")
                if action == "verify":
                    keys[action].add("plan")
    if request.get("engine", ENGINE) != ENGINE or supplied != keys[action]:
        raise ValueError("wrong PENTASYNTHESIS request fields")
    payload = {"action": action, **{k: request[k] for k in supplied}}
    result = _call(ENGINE, payload, _number(request.get("seconds", 30), 120))
    if action == "verify" and "accepted" not in result:
        result["accepted"] = False
    return result


def execute(action, problem=None, certificate=None, search=None, edits=None,
            width=None, plan=None, method=None):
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
        evidence = {}
        if ok and edits is not None:
            from pentasynthesis.plan_proof import interaction, certify
            try:
                evidence["interaction"] = interaction(problem, certificate, edits)
                if width is not None:
                    certify(problem, certificate, edits, plan)
                    ok = plan["width"] == width
            except (TypeError, ValueError, ArithmeticError, LookupError):
                ok = False
        return {**evidence, "accepted": ok, "status": "verified" if ok else "rejected",
                "text_status": "open", "engine": ENGINE}
    if action != "run":
        raise ValueError("unknown PENTASYNTHESIS action")
    if isinstance(problem, dict) and problem.get("kind") == "swarm":
        from pentasynthesis.swarm import explore
        from pentasynthesis.methods import apply_method
        response = {"engine": ENGINE, "text_status": "open", "status": "open"}
        gap = "Supply a new invariant or find a concrete counterexample."
        if method is not None:
            packet = apply_method(problem, method)
            gap = "The proposed residual program failed. Try fresh discovery."
        else:
            options = dict(search or {})
            carry = options.pop("with_state", False)
            report, state = explore(problem, **options)
            packet = report["certificate"]
            response["brief"] = report["brief"]
            if carry:
                from pentasynthesis.bounds import wire
                if len(wire(state))+len(wire(problem)) < 245000:
                    response["checkpoint"] = state
                else:
                    response["checkpoint_status"] = "too_large_for_worker_replay"
        if packet is None:
            return dict(response, direction={"obstacle": gap})
        if not ps.verify(problem, packet):
            raise ValueError("swarm certificate rejected")
        outcome = packet["result"]["status"]
        gap = ("Check how the identity implies the original claim under its quantifiers."
               if outcome == "proved" else "Revisit the failed identity using the witness.")
        return dict(response, status="swarm_result", outcome=outcome, scope=packet["scope"],
                    certificate=packet, direction={"obstacle": gap})
    if isinstance(problem, dict) and problem.get("kind") == "discover":
        options = search or {}
        packet, trace = ps.investigate(problem, **options)
        response = {"engine": ENGINE, "status": "open", "text_status": "open",
                    "search_trace": trace}
        if packet is None:
            return dict(response, direction={"obstacle": trace["reason"]})
        if not ps.verify(problem, packet):
            raise ValueError("failed recurrence verification")
        outcome = packet["result"]["status"]
        gap = "Show that the recurrence represents the original target and transfer the result."
        if outcome == "lifted":
            gap = "The algebra describes the exponent. Transfer through the inverse observable."
        if edits is not None:
            if outcome != "proved":
                response["plan_status"] = "unsupported_on_lifted_observable"
            else:
                from pentasynthesis.plan_proof import interaction
                from pentasynthesis.plans import synthesize
                profile = interaction(problem, packet, edits)
                response["interaction"] = profile
                if profile["status"] == "unbounded":
                    gap = "No uniform interaction degree. Restrict the edits or change observable."
                if width is not None:
                    candidate, info = synthesize(problem, packet, edits, width, seed=trace["seed"])
                    response["plan_status"] = info["status"]
                    if candidate is not None:
                        response["plan"] = candidate
        return dict(response, status="recurrence_result", outcome=outcome,
                    scope=packet["scope"], certificate=packet, direction={"obstacle": gap})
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

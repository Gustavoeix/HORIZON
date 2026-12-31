"""Compact private research missions and a bounded trusted-host interface."""
from frontier.forge_runtime import _bounded, _call, _fields, _flag, _head, _number
from frontier.memory import connect


def dispatch(command, request, root):
    _bounded(request)
    inspect = command == "STATUS"
    _fields(request, "mission seconds detail blind" if inspect else
            "mission seconds detail spec checkpoint proposals budget evaluation")
    name = request.get("mission")
    detail = request.get("detail", "compact" if name is not None else "full")
    blind = _flag(request.get("blind", False))
    evaluation = _flag(request.get("evaluation", False))
    if detail not in ("compact", "full") or (blind and detail == "full"):
        raise ValueError("blind status is compact only")
    if name is None and (detail == "compact" or command in ("STATUS", "RESUME")):
        raise ValueError("supply a private mission name")
    if name is not None and (evaluation or "checkpoint" in request):
        raise ValueError("private missions cannot import checkpoints or run held-out evaluations")
    spec = request.get("spec")
    cp = request.get("checkpoint")
    if name is not None:
        ref = "inquiry:" + _head(name)
        with connect(root) as db:
            parent = db.get(ref)
            if parent:
                saved = db.load(parent)
                if "spec" in request:
                    from frontier.forge.ir import wire
                    if wire(spec) != wire(saved["spec"]):
                        raise ValueError("the statement or target changed; use a new mission")
                spec, cp = saved["spec"], saved["checkpoint"]
            elif inspect or command == "RESUME":
                return dict(status="not_started", mission=name)
    payload = dict(spec=spec, checkpoint=cp, proposals=request.get("proposals"),
                   budget=request.get("budget", 10000), inspect=inspect, blind=blind)
    _bounded(payload)
    out = _call("directed_inquiry", payload, _number(request.get("seconds", 30), 120))
    if blind or "checkpoint" not in out:
        return out
    if name is not None:
        new = out.pop("checkpoint")
        with connect(root) as db:
            if db.get(ref) != parent:
                raise ValueError("inquiry changed; reload STATUS")
            head = parent
            if not inspect and (not parent or new != cp):
                head = db.put(dict(parent=parent, spec=spec, checkpoint=new))
                db.set(ref, head)
        out.update(mission=name, revision=head)
        if detail == "full":
            out.update(spec=spec, checkpoint=new)
    return out


def drive(spec, propose, *, budget, turns, token_cap, checkpoint=None):
    """Use an explicit trusted host. It must isolate contexts and enforce grants.

    Callbacks return one proposal, a list of proposals, or None to stop.
    Reserve the full grant per call. Never infer token counts from JSON bytes.
    """
    from .harness import invoke
    from frontier.forge.direction import PROMPTS
    if not callable(propose):
        raise ValueError("a trusted host callback is required")
    _number(turns, 32)
    _number(token_cap, 10_000_000)
    _number(budget, 1_000_000)

    def advance(queue, cp, remaining):
        return invoke("RESEARCH", dict(spec=spec, proposals=queue, checkpoint=cp,
                                       evaluation=True, budget=remaining))

    result = advance([], checkpoint, budget)
    spent = result.get("work", 0)
    reserved = calls = stalled = 0
    stop = "turn_limit"
    while calls < turns:
        if result.get("status") != "open" or result["direction"]["stage"] == "repair":
            stop = result.get("status") if result.get("status") != "open" else "repair"
            break
        if spent >= budget or reserved >= token_cap:
            stop = "budget_exhausted"
            break
        plan = result["direction"]
        stage = "invent" if stalled else plan["stage"]
        generated = "residual" in plan or "analogy" in plan
        if calls == 1 and not checkpoint and not stalled and stage == "invent" and not generated:
            stage = "challenge"
        packet = dict(statement=spec["statement"], central=plan["central"],
                      obstacle=plan["obstacle"], task=PROMPTS[stage])
        if stage not in ("construct", "challenge") or (calls > 0 and "auxiliary" in plan):
            packet["task"] = plan["task"] if "auxiliary" in plan or generated else packet["task"]
            packet.update(direction=plan, last_tests=result["steps"][-3:])
        grant = max(1, (token_cap - reserved) // (turns - calls))
        reserved += grant
        calls += 1
        proposal = propose(packet, grant)
        if proposal is None:
            stop = "host_stopped"
            break
        cp = result["checkpoint"]
        queue = proposal if type(proposal) is list else [proposal]
        new = advance(queue, cp, budget - spent)
        if "checkpoint" not in new:
            stop = new["status"]
            # A failed worker gives no work meter. Do not spend its grant again.
            spent = budget
            break
        spent += new["work"]
        # More text without a new test or distinction does not justify a loop.
        stuck = (new["checkpoint"] == cp or
                 (not new["steps"] and plan["stage"] in ("invent", "extend", "lift")
                  and plan.get("contrast") == new["direction"].get("contrast")))
        stalled = stalled + 1 if stuck else 0
        result = new
        if stalled >= 2:
            stop = "repeated_proposal"
            break
    if result["status"] != "open":
        stop = result["status"]
    return dict(result, work=spent, host_calls=calls, host_token_grant=reserved,
                host_tokens=None, stop_reason=stop)

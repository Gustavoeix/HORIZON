"""Budgeted best-first portfolio. State branches share immutable premises."""

from time import perf_counter
from .core import parse, registry
from .paideia import features, learn, encode
from .kubernesis import rank
from .morphe import key

# These kernels report logical work for each attempt, down to a single unit.
# Other backends charge their nominal cost irrespective of the result.
METERED = frozenset((
    "deduce", "reverse", "search", "modular", "egraph", "congruence",
    "graph", "refute", "repairs", "finite", "invariant", "synth",
))


def _affordable(op, budget):
    return budget >= (1 if op.name in METERED else op.cost)


def _bounded_miss(op, evidence, budget, spent, start):
    if start or "cursor" in evidence:
        return False
    # Refutation inspects at most 64 integer assignments, even when more units
    # are available. Finishing that action's exact horizon is not a proof.
    if op.name == "refute":
        return budget > 64 and spent == 64 and set(evidence) == {"spent"}
    # Only these rules expose an unambiguous completed miss at present.
    return (
        op.name in ("deduce", "reverse")
        and "spent" in evidence
        and spent < budget
        and evidence.get("root") is None
        and not evidence.get("cuts")
        and not evidence.get("nodes")
    )


def run(d, model, mode, budget, resume):
    if mode == "LEARNING" and d.get("evaluation"):
        raise PermissionError("held-out")
    s = parse(d)
    initial = s.id
    from .procedure import strategy

    start_feature = features(s, d)
    learned = model.get("strategies", {}).get(start_feature, {})
    plan = d.get("strategy", learned.get("plan"))
    priority = strategy(plan, d) if plan else []
    attempts = []
    events = []
    allowed = set(d.get("operators", registry))
    if not allowed <= registry.keys():
        raise ValueError("unknown operator")
    disabled = set(d.get("ablate", []))
    if "synthesis" in disabled:
        allowed -= set(["induction", "synth", "reuse", "repairs"])
    if "adaptive" in disabled:
        allowed.discard("search")
    if "external" in disabled:
        allowed -= set(
            [
                "scipy_graph",
                "factor",
                "sat",
                "ideal",
                "modular",
                "invariant",
                "recurrence",
            ]
        )
    if "evolution" in disabled:
        priority = []
        allowed.discard("reuse")
    remaining = [
        op
        for op in registry.values()
        if op.name in allowed
        and op.applicable(s, d)
        and (op.name != "reuse" or d.get("_library"))
        and (mode != "LIGHT" or op.cost <= 4)
    ]
    if resume:
        remaining = [
            op
            for op in remaining
            if op.name == ("search" if isinstance(resume, dict) else "finite")
        ]
    if (
        mode == "ADAPTIVE"
        and d.get("host_ready")
        and remaining
        and not resume
        and "goal" in d
    ):
        rows = model.get(features(s, d), {})
        if all(
            rows.get(o.name, [0, 0])[1] >= 3 and not rows[o.name][0] for o in remaining
        ):
            return dict(status="bypass", events=[], attempts=[])
    if mode == "CERTIFICATION":
        cert = d["certificate"]
        op = registry[cert["action"]]
        # Rechecking a SciPy-proposed set doesn't require SciPy or the original
        # routing preference. Its exact replay is the same as the graph arm's.
        graph_replay = op.name == "scipy_graph" and "graph" in d and op.name in allowed
        if (
            op not in remaining and not graph_replay
            or cert["state"] != initial
            or cert.get("version") != op.version
        ):
            raise ValueError("wrong certificate context")
        r = cert["evidence"]
        if op.name not in (
            "finite",
            "modular",
            "specialize",
            "search",
            "egraph",
            "deduce",
            "reverse",
            "ideal",
            "congruence",
            "refute",
            "sat",
            "graph",
            "scipy_graph",
            "invariant",
        ):
            raise ValueError("not a proof operator")
        if not _affordable(op, budget):
            return dict(status="suspended", level="E0", open=list(s.G),
                        reason="budget", events=[], attempts=[])
        status, level = op.verify(s, d, r, budget)
        return dict(
            status=status,
            level=level,
            open=op.obligations(status, s),
            events=[],
            attempts=[],
        )
    status = "open"
    level = "E0"
    pending = None
    obligations = list(s.G)
    budget_blocked = False
    while remaining and budget > 0:
        affordable = [o for o in remaining if _affordable(o, budget)]
        if not affordable:
            budget_blocked = True
            break
        routing = {}
        ordered = affordable if "adaptive" in disabled else rank(s, d, affordable, model, budget, routing)
        op = min(
            ordered,
            key=lambda v: (
                priority.index(v.name) if v.name in priority else len(priority)
            ),
        )
        remaining.remove(op)
        start = resume if op.name in ("search", "finite") else 0
        tic = perf_counter()
        grant = budget
        exec_request = d
        if op.name == "search" and "search_policy" not in disabled:
            edge_model = model.get("search_edge_policy_v1")
            if edge_model:
                exec_request = dict(d, _search_policy=edge_model)
        if op.name == "search" and "proof_neural" not in disabled:
            proof_model = model.get("proof_neural_v1")
            if proof_model:
                exec_request = dict(exec_request, _proof_neural=proof_model)
        r = op.execute(s, exec_request, grant, start)
        reported = r.get("spent", op.cost)
        if type(reported) is not int or not 0 <= reported <= grant:
            raise ValueError(f"{op.name} declared invalid logical cost")
        spent = max(1, reported)
        status, level = op.verify(
            s, d, r, grant + (start if type(start) == int else 0)
        )
        elapsed = perf_counter() - tic
        success = status in ("proved", "refuted", "maximum")
        budget -= spent
        cert = dict(
            action=op.name,
            state=initial,
            evidence=r,
            version=op.version,
            origin="synthesized" if op.name == "reuse" else op.origin,
        )
        obligations = op.obligations(status, s)
        new = s.advance(
            op.name,
            [key(cert)] if success else [],
            obligations,
            [] if success else [status],
        )
        event = dict(
            prefix=[e["action"] for e in events] + [op.name],
            start=start_feature,
            transferred=(
                learned.get("version") if not d.get("strategy") and op.name in priority else None
            ),
            used=(
                [
                    key(n["goal"])
                    for n in r.get("nodes", {}).values()
                    if n["rule"] == "mp"
                ]
                if success
                else []
            ),
            blocked=[key(c["validity"][1]) for c in r.get("cuts", [])],
            encoding=encode(s, d),
            feature=features(s, d),
            action=op.name,
            before=s.id,
            state_in=vars(s),
            state_out=vars(new),
            obligations=obligations,
            reason=(
                "verified"
                if success
                else "budget" if "cursor" in r else "unresolved obligations"
            ),
            proof_steps=len(r.get("path", r.get("trace", []))),
            after=new.id,
            reward=int(success and level in ("E2", "E4") and not obligations),
            feedback_version=2,
            bounded_miss=status == "open" and _bounded_miss(op, r, grant, spent, start),
            seconds=elapsed,
            cost=spent,
            allowance=grant,
            validity=level,
            status=status,
            evidence=key(cert),
        )
        if mode == 'LEARNING' and 'structural_policy' not in disabled:
            from .structural_policy import describe
            event.update(structural_version=1, structural_encoding=describe(s, d))
        if op.name in routing:
            event["graph_routing"] = routing[op.name]
        if mode == "LEARNING":
            if d.get("graph_policy") is True and "graph_policy" not in disabled and (
                event["reward"] or event["bounded_miss"]
            ):
                from .graph_policy import encode as dag
                x = dag(s, d, grant)
                if x is not None:
                    cfg = [d.get(k) for k in ("algorithm","search_heuristic","backend","degree")]
                    event.update(graph_encoding=x, graph_version=1, graph_configuration=cfg)
            if (
                op.name == "search" and event["reward"] and level == "E4"
                and d.get("train_search_policy") is True and "search_policy" not in disabled
            ):
                from .search_policy import examples
                event["search_policy_examples"] = examples(s, r)
            if (
                op.name == "search" and event["reward"] and level == "E4"
                and d.get("train_proof_neural") is True and "proof_neural" not in disabled
            ):
                from .proof_guidance import collect
                event["proof_neural_rows"] = collect(s, r)
        events.append(event)
        attempts.append(cert)
        if mode == "LEARNING" and status != "sample_fit":
            learn(model, event)
        s = new
        if "cursor" in r:
            pending = r["cursor"]
        if success or status in ("identity", "sample_fit", "maximum"):
            break
    if status == "open" and (pending or budget <= 0 or budget_blocked):
        status = "suspended"
    return dict(
        status=status,
        level=level,
        open=obligations,
        attempts=attempts,
        events=events,
        state=s.id,
        cursor=pending if status == "suspended" else None,
        remaining=budget,
        **({"reason": "budget"} if budget_blocked or budget <= 0 and status == "suspended" else {}),
    )

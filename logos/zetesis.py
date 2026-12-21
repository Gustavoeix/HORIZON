"""Budgeted best-first portfolio. State branches share immutable premises."""

from time import perf_counter
from .core import parse, registry
from .paideia import features, learn, encode
from .kubernesis import rank
from .morphe import key


def run(d, model, mode, budget, resume):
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
        if (
            op not in remaining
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
        ):
            raise ValueError("not a proof operator")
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
    while remaining and budget > 0:
        ordered = remaining if "adaptive" in disabled else rank(s, d, remaining, model)
        op = min(
            ordered,
            key=lambda v: (
                priority.index(v.name) if v.name in priority else len(priority)
            ),
        )
        remaining.remove(op)
        start = resume if op.name in ("search", "finite") else 0
        tic = perf_counter()
        r = op.execute(s, d, budget, start)
        status, level = op.verify(
            s, d, r, budget + (start if type(start) == int else 0)
        )
        elapsed = perf_counter() - tic
        success = status in ("proved", "refuted", "maximum")
        spent = max(1, r.get("spent", op.cost))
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
            transferred=learned.get("version") if not d.get("strategy") else None,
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
            reward=int(success or status == "identity"),
            seconds=elapsed,
            cost=spent,
            validity=level,
            status=status,
            evidence=key(cert),
        )
        events.append(event)
        attempts.append(cert)
        if mode == "LEARNING" and status != "sample_fit":
            learn(model, event)
        s = new
        if "cursor" in r:
            pending = r["cursor"]
        if success or status in ("identity", "sample_fit", "maximum"):
            break
    if status == "open" and (pending or budget <= 0):
        status = "suspended"
    return dict(
        status=status,
        level=level,
        open=obligations,
        attempts=attempts,
        events=events,
        state=s.id,
        cursor=pending if status == "suspended" else None,
        remaining=max(0, budget),
    )

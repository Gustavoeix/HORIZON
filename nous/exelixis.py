"""Promote constrained expression trees for retrieval, never executable code."""

from .praxis import worker
from logos.morphe import key


def promote(db, name, snap, model, library, d):
    evidence = db.load(snap["result"])
    if (
        evidence.get("status") != "sample_fit"
        or evidence["attempts"][-1]["action"] != "synth"
    ):
        raise ValueError("synthesis evidence required")
    p = evidence["attempts"][-1]["evidence"]["program"]
    if d.get("approve") != key(p) or p in library:
        raise PermissionError("explicit unique program digest")
    req = db.load(snap["request"])
    if req.get("evaluation"):
        raise PermissionError("held-out")
    train = req["examples"]
    hold = d["holdout"]
    if not hold or {x for x, y in train} & {x for x, y in hold}:
        raise ValueError("disjoint holdout")
    for pairs in [train, hold]:
        test = worker(
            [
                dict(examples=pairs, _library=[p], operators=["reuse"]),
                {},
                "DISCOVERY",
                64,
                0,
            ],
            5,
        )
        if test["status"] != "sample_fit":
            raise ValueError("regression")
    if evidence["events"][-1]["cost"] <= 1:
        raise ValueError("no search saving")
    record = dict(
        status="experimental",
        program=p,
        source=snap["result"],
        contract=dict(
            P="integer input",
            T=p,
            Q="fits supplied pairs",
            obligations=["generalization"],
        ),
        events=[],
        attempts=[],
    )
    return dict(
        checkpoint=db.commit(name, d, record, model, library + [p]),
        status="experimental",
    )


def evolve(db, name, snap, model, library, d):
    from logos.procedure import candidates, strategy

    req = db.load(snap["request"])
    source = db.load(snap["result"])
    if req.get("evaluation") or source.get("mode") != "LEARNING":
        raise ValueError("learning checkpoint required")
    events = source["events"]
    proposals = candidates(events)
    if "approve" not in d:
        return [dict(plan=p, id=key(p), source=snap["result"]) for p in proposals]
    plan = next((p for p in proposals if key(p) == d["approve"]), None)
    if not plan or not d.get("holdout"):
        raise ValueError("plan or holdout")
    signature = events[0]["start"]
    # Only the operator order is transferred. No fact crosses the task boundary.
    lib = model.setdefault("strategies", {})
    if lib.get(signature, {}).get("plan") == plan:
        raise ValueError("duplicate")
    comparisons = []
    from logos.core import parse
    from logos.paideia import features

    seen = {parse(req).id}
    for row in d["holdout"]:
        if not set(row) <= {
            "goal",
            "objects",
            "signature",
            "context",
            "domains",
            "guards",
            "family",
        }:
            raise ValueError("holdout shape")
        s = parse(row)
        if s.id in seen or features(s, row) != signature:
            raise ValueError("duplicate or incompatible validation")
        seen.add(s.id)
        strategy(plan, row)
        base = worker([row, model, "DISCOVERY", 128, 0], 5)
        trial = worker([dict(row, strategy=plan), model, "DISCOVERY", 128, 0], 5)
        if (
            trial["status"] not in ("proved", "refuted")
            or base["status"] != trial["status"]
        ):
            raise ValueError("unverified or regression")
        costs = [sum(e["cost"] for e in v["events"]) for v in (base, trial)]
        if costs[0] < costs[1]:
            raise ValueError("higher work")
        comparisons.append(costs)
    if not any(x > y for x, y in comparisons):
        raise ValueError("no work reduction")
    lib[signature] = dict(
        plan=plan,
        source=snap["result"],
        comparisons=comparisons,
        version=key(plan),
        obligation="recheck every instance",
    )
    out = dict(status="experimental", strategy=lib[signature], events=[], attempts=[])
    return dict(checkpoint=db.commit(name, d, out, model, library), **out)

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

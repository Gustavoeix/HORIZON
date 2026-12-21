"""Optional experimental continual rehearsal with a conservative adoption gate.

Inputs are previously audited, canonical local events from the trusted store.
Neither balanced replay nor the gate modifies an active mission.
"""
from collections import defaultdict
from itertools import islice
from .paideia import replay
from .morphe import key

MAX_EVENTS, MAX_FAMILIES = 4096, 128


def balance(rows, per_family=24, total=256):
    """Keep the newest deduplicated observations per family, then interleave."""
    if (type(per_family) is not int or type(total) is not int
            or not 1 <= per_family <= total <= MAX_EVENTS):
        raise ValueError("rehearsal bound")
    by_family, seen = defaultdict(list), set()
    rows = list(islice(rows, MAX_EVENTS + 1))
    if len(rows) > MAX_EVENTS:
        raise ValueError("too many rehearsal observations")
    for row in reversed(rows):
        family, e = row["family"], row["event"]
        if type(family) is not str or not 1 <= len(family) <= 96:
            raise ValueError("family")
        x = e.get("graph_encoding")
        if e.get("graph_version") != 1 or e.get("feedback_version") != 2 or x is None:
            continue
        signature = key([e["action"],x,e.get("graph_configuration"),e["reward"],e["cost"]])
        if signature in seen or len(by_family[family]) >= per_family:
            continue
        seen.add(signature)
        by_family[family].append(e)
        if len(by_family) > MAX_FAMILIES:
            raise ValueError("too many rehearsal families")
    selected = []
    for j in range(per_family):
        for family in sorted(by_family):
            bucket = by_family[family]
            if j < len(bucket):
                selected.append((family,bucket[-j-1]))
            if len(selected) == total:
                return selected
    return selected


def candidate(rows, per_family=24, total=256):
    """Rebuild an experimental snapshot from verified history; don't deploy it."""
    selected = balance(rows,per_family,total)
    return replay([e for _,e in selected]),[f for f,_ in selected]


def gate(baseline, challenger):
    """Reject any lost closure, false proof, unequal budgets or no improvement.

    Rows are held-out, independent replay receipts keyed by problem ID. Caller
    must supply fresh problems and validate certificate evidence; this function
    does not adjudicate mathematical claims or choose the holdout.
    """
    if not baseline or baseline.keys() != challenger.keys():
        raise ValueError("unpaired rehearsal holdout")
    wins, costs = 0, 0
    blocked = []
    for cid in baseline:
        a,b = baseline[cid],challenger[cid]
        if a["budget"] != b["budget"]:
            raise ValueError("different replay budgets")
        for r in (a,b):
            n,w = r["budget"],r["work"]
            if (type(n) is not int or type(w) is not int or not 0 <= w <= n
                    or type(r["verified"]) is not bool or type(r["claimed"]) is not bool):
                raise ValueError("invalid rehearsal receipt")
        if b["claimed"] and not b["verified"]:
            blocked.append([cid,"unchecked claim"])
        if a["verified"] and not b["verified"]:
            blocked.append([cid,"lost verified closure"])
        wins += b["verified"] - a["verified"]
        costs += a["work"] - b["work"]
    return {"eligible_for_review":not blocked and (wins > 0 or costs > 0),
            "extra_verified":wins,"saved_work":costs,"blockers":blocked}

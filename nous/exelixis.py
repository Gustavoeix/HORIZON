"""Consolidate measured frontier costs without executing discovery or evaluation."""

from .core import update, digest
import math


def evolve_policy(mem, rollback=False):
    versions = mem.get("discovery_versions", [])
    if rollback:
        if not versions:
            raise ValueError("No discovery snapshot")
        entry = versions.pop()
        mem.put("discovery_policy", entry["weights"])
        mem.put("experience_cursor", entry["cursor"])
        mem.put("discovery_versions", versions)
        return dict(restored=entry["id"])
    start = mem.get("experience_cursor", 0)
    events = mem.db.execute(
        "select id,data from events where kind='discovery_cost' and id>? order by id",
        (start,),
    ).fetchall()
    if not events:
        return dict(status="no new cost records", cursor=start)
    import json

    w = mem.get("discovery_policy", {})
    snapshot = dict(weights=w.copy(), cursor=start, id=digest([start, w]))
    for _, raw in events:
        for state, costs in json.loads(raw):
            if len(set(costs.values())) < 2:
                continue
            minimum = min(costs.values())
            for action in sorted(costs):
                if costs[action] == minimum:
                    update(w, state, sorted(costs), action, 1, 0.005)
    if not all(math.isfinite(x) for x in w.values()):
        raise ArithmeticError("policy")
    mem.put("discovery_versions", versions + [snapshot])
    mem.put("discovery_policy", w)
    mem.put("experience_cursor", events[-1][0])
    return dict(status="experimental", snapshot=snapshot["id"], events=len(events))

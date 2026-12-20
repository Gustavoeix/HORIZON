"""Exact canonicalization for a narrow, explicitly typed equivalence."""

from fractions import Fraction
from .store import require, sha


def normalized(d):
    if d.get("kind") not in ("box", "sum"):
        return d
    t = d["task"]
    if not isinstance(t.get("poly"), list):
        return d
    # Preserve the encoding for certificate binding. Only group reordered terms for retrieval.
    return dict(d, task=dict(t, poly=sorted(t["poly"], key=sha)))


def tournament(s, jobs):
    groups = {}
    for k, j in jobs.items():
        spec = j["spec"]
        strategy = spec["strategy"]
        g = groups.setdefault(strategy, dict(attempts=0, verified=0, cost=0, open=[]))
        if j["state"] == "COMPLETED":
            g["attempts"] += 1
            g["cost"] += j["spent"]
            g["verified"] += int(
                s["m:" + j["result"]]["status"] in ("verified", "audited")
            )
        elif j["state"] == "CREATED":
            g["open"].append(k)
    for g in groups.values():
        g["yield_per_unit"] = g["verified"] / max(1, g["cost"])
    return sorted(groups.items(), key=lambda p: -p[1]["yield_per_unit"])

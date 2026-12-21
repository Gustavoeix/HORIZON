"""Adaptive frontier selection. The host supplies mathematical judgements."""

from .hive import jobs, ready


def next_step(s):
    memory = {k[2:]: v for k, v in s.items() if k.startswith("m:")}
    pending = [k for k, v in memory.items() if v["status"] == "open"]
    if not s["target"]:
        route = "kairos"
    elif any(
        v["kind"] == "proof" and v["status"] == "unverified" for v in memory.values()
    ):
        route = "elegchos"
    elif any(v["status"] == "refuted" for v in memory.values()) and pending:
        route = "analysis"
    elif any(k.startswith("fail:") and v >= 2 for k, v in s.items()):
        route = "aporia"
    elif not any(v["kind"] == "literature" for v in memory.values()):
        route = "episteme"
    elif not memory or not pending:
        route = "theoria"
    elif not jobs(s):
        route = "genesis"
    elif ready(s):
        route = "agon"
    else:
        route = "strategos"
    return dict(protocol=route, open=pending, queue=ready(s), direct_proof_allowed=True)

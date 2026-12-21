"""Reservations only. Host must actually create, stop and reconcile agents."""

from base.harness.runtime import execute

ROLES = {
    "DIANOIA": "THEORIA",
    "POIESIS": "GENESIS",
    "ANALOGIA": "ANALYSIS",
    "HEURISTIKE": "COMPUTATIO",
    "MATHESIS": "EPISTEME",
    "ELEGCHOS": "ELEGCHOS",
}


def coordinate(path, action, payload):
    if action == "task":
        payload = dict(payload, role=ROLES[payload["role"]])
    if action not in {
        "task",
        "schedule",
        "move",
        "record",
        "next",
        "finish",
        "pause",
        "stop",
        "deep",
        "exact",
        "strategy-gap",
        "strategy-route",
        "strategy-trial",
        "strategy-next",
    }:
        raise ValueError("unsupported mission operation")
    return execute(path, "main", action, payload)

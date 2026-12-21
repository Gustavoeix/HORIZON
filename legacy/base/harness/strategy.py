"""Advisory, target-bound strategy records. This module is not a proof verifier."""
import re

from .store import require, sha


RESULTS = {"local", "no_progress", "partial_lemma", "gap_advance",
           "route_refuted", "budget_exhausted", "review_needed"}
VALIDATED = {"audited", "verified"}
LIMIT = 2


def ident(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", value),
            "expected a short ID")
    return value


def line(value):
    require(isinstance(value, str) and 0 < len(value.strip()) <= 1000, "expected a brief statement")
    return value.strip()


def key(s, prefix, value):
    return prefix + ":" + sha(s["target"]) + ":" + ident(value)


def get(s, prefix, value):
    k = key(s, prefix, value)
    require(k in s, "unknown " + prefix)
    return s[k]


def normalized(value):
    return " ".join(re.findall(r"\w+", value.casefold()))


def evidence(s, result):
    return s.get("m:" + result["evidence"], {}) if result.get("evidence") else {}


def accepted(s, result):
    found = evidence(s, result)
    if found.get("status") not in VALIDATED:
        return False
    return result["result"] not in {"gap_advance", "route_refuted"} or (
        found.get("status") == "audited"
        and found.get("scope") == {
            "target": sha(s["target"]), "gap": result["gap"],
            "route": result["route"], "effect": result["result"],
        }
        and found.get("kind") in {"lemma", "proof", "strategy-audit"}
    )


def recommend(s, gap, route=None):
    objective = get(s, "sgap", gap)
    locked = sha(s["target"])
    routes = {value["id"]: value for k, value in s.items()
              if k.startswith("sroute:" + locked + ":") and value["gap"] == gap}
    trials = [value for k, value in s.items()
              if k.startswith("strial:" + locked + ":") and value["gap"] == gap]
    states = {}
    for rid in sorted(routes):
        history = sorted((v for v in trials if v["route"] == rid), key=lambda v: v["sequence"])
        stalled = 0
        advanced = blocked = budget = pending = False
        for v in history:
            result = v["result"]
            if result == "budget_exhausted":
                budget = True
            elif result == "review_needed" or (v.get("evidence") and not accepted(s, v)):
                pending = True
            elif result == "route_refuted":
                blocked = True
            elif result == "gap_advance":
                advanced = True
                stalled = 0
                pending = False
            else:
                # A verified example or scoped lemma is not a gap-level gain.
                stalled += 1
        kind = ("refuted_route" if blocked else "budget_stop" if budget else
                "stalled" if stalled >= LIMIT else "needs_review" if pending else
                "advance" if advanced else "explore")
        states[rid] = {"state": kind, "nonadvancing": stalled, "attempts": len(history)}
    if route is not None:
        require(ident(route) in routes, "route does not address this gap")
    usable = [rid for rid in sorted(routes) if rid != route
              and states[rid]["state"] in {"advance", "explore"}
              and (route is None or routes[rid]["family"] != routes[route]["family"])]
    usable.sort(key=lambda rid: (states[rid]["state"] != "advance", states[rid]["attempts"], rid))
    current = states[route]["state"] if route is not None else None
    if current in {"advance", "explore"}:
        action, choice = "continue", route
    elif current == "needs_review":
        action, choice = "review", route
    elif usable:
        action, choice = ("switch" if route else "explore"), usable[0]
    else:
        action, choice = "hold", None
    return {"gap": gap, "obligation": objective["obligation"], "action": action,
            "route": choice, "states": states, "advisory": True, "closes_target": False}


def execute(s, op, d, head):
    require(s.get("target"), "lock the target first")
    if op == "strategy-next":
        return recommend(s, ident(d.get("gap")), d.get("route"))
    item = ident(d.get("id"))
    if op == "strategy-gap":
        k = key(s, "sgap", item)
        require(k not in s, "gap already exists")
        s[k] = {"id": item, "obligation": line(d.get("obligation")),
                "closure_test": line(d.get("closure_test"))}
    elif op == "strategy-route":
        k = key(s, "sroute", item)
        require(k not in s, "route already exists")
        gap = get(s, "sgap", d.get("gap"))["id"]
        family = ident(d.get("family"))
        mechanism = line(d.get("mechanism"))
        require(not any(k0.startswith("sroute:" + sha(s["target"]) + ":") and
                        v["gap"] == gap and
                        (v["family"] == family or normalized(v["mechanism"]) == normalized(mechanism))
                        for k0, v in s.items()), "reuse the existing route family")
        s[k] = {"id": item, "gap": gap, "family": family, "mechanism": mechanism,
                "falsifier": line(d.get("falsifier"))}
    elif op == "strategy-trial":
        require(d.get("expected_head") == head["id"], "stale attempt; review against current revision")
        k = key(s, "strial", item)
        require(k not in s, "attempt already exists")
        route = get(s, "sroute", d.get("route"))
        result = d.get("result")
        require(isinstance(result, str) and result in RESULTS, "unknown trial result")
        sequence = 1 + max((v["sequence"] for k0, v in s.items()
                            if k0.startswith("strial:" + sha(s["target"]) + ":") and
                            v["route"] == route["id"]), default=0)
        candidate = {"sequence": sequence, "id": item, "gap": route["gap"], "route": route["id"],
                     "result": result, "summary": line(d.get("summary")), "revision": head["n"] + 1}
        if result not in {"budget_exhausted", "review_needed"}:
            ref = ident(d.get("evidence"))
            candidate["evidence"] = ref
            require(accepted(s, candidate), "missing, unverified or wrongly scoped evidence")
            ev = evidence(s, candidate)
            claim = ev["claim"]
            # Stable across artifact IDs and superficial text differences, not semantic equivalence.
            fp = sha([route["gap"], normalized(claim) if isinstance(claim, str) else claim])
            require(not any(k0.startswith("strial:" + sha(s["target"]) + ":") and
                            (v.get("evidence") == ref or v.get("fingerprint") == fp)
                            for k0, v in s.items()), "evidence already counted")
            candidate["fingerprint"] = fp
        require(not any(k0.startswith("strial:" + sha(s["target"]) + ":") and
                        v["route"] == route["id"] and
                        v["result"] == "route_refuted" and accepted(s, v)
                        for k0, v in s.items()), "route refuted, register a different approach")
        s[k] = candidate
    else:
        raise ValueError("unknown strategy operation")
    return s[k]

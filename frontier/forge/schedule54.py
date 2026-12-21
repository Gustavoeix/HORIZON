"""Call-local, evidence-gated search agenda. A prerequisite is never an axiom.

Search and certificate replay are separate actions. A rejected candidate says
nothing about the original claim. Independent jobs may examine a new candidate
for a settled goal. Only a search (not a request to check a particular witness)
can use another route's already-replayed answer without running its backend.
"""
from __future__ import annotations
from collections import Counter
import json

from . import engine
from .ir import Obligation, wire


def _int(x, lo, hi, label):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("invalid " + label)
    return x


def _classify(p, c, v):
    if not v.get("accepted") is True:
        return "rejected"
    if v.get("finish") == "inconsistent_premises":
        return "inconsistent_premises"
    if v.get("polarity") == "refutation":
        return "refuted"
    # For these wrappers verify already replayed the bound original problem.
    if c.get("kind") in (engine.EXPLORE_TAG, "discovery51_receipt"):
        return "proved"
    return "proved" if engine._exact_goal(p, c) else "partial"


def run(request):
    """Run a topologically declared portfolio of packet searches and checks.

    The logical limit counts dispatches, backend-reported search work and
    *top-level* replay invocations; neither a FLOP nor a wall-time bound.
    policy='declared' disables short-cuts but applies the same gates, verifier,
    job caps and total budget. Result exports contain only plain JSON.
    """
    req = json.loads(wire(request))
    if type(req) is not dict or set(req) - {"jobs", "budget", "policy"}:
        raise ValueError("invalid agenda")
    budget = _int(req.get("budget", 4096), 0, 1_000_000, "agenda budget")
    policy = req.get("policy", "adaptive")
    if policy not in ("adaptive", "declared"):
        raise ValueError("invalid agenda policy")
    jobs = req.get("jobs")
    if type(jobs) is not list or not 1 <= len(jobs) <= 256:
        raise ValueError("an agenda requires 1..256 jobs")
    table, rank = {}, {}
    for j in jobs:
        if type(j) is not dict or set(j) - {"id", "problem", "certificate", "requires", "budget"}:
            raise ValueError("invalid job fields")
        name, needs = j.get("id"), j.get("requires", [])
        if type(name) is not str or not 1 <= len(name) <= 96 or name in table:
            raise ValueError("invalid or duplicate job ID")
        if (type(needs) is not list or any(type(s) is not str or s not in table for s in needs)
                or len(needs) != len(set(needs))):
            raise ValueError("dependencies must be distinct, previously declared jobs")
        node = Obligation.parse(j.get("problem"))
        check = "certificate" in j
        cap = _int(j.get("budget", 256), 1, 1_000_000, "job budget")
        certkey = wire(j["certificate"]) if check else None
        family = node.kind if node.kind != "structural" else "structural:" + str(
            j["problem"].get("target", {}).get("type", "unknown")
            if type(j["problem"].get("target")) is dict else "unknown")
        rank[name] = len(table)
        table[name] = (j, node, cap, certkey, family, needs)

    pending = set(table)
    results, exact, checks, dry = {}, {}, {}, {}
    adaptive = policy == "adaptive"
    attempts = Counter()
    history = []
    metrics = dict(dispatches=0, search_calls=0, provider_work=0, replay_calls=0,
                   witness_cache_hits=0, target_cache_hits=0, envelope_rejections=0,
                   repeated_open_searches_skipped=0, gate_blocks=0, unmetered_grant_forfeited=0, logical_charged=0)
    while pending:
        remaining = budget - metrics["logical_charged"]
        # The user may request inspection of a negative or exploratory path as a
        # separate job, but a negative/partial observation cannot unlock a gate.
        ready = []
        for nm in sorted(pending, key=rank.get):
            j, n, cap, ck, fam, needs = table[nm]
            denied = [s for s in needs if s in results and results[s]["status"] != "proved"]
            if denied:
                results[nm] = {"status":"blocked", "unproved_prerequisites":denied}
                metrics["gate_blocks"] += 1
                pending.remove(nm)
                continue
            if not all(s in results for s in needs):
                continue
            key = (n.payload, ck)
            cheap = (ck is not None and adaptive and (key in checks or
                type(j["certificate"]) is not dict or
                (j["certificate"].get("kind") in (engine.EXPLORE_TAG, "discovery51_receipt")
                 and j["certificate"].get("problem") != n.key)))
            done = adaptive and ck is None and n.payload in exact
            exhausted = adaptive and ck is None and (n.payload, cap) in dry
            # Non-memoized search reserves its final replay before starting.
            cost = 1 if cheap or done or exhausted else 2 if ck is not None else 3
            if cost <= remaining:
                ready.append((nm, cost, cheap or done or exhausted))
        if not ready:
            break
        if policy == "declared":
            chosen = ready[0]
        elif metrics["dispatches"] % 4 == 3:
            # Every fourth action gives a least-visited eligible family a slot.
            chosen = min(ready, key=lambda u:(attempts[table[u[0]][4]], rank[u[0]]))
        else:
            chosen = min(ready, key=lambda u:(not u[2],u[1],attempts[table[u[0]][4]],rank[u[0]]))
        nm = chosen[0]
        j, n, cap, ck, fam, needs = table[nm]
        key = (n.payload, ck)
        pending.remove(nm)
        attempts[fam] += 1
        metrics["dispatches"] += 1
        metrics["logical_charged"] += 1
        op = "replay"
        cert = j.get("certificate")
        saved = None
        status = None
        if ck is None and adaptive and n.payload in exact:
            op = "reuse_target"
            saved = exact[n.payload]
            metrics["target_cache_hits"] += 1
        elif ck is None and adaptive and (n.payload, cap) in dry:
            op = "repeat_open_search"
            status = "open"
            metrics["repeated_open_searches_skipped"] += 1
        elif ck is not None and adaptive and key in checks:
            op = "reuse_witness_verdict"
            saved = checks[key]
            metrics["witness_cache_hits"] += 1
        elif ck is not None and adaptive and chosen[2]:
            op, status = "reject_envelope", "rejected"
            metrics["envelope_rejections"] += 1
        elif ck is None:
            op = "search"
            grant = min(cap, remaining - 2)
            metrics["search_calls"] += 1
            try:
                out = engine.research(j["problem"], budget=grant, evaluation=True, learn=False)
            except (ValueError, KeyError, TypeError, IndexError, ArithmeticError, RecursionError):
                # The backend supplied no measurement. Reserve its whole grant
                # conservatively, but never mislabel this number as measured work.
                metrics["unmetered_grant_forfeited"] += grant
                metrics["logical_charged"] += grant
                status, op = "open", "provider_declined"
                dry[(n.payload, grant)] = True
            else:
                used = _int(out.get("work"), 0, grant, "provider work report")
                metrics["provider_work"] += used
                metrics["logical_charged"] += used
                cert = out.get("certificate")
                if cert is None:
                    status = "open"
                    # Identical grants only. No monotonicity of search assumed.
                    dry[(n.payload, grant)] = True
        if saved is not None:
            # An alias points to the original report, not a second serialized
            # copy of a potentially large independent proof object.
            result = {"status":results[saved]["status"],"source":saved}
        else:
            if status is None:
                metrics["replay_calls"] += 1
                metrics["logical_charged"] += 1
                verdict = engine.verify(j["problem"], cert)
                status = _classify(j["problem"], cert, verdict)
            result = {"status":status}
            if status not in {"open","rejected"} and cert is not None:
                result["certificate"] = cert
            if ck is not None:
                checks[key] = nm
        results[nm] = result
        if result["status"] in ("proved", "refuted"):
            older = exact.setdefault(n.payload, nm)
            if results[older]["status"] != result["status"]:
                raise RuntimeError("conflicting native verdicts for the same target")
        history.append({"job":nm,"action":op,"status":result["status"]})
    for nm in sorted(pending, key=rank.get):
        results[nm] = {"status":"open","reason":"agenda budget or pending prerequisites"}
    return {"engine":"evidence_agenda54","policy":policy,"results":{nm:results[nm] for nm in table},
            "metrics":metrics,"trace":history,"budget":budget,
            "scope":"Gates are scheduling prerequisites, not proof rules. Open and rejected are not refutations. Counts are operations, not tokens."}

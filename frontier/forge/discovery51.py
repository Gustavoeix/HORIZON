"""Research adapters; candidate generation never gets to confer validity."""
from __future__ import annotations

from collections import Counter

from .ir import digest

KINDS = frozenset({"research_hypergraph", "separator_marginal", "partition_leading_term"})


def order_is_essential(problem):
    """A count-preserving rule rules out every rank of letter counts."""
    if type(problem.get("target")) is not dict or problem["target"].get("type") != "termination":
        return False
    from .creative import _word_source
    try:
        _, _, pairs = _word_source(problem)
        return any(Counter(lhs) == Counter(rhs) for lhs, rhs in pairs)
    except (ValueError, KeyError, IndexError, TypeError):
        return False


def verify_route(problem, wrapped):
    """A route receipt is bound to the original goal, including every guard."""
    if (set(wrapped) != {"kind", "route", "problem", "receipt"} or
        wrapped["kind"] != "discovery51_receipt" or wrapped["problem"] != digest(problem)
        or type(wrapped["receipt"]) is not dict):
        return {"accepted": False, "reason": "discovery receipt does not bind the original goal"}
    route, cert = wrapped["route"], wrapped["receipt"]
    if route == "separator" and problem.get("kind") in {"separator_marginal", "partition_leading_term"}:
        from .separator_lemmas import verify
        return {"accepted": verify(problem, cert) is True, "scope": "exact finite factor model"}
    if route == "graph" and problem.get("kind") == "research_hypergraph":
        from .discovery_graph import verify
        return verify(problem, cert)
    if route == "word_cycle" and problem.get("kind") in (None, "structural"):
        from .cycle51 import verify
        return {"accepted": verify(problem, cert) is True, "polarity": "refutation",
                "scope": "nontermination from a repeating sequence of whole-word rewrites"}
    if route == "evolution" and problem.get("kind") in (None, "structural"):
        from .evolve51 import verify
        return {"accepted": verify(problem, cert) is True,
                "scope": "termination of all declared contextual word rewrites"}
    return {"accepted": False, "reason": "discovery route not applicable"}


def route(problem, budget, *, cursor=None, ablate=()):
    kind = problem.get("kind")
    if kind == "research_hypergraph":
        from .discovery_graph import run
        raw, label = run(problem, budget=budget, checkpoint=cursor), "graph"
    elif kind in {"separator_marginal", "partition_leading_term"}:
        from .separator_lemmas import solve
        raw, label = solve(problem, budget=budget, factorize="lemma" not in ablate), "separator"
    else:
        from .evolve51 import discover, MAX_BUDGET
        from .cycle51 import find
        loop = find(problem, budget) if "cycle_shortcut" not in ablate else {
            "work": 0, "certificate": None}
        if loop["certificate"] is not None:
            raw, label = dict(loop, status="refuted"), "word_cycle"
        else:
            raw, label = discover(problem, budget=min(MAX_BUDGET, budget - loop["work"]),
                                  ablate=sorted(set(ablate) & {"order", "recombine"})), "evolution"
            raw["work"] = raw["work_used"] + loop["work"]
            raw["cycle_probe_work"] = loop["work"]
    spent, cert = raw.get("work", raw.get("work_used")), raw.get("certificate")
    if type(spent) is not int or not 0 <= spent <= budget:
        raise RuntimeError("discovery operator exceeded its logical work budget")
    receipt = {"kind": "discovery51_receipt", "route": label,
               "problem": digest(problem), "receipt": cert}
    verdict = verify_route(problem, receipt)
    accepted = verdict.get("accepted") is True
    negative = raw.get("status") in {"refuted", "disproved"}
    status = ("refuted" if negative else "verified") if accepted else "open"
    if accepted and verdict.get("finish") == "inconsistent_premises":
        status = "inconsistent_premises"
    return {k: v for k, v in raw.items() if k not in {"certificate", "checkpoint", "status"}} | {
        "engine": "FORGE 1.1", "budget": budget, "work": spent, "status": status,
        "certificate": receipt if accepted else None, "route": label,
        "discovery_cursor": raw.get("graph_checkpoint") if not accepted and label == "graph" else None,
        "replay": verdict,
    }


def check_program(problem, program):
    """Host-supplied typed rank, built from bounded declarative primitives."""
    from .evolve51 import run_program
    try:
        given = run_program(problem, program)
        cert = given.get("certificate")
        if type(cert) is dict:
            receipt = {"kind": "discovery51_receipt", "route": "evolution",
                       "problem": digest(problem), "receipt": cert}
            verdict = verify_route(problem, receipt)
            if verdict["accepted"] is True:
                return {"status": "verified", "certificate": receipt, "replay": verdict,
                        "scope": "deterministic check of this proposal, not a novelty claim"}
        return {"status": "open", "certificate": None, "reason": "no verified rank"}
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError) as exc:
        return {"status": "rejected", "certificate": None, "reason": str(exc)[:160]}

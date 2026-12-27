"""Goal-directed insight scheduling inside FORGE's Mathematical Reasoning Accelerator.

Finite ground Horn entailment is conditional on the *supplied* rules. Only an
independently replayed, positively typed native MRA packet may seed a new fact.
The scheduler's estimates and choices are not proof steps.
"""
from __future__ import annotations

import json
from time import perf_counter_ns

from .ir import digest, wire

# Explicit positive/negative native receipts only. This is not a fallback to
# free-form prose, an arbitrary plugin, or a route whose Boolean says "handled".
_NATIVE = frozenset({"avoidance_density", "global_polynomial_sign", "infinite_avoidance", "structure_sentence", "first_order_consequence", "recurrence_shortcut", "minimum_horn_proof", "proof_macro_synthesis",
                     "proof_macro_application", "network_boundary_shortcut",
                     "polynomial_path_sum", "polynomial_orbit", "equational_shortcut", "finite_operator_synthesis", "finite_operator_transport"})
SCOPE = ("Entailment in the supplied finite ground Horn model, conditional on its "
         "hypotheses, rules and the user's interpretation of each bound atom; "
         "not a proof that a prose conjecture or its translation is correct.")
TAG = "forge.mra.bound_gap_derivation/1"


def _int(n, lo, hi):
    return type(n) is int and lo <= n <= hi


def _validate(q):
    if type(q) is not dict or (set(q) - {"frontier", "bindings", "candidates", "budget", "policy",
                                         "candidate_limit", "per_candidate_budget"}):
        raise ValueError("invalid ASSIST packet")
    q = json.loads(wire(q))
    f, b, cs = q["frontier"], q["bindings"], q["candidates"]
    if type(f) is not dict or f.get("kind") != "reasoning_bottleneck":
        raise ValueError("a typed reasoning_bottleneck frontier is required")
    gaps = f.get("gaps")
    if (type(gaps) is not list or not all(type(g) is str for g in gaps)
            or len(gaps) > 10 or type(b) is not dict or set(b) != set(gaps)):
        raise ValueError("bind every declared gap, and only declared gaps, to a native contract")
    for p in b.values():
        if type(p) is not dict or type(p.get("kind")) is not str or p["kind"] not in _NATIVE:
            raise ValueError("gap is not bound to a supported native MRA contract")
    if type(cs) is not list or len(cs) > 32:
        raise ValueError("at most 32 bounded candidates")
    ids = set()
    for c in cs:
        if (type(c) is not dict or set(c) - {"id", "gap", "problem", "certificate", "estimated_work"}
                or type(c.get("id")) is not str or not 1 <= len(c["id"]) <= 128
                or c["id"] in ids or type(c.get("gap")) is not str or c["gap"] not in b):
            raise ValueError("candidate needs a unique id and a declared, bound gap")
        ids.add(c["id"])
        if "problem" in c and wire(c["problem"]) != wire(b[c["gap"]]):
            raise ValueError("candidate packet differs from original binding")
        if not _int(c.get("estimated_work", 1), 1, 1000000):
            raise ValueError("estimated_work must be a positive logical cost")
    budget = q.get("budget", 10000)
    limit = q.get("candidate_limit", len(cs))
    policy = q.get("policy", "adaptive")
    if (not _int(budget, 0, 1000000) or not _int(limit, 0, 32)
            or not _int(q.get("per_candidate_budget", budget), 0, 1000000) or policy not in ("adaptive", "declared")):
        raise ValueError("invalid budget, candidate_limit or selection policy")
    return f, b, cs, budget, limit, policy


def _logic(f):
    """Bound and validate a proof's Horn language independently of diagnosis."""
    if set(f) != {"kind", "hypotheses", "rules", "goal", "gaps"}:
        raise ValueError("invalid Horn fields")
    def atoms(xs):
        return (type(xs) is list and len(xs) <= 96 and all(
            type(x) is str and 1 <= len(x) <= 96 for x in xs) and len(xs) == len(set(xs)))
    if not all(atoms(f[k]) for k in ("hypotheses", "gaps")) or not atoms([f["goal"]]):
        raise ValueError("invalid Horn atoms")
    vocab = set(f["hypotheses"] + f["gaps"] + [f["goal"]])
    if set(f["hypotheses"]) & set(f["gaps"]):
        raise ValueError("a gap cannot be one of the assumed hypotheses")
    rs = f["rules"]
    if type(rs) is not list or len(rs) > 96:
        raise ValueError("invalid Horn rule count")
    ids = set()
    for r in rs:
        if (type(r) is not dict or set(r) != {"id", "premises", "conclusion"}
                or not atoms([r["id"]]) or r["id"] in ids or not atoms(r["premises"])
                or not atoms([r["conclusion"]])):
            raise ValueError("invalid Horn rule")
        ids.add(r["id"])
        vocab.update(r["premises"])
        vocab.add(r["conclusion"])
    if len(vocab) > 96:
        raise ValueError("Horn vocabulary exceeds bound")
    return rs


def _derive(f, proved):
    """Produce only the rules from the actual first proof of the goal."""
    have = set(f["hypotheses"]) | set(proved)
    producer, steps = {}, []
    while f["goal"] not in have:
        size = len(have)
        for r in f["rules"]:
            h = r["conclusion"]
            if h not in have and have.issuperset(r["premises"]):
                have.add(h)
                steps.append(r)
                producer[h] = r
        if size == len(have):
            return False, [], []
    required, trace = {f["goal"]}, []
    for r in reversed(steps):
        if r["conclusion"] in required:
            required.update(r["premises"])
            trace.append(r["id"])
    seeds = sorted((required & set(proved)) - set(f["hypotheses"]) - set(producer))
    return True, seeds, list(reversed(trace))


def _outcome(p, cert, native_replay=None):
    from . import engine
    from .explore_routes import TAG as WRAPPED
    if type(cert) is not dict or cert.get("kind") != WRAPPED or cert.get("problem") != digest(p):
        return "rejected"
    # Only a verdict returned by engine.research on this very binding is reused.
    # Externally supplied certificates and public goal replay never take this path.
    verdict = native_replay if type(native_replay) is dict else engine.verify(p, cert)
    polarity = verdict.get("polarity")
    if verdict.get("accepted") is True and polarity in ("proof", "refutation"):
        return polarity
    return "rejected"


def _lead(bindings, seeds, receipts):
    # Render just one evidence-backed mathematical operation, not the portfolio.
    if not seeds:
        return None
    from .accelerate55 import summarize
    atom = seeds[0]
    card = summarize(bindings[atom], receipts[atom], {"polarity":"proof"})
    return {"gap":atom, "contract":digest(bindings[atom]), "insight":card}


def replay(request, certificate):
    """Check only mathematical derivability; estimated costs, policy and logs are not proof."""
    try:
        f, b, *_ = _validate(request)
        _logic(f)
        c = json.loads(wire(certificate))
        if (type(c) is not dict or set(c) != {"kind", "problem", "positive", "steps"}
                or c["kind"] != TAG or c["problem"] != digest([f, b])
                or type(c["positive"]) is not dict or not set(c["positive"]) <= set(b)
                or type(c["steps"]) is not list or len(c["steps"]) > len(f["rules"])):
            return {"accepted": False}
        if any(_outcome(b[g], cert) != "proof" for g, cert in c["positive"].items()):
            return {"accepted": False}
        have = set(f["hypotheses"]) | set(c["positive"])
        rs = {r["id"]: r for r in f["rules"]}
        for name in c["steps"]:
            r = rs.get(name)
            if r is None or r["conclusion"] in have or not have.issuperset(r["premises"]):
                return {"accepted": False}
            have.add(r["conclusion"])
        needed = {f["goal"]}
        for name in reversed(c["steps"]):
            r = rs[name]
            if r["conclusion"] not in needed:
                return {"accepted": False}
            needed.remove(r["conclusion"])
            needed.update(r["premises"])
        if needed - set(f["hypotheses"]) != set(c["positive"]):
            return {"accepted":False}
        ok = f["goal"] in have
        return {"accepted": ok, "scope": SCOPE, "polarity": "proof" if ok else None,
                "goal":f["goal"], "discharged":sorted(c["positive"]), "checked_steps":len(c["steps"]),
                "lead":_lead(b, sorted(c["positive"]), c["positive"]) if ok else None}
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError, RecursionError):
        return {"accepted": False}


def _pick(remaining, known, repairs, policy):
    # A newly certified gap may complete several previously minimal supports.
    # Remove completed parts, dominated supersets, and supports for which no
    # further candidate exists. This is an exact counterfactual on this model,
    # not an estimate of whether the mathematical operation will actually work.
    seen, reduced = set(), []
    costs = {}
    for c in remaining:
        g = c["gap"]
        costs[g] = min(costs.get(g, 1000001), c.get("estimated_work", 1))
    for r in repairs:
        deficit = frozenset(r) - known
        if deficit and deficit <= costs.keys() and deficit not in seen:
            seen.add(deficit)
            reduced.append(deficit)
    supports = [s for s in reduced if not any(t < s for t in reduced)]
    if not supports:
        return None, None
    ranked = []
    for i, c in enumerate(remaining):
        g = c["gap"]
        matching = [s for s in supports if g in s]
        if not matching and policy == "adaptive":
            continue
        estimate = c.get("estimated_work", 1)
        cost = min((sum(costs[a] for a in s - {g}) + estimate for s in matching), default=None)
        one_step = any(len(s) == 1 for s in matching)
        score = (cost if cost is not None else 10**9, not one_step, -len(matching), estimate, i)
        rationale = {"matching_minimal_supports":len(matching), "available_minimal_supports":len(supports),
                     "alone_completes_goal":one_step, "cheapest_route_estimate":cost,
                     "candidate_estimate":estimate, "estimate_is_not_proof":True}
        if policy == "declared":
            return i, rationale
        ranked.append((score, i, rationale))
    if not ranked:
        return None, None
    _, idx, audit = min(ranked)
    return idx, audit


def run(request):
    from . import engine, bottleneck56
    f, b, cs, budget, limit, policy = _validate(request)
    _logic(f)
    native_cap = request.get("per_candidate_budget", budget)
    t0 = perf_counter_ns()
    work = diag_work = native_work = 0
    log, positive, negatives = [], {}, set()
    remaining = list(cs)
    if policy == "adaptive":
        for candidate in remaining:
            if "estimated_work" in candidate or "certificate" in candidate:
                continue
            problem = b[candidate["gap"]]
            if problem["kind"]=="avoidance_density":
                from .density import patterns
                width = max(map(len,patterns(problem)),default=1)
                candidate["estimated_work"] = min(1000000,4**min(width,10))
            elif problem["kind"]=="global_polynomial_sign":
                from .signs import reduce_problem
                polynomial,_ = reduce_problem(problem)
                candidate["estimated_work"] = len(polynomial)**3
            if problem["kind"]=="structure_sentence":
                from .logic import Reader
                reader = Reader()
                reader.read(problem["sentence"])
                order = problem["structure"]["order"]
                if _int(order,1,64):
                    candidate["estimated_work"] = min(1000000,order**len(reader.variables))
            elif problem["kind"]=="first_order_consequence":
                from .first_order import parse
                signature,_,_ = parse(problem)
                branching = sum(arity for kind,arity in signature.values() if kind=="function")
                candidate["estimated_work"] = min(1000000,(1+len(problem["axioms"])) *
                                                   (1+branching)**problem.get("max_depth",3))
            elif problem["kind"]=="infinite_avoidance":
                from .infinite import parse
                alphabet,patterns = parse(problem)
                width = max(map(len,patterns),default=1)
                # Estimate prefix compilation plus exploration of short histories.
                candidate["estimated_work"] = min(1000000,sum(map(len,patterns)) +
                                                  len(alphabet)**min(width,12))
    reason = "no_available_repair"
    def clean_derivation():
        # A refuted atom cannot justify a return path merely because the
        # declared Horn rules also derive it. Other branches remain eligible.
        safe_rules = [r for r in f["rules"] if r["conclusion"] not in negatives
                      and negatives.isdisjoint(r["premises"])]
        return _derive(f | {"rules":safe_rules}, positive)
    def finish():
        reached, used, steps = clean_derivation()
        conflicts = sorted(g for g in negatives if _derive(f | {"goal":g}, positive)[0])
        proof = ({"kind":TAG, "problem":digest([f,b]), "positive":{a:positive[a] for a in used},
                  "steps":steps} if reached else None)
        # Positive seeds passed native replay and the derivation was built solely
        # from them; the full certificate remains independently replayable.
        return {"status":"verified" if reached else "open", "goal_reached":reached,
                "insight":{"goal":f["goal"], "decision":"use_checked_return_path" if reached else "abstain",
                           "discharged":used if reached else sorted(positive), "reason":"goal_derived" if reached else ("observed_contract_conflicts_with_supplied_rules" if conflicts else reason),
                           "conflicting_atoms":conflicts,
                           "horn_steps":len(steps), "lead":_lead(b, used if reached else sorted(positive), positive)}, "scope":SCOPE, "history":log, "certificate":proof,
                "work":work, "accounting":{"budget":budget, "candidate_limit":limit, "policy":policy,
                    "diagnosis_units":diag_work, "per_candidate_budget":native_cap, "selection_dispatches":len(log), "native_constructor_units":native_work,
                    "elapsed_ns":perf_counter_ns()-t0, "unit_scope":"Diagnosis and constructor instrumented work plus one per dispatch. Bounded ranking, packet validation, replay and marshalling are timed, not billed as search units."},
                "host_calls":0, "host_tokens":None}
    if _derive(f, positive)[0]:
        return finish()
    if not budget or not limit:
        reason = "budget_or_candidate_limit"
        return finish()
    d = bottleneck56.analyze(f, budget=budget)
    diag_work = d.get("work", 0)
    if not _int(diag_work, 0, budget):
        raise RuntimeError("diagnosis exceeded its logical allowance")
    work += diag_work
    if d.get("status") != "verified":
        reason = "diagnosis_open"
        return finish()
    repairs = d["diagnosis"]["repairs"]
    while remaining and len(log) < limit and work < budget:
        idx, rank = _pick(remaining, set(positive), repairs, policy)
        if idx is None:
            break
        c = remaining.pop(idx)
        gap, p = c["gap"], b[c["gap"]]
        work += 1
        charged = 0
        detail = None
        if "certificate" in c:
            cert = c["certificate"]
            outcome = _outcome(p, cert)
        else:
            cert = None
            allowance = min(native_cap, budget-work)
            try:
                raw = engine.research(p, budget=allowance, evaluation=True)
                charged = raw.get("work")
                if not _int(charged, 0, allowance):
                    raise RuntimeError("constructor exceeded its logical allowance")
                cert = raw.get("certificate")
                outcome = _outcome(p, cert, raw.get("replay")) if cert is not None else "inconclusive"
                if outcome == "inconclusive" and raw.get("reason"):
                    detail = str(raw["reason"])[:160]
            except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
                # No trustworthy meter for a constructor which aborted.
                charged = allowance
                outcome, detail = "invalid_or_unmetered", str(exc)[:160]
        native_work += charged
        work += charged
        log.append({"id":c["id"], "gap":gap, "binding":digest(p), "decision":rank,
                    "outcome":outcome, "native_work":charged, "detail":detail})
        if outcome == "proof":
            positive[gap] = cert
        elif outcome == "refutation":
            negatives.add(gap)
        # A checked negative result affects only this exact proposed gap, not
        # the enclosing Horn goal or any other atom. Failed searches may retry.
        remaining = [x for x in remaining if x["gap"] not in positive and x["gap"] not in negatives]
        if clean_derivation()[0]:
            break
    if work >= budget or len(log) >= limit:
        reason = "budget_or_candidate_limit"
    return finish()


def _from_native(problem, budget):
    if type(problem) is not dict or problem.get("kind") != "adaptive_insight_selection" or "budget" in problem:
        raise ValueError("native selection requires an outer constructor budget")
    return {k:v for k,v in problem.items() if k != "kind"} | {"budget":budget}


def discover(problem, *, budget=10000):
    return run(_from_native(problem, budget))


def verify(problem, certificate):
    try:
        return replay(_from_native(problem, 0), certificate)
    except (ValueError, TypeError, KeyError):
        return {"accepted":False}

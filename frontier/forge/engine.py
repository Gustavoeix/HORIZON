"""Single bounded research loop for FORGE 1.0; no host inference or daemon.

A frontier contains typed obligations, not conversations. Deterministic routes
are considered by estimated search cost, and a child's evidence is released to
its parents only after proof replay. Learning is opt-in, transactional, and
disabled for evaluation. Refusing or exhausting a search means OPEN.
"""
from __future__ import annotations

import json
from time import perf_counter_ns
from . import laboratory
from .ir import ObligationGraph, Obligation, wire
from .discovery51 import KINDS as DISCOVERY_KINDS
from .explore_routes import KINDS as EXPLORE_KINDS, TAG as EXPLORE_TAG
from .structural import structural_packet, research_structural, replay as replay_structural, disproves

MECHANISMS = laboratory.ABLATIONS | frozenset(("synthesis", "library", "reformulation", "structural", "decomposition", "lemma", "theory", "historical", "tangent", "subdivision", "quotient_refinement", "cegis", "equality_saturation", "evolution", "proof_hypergraph", "order", "recombine", "cycle_shortcut", "extensible_discovery", "nonlinear", "recombination", "cegis"))
PACKING = frozenset(("independent_set", "set_packing"))
SCALE_KINDS = frozenset(("shared_horn_proof","factor_product","signed_assignment","tight_paths","finite_guidance","nuisance_completion"))
MAX_BUDGET = 1_000_000


def _parts(p):
    if (set(p) != {"kind", "goals"} or type(p["goals"]) is not list
            or not 1 <= len(p["goals"]) <= 64):
        raise ValueError("all_of requires 1..64 explicit subgoals")
    return p["goals"]


def _mir(p):
    if (set(p) - {"kind", "objects", "signature", "context", "goal"} or "goal" not in p
            or type(p.get("context", [])) is not list or len(p.get("context", [])) > 128):
        raise ValueError("invalid scoped MIR sequent")
    from logos.morphe import read
    return read(p)


def _call_proof(problem, cert):
    if problem.get("kind") in SCALE_KINDS:
        from horizon.prism.structural import check
        return check(problem, cert)
    if cert.get("kind") == EXPLORE_TAG:
        from .explore_routes import verify as verify_exploration
        return verify_exploration(problem, cert)
    if cert.get("kind") == "discovery51_receipt":
        from .discovery51 import verify_route
        return verify_route(problem, cert)
    if structural_packet(problem):
        return replay_structural(problem, cert)
    kind = problem["kind"]
    if kind == "all_of":
        parts = _parts(problem)
        keys = [Obligation.parse(p).key for p in parts]
        if (set(cert) != {"kind", "children"} or cert["kind"] != "conjunction"
                or type(cert["children"]) is not dict or set(cert["children"]) != set(keys)):
            return {"accepted": False, "reason": "missing or extra premises"}
        done = set()
        for p, key in zip(parts, keys):
            if key not in done and (not verify(p, cert["children"][key])["accepted"]
                                    or not _exact_goal(p, cert["children"][key])):
                return {"accepted": False, "reason": "child rejected"}
            done.add(key)
        return {"accepted": True, "scope": "the conjunction of the stated contracts"}
    if kind == "mir_entailment":
        from logos.apodeixis import replay
        s = _mir(problem)
        ok = (set(cert) == {"kind", "derivation"} and cert["kind"] == "mir_sequent"
              and replay(s, cert["derivation"]) is True)
        return {"accepted": ok, "scope": "original typed sequent, original assumptions"}
    if kind in ("polynomial_antidifference", "binomial_moment") and set(problem) != (
            {"kind", "index", "variables", "terms"} | ({"size"} if kind == "binomial_moment" else set())):
        return {"accepted": False, "reason": "unexpected polynomial contract field"}
    from .proof import verify_packet
    return verify_packet(problem, cert)


def verify(problem, certificate):
    """Replay the requested theorem, not its status or a searcher's confidence."""
    try:
        node = Obligation.parse(problem)
        if type(certificate) is not dict:
            raise ValueError("an explicit certificate is required")
        # Freeze and bound untrusted inputs, including depth, sizes and exact scalars.
        cert = json.loads(wire(certificate))
        verdict = _call_proof(node.data(), cert)
        accepted = verdict.get("accepted") is True
        if not accepted and node.kind == "polynomial_antidifference":
            from .library import refute_proposal
            from .proof import verify_counterexample
            try:
                witness = refute_proposal(node.data(), cert)
                if witness and verify_counterexample(node.data(), cert, witness):
                    verdict = dict(verdict, counterexample=witness, counterexample_scope="this candidate only")
            except (ValueError, TypeError, KeyError, ArithmeticError):
                pass
        return {**verdict, "accepted": accepted, "reason": verdict.get(
            "reason", "replayed against the original contract" if accepted else "replay rejected")}
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError, RecursionError) as exc:
        return {"accepted": False, "reason": str(exc)[:256]}


def _conclusion(kind, cert):
    if kind == "poset_order_count":
        return _conclusion("lattice_slice_count", cert["child"])
    if kind == "lattice_slice_count":
        return cert["lift"]["result"]
    if kind == "polynomial_antidifference":
        return {"kind": "polynomial_primitive", "terms": cert["primitive"]}
    if kind == "bipartite_common_neighborhood":
        return {k:cert[k] for k in ("lower", "upper", "target", "proves_target")}
    if kind == "restricted_linear_image":
        return {k: cert[k] for k in ("lower", "upper", "exact")}
    if kind in PACKING:
        return cert["result"]
    if kind == "all_of":
        return {"distinct_certified_children": len(cert["children"])}
    if kind == "mir_entailment":
        return {"entailed": True}
    return cert


def _exact_goal(problem, cert):
    if cert.get("kind") == EXPLORE_TAG:
        verdict = _call_proof(problem, cert)
        return verdict.get("accepted") is True and verdict.get("polarity") == "proof"
    if cert.get("kind") == "discovery51_receipt":
        verdict = _call_proof(problem, cert)
        return (verdict.get("accepted") is True and verdict.get("polarity") != "refutation"
                and verdict.get("finish") != "inconsistent_premises")
    if structural_packet(problem):
        return not disproves(cert)
    if problem["kind"] == "bipartite_common_neighborhood":
        return cert.get("proves_target") is True
    if problem["kind"] == "restricted_linear_image":
        return cert.get("exact") is True
    if problem["kind"] in PACKING:
        bounds = cert["result"]
        return bounds["lower"] == bounds["upper"]
    if problem["kind"] == "all_of":
        return all(_exact_goal(ch, cert["children"][Obligation.parse(ch).key])
                   for ch in _parts(problem))
    return True


def research(problem, *, budget=10000, library=None, ablate=(), evaluation=True, learn=False, cursor=None):
    """Search locally. Lower/upper bounds with a gap are partial, never solved.

    The work allowance counts instrumented candidate operations plus one for
    each controller action. Validating/marshalling inputs, replaying proofs and
    updating the bounded development library are not FLOPs or host tokens;
    end-to-end monotonic duration includes these. No exact token metric exists.
    """
    t0 = perf_counter_ns()
    if type(budget) is not int or not 0 <= budget <= MAX_BUDGET:
        raise ValueError("budget must be in [0, 1000000]")
    if type(evaluation) is not bool or type(learn) is not bool:
        raise ValueError("mode flags must be booleans")
    if learn and evaluation:
        raise PermissionError("held-out evaluation cannot learn")
    if type(ablate) not in (set, frozenset, tuple, list) or not set(ablate) <= MECHANISMS:
        raise ValueError("unknown ablation")
    if type(problem) is dict and problem.get("kind") in SCALE_KINDS:
        if "structural" in ablate:
            return {"status":"open", "work":0, "certificate":None, "reason":"structural route disabled"}
        from horizon.prism.structural import compile_proof
        return compile_proof(problem, budget, decompose="decomposition" not in ablate)
    if type(problem) is dict and problem.get("kind") in EXPLORE_KINDS:
        if "extensible_discovery" in ablate:
            return {"status": "open", "work": 0, "budget": budget, "reason": "exploration route ablated"}
        if problem["kind"] in laboratory.KINDS and "laboratory" not in ablate:
            return laboratory.research(problem, budget, ablate)
        from .explore_routes import solve as solve_exploration
        return solve_exploration(problem, budget, ablate=ablate)
    if type(problem) is dict and problem.get("kind") in DISCOVERY_KINDS:
        if problem["kind"] == "research_hypergraph" and "proof_hypergraph" in ablate:
            return {"status": "open", "work": 0, "budget": budget, "reason": "proof hypergraph ablated"}
        from .discovery51 import route
        return route(problem, budget, cursor=cursor, ablate=ablate)
    if structural_packet(problem):
        from .discovery51 import route, order_is_essential
        can_evolve = not set(ablate) & {"evolution", "theory", "structural", "synthesis"}
        if can_evolve and order_is_essential(problem):
            return route(problem, budget, ablate=ablate)
        old = research_structural(problem,budget=budget,ablate=ablate,library=library,learn=learn,evaluation=evaluation)
        target = problem.get("target")
        if (old.get("status") == "open" and can_evolve and type(target) is dict
                and target.get("type") == "termination" and old["work"] < budget):
            from .creative import _word_source
            try:
                _word_source(problem)
            except (ValueError, KeyError, IndexError, TypeError):
                return old
            evolved = route(problem, budget - old["work"], ablate=ablate)
            total = old["work"] + evolved["work"]
            if evolved["status"] in ("verified", "refuted"):
                return evolved | {"budget": budget, "work": total, "prior_work": old["work"]}
            return old | {"work": total, "evolution": evolved}
        return old
    enabled = MECHANISMS - set(ablate)
    graph = ObligationGraph()
    opened, mappings = set(), {}
    partial, events, admissions = {}, [], []
    spent = 0
    verification_ns = verification_calls = 0

    def check(p,c):
        nonlocal verification_ns, verification_calls
        start = perf_counter_ns()
        try:
            return verify(p,c)["accepted"]
        finally:
            verification_ns += perf_counter_ns()-start
            verification_calls += 1

    def add_goal(p):
        key = graph.intern(p)
        if key in opened:
            return key
        opened.add(key)
        if structural_packet(p):
            graph.add(key, "typed-capabilities", cost=2)
            return key
        kind = p["kind"]
        if kind in EXPLORE_KINDS and "extensible_discovery" in enabled:
            graph.add(key, "extensible-discovery", cost=2)
        elif kind in DISCOVERY_KINDS:
            if kind != "research_hypergraph" or "proof_hypergraph" in enabled:
                graph.add(key, "discovery-route", cost=2)
        elif kind == "all_of":
            deps = [add_goal(child) for child in _parts(p)]
            graph.add(key, "and-introduction", deps, 1)
        elif kind == "polynomial_antidifference":
            if "library" in enabled and library and library.get("rows"):
                graph.add(key, "instantiate-library", cost=1)
            if "synthesis" in enabled:
                graph.add(key, "synthesize", cost=3)
        elif kind == "binomial_moment" and "synthesis" in enabled:
            graph.add(key, "synthesize", cost=3)
        elif kind in PACKING | {"lattice_slice_count"} and "reformulation" in enabled:
            graph.add(key, "change-representation", cost=2)
        elif kind == "poset_order_count" and "reformulation" in enabled:
            graph.add(key, "order-fibers", cost=2)
        elif kind in ("restricted_linear_image", "bipartite_common_neighborhood"):
            graph.add(key, "polynomial-image-bound" if kind=="restricted_linear_image" else "dependent-random-choice", cost=3)
        elif kind == "mir_entailment":
            graph.add(key, "mir-deduce", cost=2)
            graph.add(key, "mir-reverse", cost=3)
        return key

    root = add_goal(problem)

    def charge(units):
        nonlocal spent
        if type(units) is not int or not 0 <= units <= budget-spent:
            raise RuntimeError("operator violated its logical work contract")
        spent += units

    while root not in graph.checked and spent < budget:
        r = graph.pop()
        if r is None:
            break
        p = graph.nodes[r.goal].data()
        before = spent
        charge(1)
        available = budget-spent
        action = r.rule
        event = {"obligation":r.goal, "action":action}
        cert = None
        try:
            if action == "typed-capabilities":
                result = research(p,budget=available,ablate=ablate,library=library,evaluation=evaluation)
                charge(result["work"])
                if result["status"]=="verified":cert=result["certificate"]
                else:event["reason"]=result.get("reason","structural subgoal not proved")
            elif action == "extensible-discovery":
                from .explore_routes import solve as solve_exploration
                result = solve_exploration(p, available, ablate=ablate)
                charge(result["work"])
                if result["status"] == "verified":
                    cert = result["certificate"]
            elif action == "discovery-route":
                from .discovery51 import route
                result = route(p, available, ablate=ablate)
                charge(result["work"])
                if result["status"] == "verified":
                    cert = result["certificate"]
                else:
                    event["reason"] = "no positive proof of discovery subgoal"
            elif action == "and-introduction":
                cert = {"kind": "conjunction", "children": {k:graph.checked[k] for k in r.needs}}
            elif action == "instantiate-library":
                from .library import reuse
                meter = {"work":0}
                hit = reuse(library, p, budget=available, meter=meter)
                charge(meter["work"])
                if hit is not None:
                    cert = {"kind":"polynomial_difference_identity", "variables":p["variables"],
                            "index":p["index"], "primitive":hit["terms"]}
                    event["library_steps"] = hit["derivation"]
            elif action == "synthesize":
                from .synthesis import synthesize
                result = synthesize(p, budget=available)
                charge(result["work"])
                cert = result.get("certificate")
                if result.get("trace"):
                    event["program_steps"] = result["trace"]
                if not cert:
                    event["reason"] = result.get("reason", "no candidate")
            elif action == "change-representation":
                from .reformulation import reformulate, verify_reformulation
                m = reformulate(p, budget=available)
                charge(m["work"])
                if p["kind"] == "lattice_slice_count":
                    if m.get("status") == "reformulated" and verify_reformulation(p, m):
                        ck = add_goal(m["target"])
                        mappings[r.goal] = m
                        graph.add(r.goal, "lift-sum", (ck,), cost=2)
                        event.update(status="reduced", prerequisite=ck,
                                     relation=m["relation"], target_relation=m["target_relation"])
                    else:
                        event["reason"] = m.get("reason", "map not verified")
                elif m.get("certificate"):
                    cert = m
                else:
                    event["reason"] = m.get("reason", "no reformulation")
            elif action == "order-fibers":
                from .reformulation import reduce_poset, verify_poset
                m = reduce_poset(p, budget=available)
                charge(m["work"])
                if m.get("status") == "reformulated" and verify_poset(p, m):
                    ck = add_goal(m["target"])
                    mappings[r.goal] = m
                    graph.add(r.goal, "lift-order", (ck,), cost=2)
                    event.update(status="reduced", prerequisite=ck, relation=m["relation"])
                else:
                    event["reason"] = m.get("reason", "no checked order-fiber factorization")
            elif action == "lift-order":
                cert = {"kind":"poset_derivation","reformulation":mappings[r.goal],
                        "child":graph.checked[r.needs[0]]}
            elif action == "lift-sum":
                from .reformulation import lift_reformulation
                m, child = mappings[r.goal], graph.checked[r.needs[0]]
                lift = lift_reformulation(p, m, child["primitive"])
                if lift.get("certificate"):
                    cert = {"kind":"slice_derivation", "reformulation":m, "child":child, "lift":lift}
            elif action in ("polynomial-image-bound", "dependent-random-choice"):
                from .specialization import solve_specialized
                result = solve_specialized(p, budget=available)
                charge(result["work"])
                cert = result.get("certificate")
                if not cert:
                    event["reason"] = result.get("reason", "no candidate")
            elif action in ("mir-deduce", "mir-reverse"):
                from logos.dialektike import derive
                old = derive(_mir(p), available, action == "mir-reverse")
                charge(old["spent"])
                if old["root"]:
                    cert = {"kind":"mir_sequent","derivation":{k:old[k] for k in ("root","nodes")}}
            if cert is not None:
                # Strict bounds certify information but not an exact optimum.
                if not _exact_goal(p, cert):
                    if check(p, cert):
                        partial[r.goal] = cert
                        event["status"] = "verified_bounds"
                    else:
                        graph.reject(r, "bounds rejected")
                elif graph.submit(r, cert, check):
                    event["status"] = "verified"
                    if p.get("kind") == "polynomial_antidifference":
                        admissions.append((p, graph.checked[r.goal]))
                else:
                    event["status"] = "rejected"
            if cert is None and event.get("status") != "reduced":
                graph.reject(r, event.get("reason","no candidate"))
            event.setdefault("status", "open")
        except (ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
            graph.reject(r, str(exc))
            event.update(status="open", reason=str(exc)[:256])
        event["work"] = spent-before
        events.append(event)

    state = "verified" if root in graph.checked else "partial" if root in partial else "open"
    cert = graph.checked.get(root) or partial.get(root)
    report = {"engine":"FORGE 1.0", "status":state, "problem_key":root, "certificate":cert,
              "result":_conclusion(problem["kind"],cert) if cert is not None else None,
              "trace":events, "work":spent, "budget":budget, "token_usage":None,
              "counts":{"goals":len(graph.nodes),"routes":len(graph.routes),"verified":len(graph.checked)},
              "limits":{"partial_not_impossible":True,"tokens_measured":False}}
    if state == "open":
        report["reason"] = ("budget exhausted" if spent == budget else
                            "no verified route in the enabled fragments")
        # Each remaining prerequisite and each failure is diagnostic, not a counterexample.
        report["open_obligations"] = sorted(k for k in graph.nodes if k not in graph.checked)
    if learn and "library" in enabled:
        from .library import learn as admit, empty
        nxt = library if library is not None else empty()
        for g, c in admissions:
            nxt = admit(nxt, g, c, evaluation=False)
        report["library"] = nxt
    report["verification_calls"] = verification_calls
    report["outer_replay_ns"] = verification_ns
    report["elapsed_ns"] = perf_counter_ns()-t0
    return report

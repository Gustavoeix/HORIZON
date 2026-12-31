"""The same checked mathematical objects can be used locally or in a host session.

Packets ask for mathematical constructions, not arbitrary code execution.
All proof receipts are bound to the full input and replayed before admission.
"""
from .ir import digest

# A checked route supplies a constructor and a replay, not authority to
# accept its own status. All extension imports are lazy.
_EXTENSION_ROUTES = {
    "additive_density": ("correspondence", "discover", "verify"),
    "metasynthesis": ("metasynthesis", "discover", "verify"),
    "motif_count_identity": ("motif","discover","verify"),
    "uniform_reachability": ("reachability","discover","verify"),
    "avoidance_density": ("density","discover","verify"),
    "global_polynomial_sign": ("signs","discover","verify"),
    "infinite_avoidance": ("infinite","discover","verify"),
    "selector_family": ("selector_family","discover","verify"),
    "first_order_consequence": ("first_order","discover","verify"),
    "structure_sentence": ("concepts","discover","verify"),
    "graph_density_bound": ("folding", "discover", "verify"),
    "relational_consequence": ("relational", "discover", "verify"),
    "quadratic_sharp": ("quadratic", "discover_bound", "verify_bound"),
    "quadratic_nonnegative": ("quadratic", "discover", "verify"),
    "polynomial_first_integrals": ("invariants53", "discover", "verify"),
    "polynomial_observation_model": ("semiconjugacy53", "discover", "verify"),
    "finite_term_synthesis": ("terms53", "solve", "verify"),
    "finite_term_equivalence": ("terms53", "solve", "verify"),
    "polynomial_projected_separation": ("projected53", "discover", "verify"),
    "relational_view_invention": ("ideas54", "discover", "verify"),
    "discovery_return_bridge": ("compose54", "discover", "verify"),
    "recurrence_shortcut": ("recurrence55", "discover", "verify"),
    "minimum_horn_proof": ("optproof55", "discover", "verify"),
    "proof_macro_synthesis": ("macros55", "discover", "verify"),
    "proof_macro_application": ("macros55", "discover", "verify"),
    "network_boundary_shortcut": ("reduce55", "discover", "verify"),
    "polynomial_path_sum": ("potential", "discover", "verify"),
    "polynomial_orbit": ("orbit", "discover", "verify"),
    "equational_shortcut": ("equational56", "discover", "verify"),
    "finite_operator_synthesis": ("operator56", "discover", "verify"),
    "reasoning_bottleneck": ("bottleneck56", "discover", "verify"),
    "finite_operator_transport": ("transfer56", "discover", "verify"),
    "finite_operator_macro_synthesis": ("rebind56", "discover", "verify"),
    "finite_operator_reinterpretation": ("rebind56", "discover_reinterpretation", "verify_reinterpretation"),
    "adaptive_insight_selection": ("select56", "discover", "verify"),
}


def _orbit(problem):
    return problem["kind"] == "polynomial_orbit" or (
        problem["kind"] == "polynomial_path_sum" and "initial" in problem)


def _extension(problem):
    kind = "polynomial_orbit" if _orbit(problem) else problem["kind"]
    from importlib import import_module
    mod, constructor, replay = _EXTENSION_ROUTES[kind]
    package = import_module("." + mod, __package__)
    return getattr(package, constructor), getattr(package, replay)


KINDS = frozenset({"linear_recurrence", "action_recurrence", "observable_quotient",
                   "observable_comparison", "guarded_polynomial_descent", "universal_path_identity",
                   "word_procedure_transport", "guarded_polynomial_duration", "universal_path_inclusion"}) | frozenset(_EXTENSION_ROUTES)
TAG = "forge_extensible_discovery/1"

_ARGS = {
    "linear_recurrence": {"matrix", "seed"},
    "action_recurrence": {"actions", "seed", "observation"},
    "observable_quotient": {"matrix", "initial", "observables"},
    "observable_comparison": {"left", "right"},
    "universal_path_identity": {"space", "left", "right"},
    "universal_path_inclusion": {"space", "left", "right"},
    "word_procedure_transport": {"actions", "seed", "observation", "program"},
}


def _args(p):
    kind = p["kind"]
    if kind in _EXTENSION_ROUTES or kind in {"guarded_polynomial_descent", "guarded_polynomial_duration"}:
        return {}
    fields = _ARGS[kind]
    if set(p) - {"kind"} != fields:
        raise ValueError("use the original closed discovery contract")
    return {k: p[k] for k in fields}


def verify(problem, certificate, *, replay_budget=None):
    try:
        if (set(certificate) != {"kind", "problem", "receipt"} or certificate["kind"] != TAG
                or certificate["problem"] != digest(problem)):
            return {"accepted": False, "reason": "original discovery claim differs"}
        c = certificate["receipt"]
        if type(c) is dict and "derivation" in c and certificate["receipt"].get("method") == "laboratory/1":
            from .laboratory import check
            if set(c) != {"method", "derivation"}:
                raise ValueError("unexpected laboratory receipt fields")
            return check(problem,c["derivation"])
        fields = _args(problem)
        kind = problem["kind"]
        polarity = "proof"
        if kind in _EXTENSION_ROUTES:
            _, replay = _extension(problem)
            if _orbit(problem) and replay_budget is not None:
                outcome = replay(problem, c, budget=replay_budget)
            else:
                outcome = replay(problem, c)
            if kind in ("structure_sentence", "first_order_consequence") and type(outcome) is dict:
                from .relevance import assess
                audit = assess(problem)
                if audit and (kind == "structure_sentence" or "control" in audit):
                    outcome = dict(outcome, relevance=audit)
            if type(outcome) is dict:
                if outcome.get("accepted") is True and outcome.get("polarity") in {"proof","refutation"}:
                    return outcome
                return {"accepted": False, "scope": kind, "work":outcome.get("work",0),
                        "reason": outcome.get("reason", "untyped replay outcome")}
            safe = outcome
        elif kind == "universal_path_inclusion":
            from .objects52 import compile_objects, check_path_inclusion
            return check_path_inclusion(compile_objects(fields["space"]), fields["left"], fields["right"], c)
        elif kind == "universal_path_identity":
            from .objects52 import compile_objects, verify_path_identity
            safe = verify_path_identity(compile_objects(fields["space"]), fields["left"], fields["right"], c)
        elif kind == "word_procedure_transport":
            from .invent52 import verify_transport
            safe = verify_transport(**fields, certificate=c)
            if safe is True and c.get("kind") == "word_transfer.counterexample.v1":
                polarity = "refutation"
        elif kind in {"guarded_polynomial_descent", "guarded_polynomial_duration"}:
            from .evolution52 import verify
            safe = verify(problem, c)
        elif kind == "observable_quotient":
            from .transport52 import verify_transport
            safe = verify_transport(**fields, certificate=c)
        elif kind == "observable_comparison":
            from .transport52 import verify_equal
            safe = verify_equal(**fields, certificate=c)
            if safe is True and c.get("conclusion") == "separated":
                polarity = "refutation"
        elif kind == "action_recurrence":
            from .invent52 import verify_actions
            safe = verify_actions(**fields, cert=c)
        else:
            from .invent52 import verify
            safe = verify(**fields, cert=c)
        return {"accepted": safe is True, "scope": kind, "polarity": polarity} if safe is True else {"accepted":False, "scope":kind}
    except (ValueError, TypeError, ArithmeticError, KeyError, IndexError, RecursionError) as exc:
        return {"accepted": False, "reason": str(exc)[:180]}


def solve(problem, budget, *, ablate=()):
    fields = _args(problem)
    kind = problem["kind"]
    if kind in _EXTENSION_ROUTES:
        construct, _ = _extension(problem)
        options = {"adaptive": "structural" not in ablate} if _orbit(problem) else {}
        if kind == "metasynthesis":
            options["synthesize"] = "synthesis" not in ablate
        raw = construct(problem, budget=budget, **options)
    elif kind in {"universal_path_identity", "universal_path_inclusion"}:
        from .objects52 import compile_objects, prove_path_identity, path_inclusion
        try:
            space = compile_objects(fields["space"], budget=budget)
        except (ValueError, ArithmeticError, TypeError, KeyError, IndexError) as exc:
            return {"status":"open", "certificate":None, "work":budget, "reason":str(exc)[:180]}
        prove = prove_path_identity if kind == "universal_path_identity" else path_inclusion
        raw = prove(space, fields["left"], fields["right"], budget=budget-space.compile_work)
        raw = raw | {"work": raw["work"] + space.compile_work}
    elif kind == "word_procedure_transport":
        from .invent52 import transport_program
        raw = transport_program(**fields, budget=budget)
    elif kind in {"guarded_polynomial_descent", "guarded_polynomial_duration"}:
        from .evolution52 import discover
        raw = discover(problem, budget=budget, ablate=tuple(sorted(set(ablate) & {"nonlinear", "recombination", "cegis"})))
    elif kind == "observable_quotient":
        from .transport52 import discover_transport
        raw = discover_transport(**fields, budget=budget)
    elif kind == "observable_comparison":
        from .transport52 import transfer_equal
        raw = transfer_equal(**fields, budget=budget)
    elif kind == "action_recurrence":
        from .invent52 import discover_actions
        raw = discover_actions(**fields, budget=budget)
    else:
        from .invent52 import discover
        raw = discover(**fields, budget=budget)
    spent = raw.get("work")
    if type(spent) is not int or not 0 <= spent <= budget:
        raise RuntimeError("discovery work contract violated")
    cert = raw.get("certificate")
    receipt = {"kind": TAG, "problem": digest(problem), "receipt": cert}
    verdict = verify(problem, receipt, replay_budget=budget-spent) if cert is not None else {"accepted": False}
    if _orbit(problem) and cert is not None:
        replay_work = verdict.get("work", 0)
        if type(replay_work) is not int or not 0 <= replay_work <= budget-spent:
            raise RuntimeError("orbit replay exceeded its grant")
        spent += replay_work
        if verdict["accepted"] is not True:
            raw["reason"] = verdict.get("reason", "orbit replay rejected")
    checked = verdict["accepted"] is True
    return raw | {"status": ("refuted" if verdict["polarity"] == "refutation" else "verified") if checked else "open", "budget": budget, "work": spent,
                  "certificate": receipt if checked else None, "replay": verdict,
                  "engine": "FORGE 1.1"}

"""One checked delivery path for MRA, integrated with the native FORGE kernel."""
from __future__ import annotations

from time import perf_counter_ns

from .ir import digest, wire
from .engine import SCALE_KINDS

KINDS = SCALE_KINDS | frozenset({"uniform_reachability", "avoidance_density", "global_polynomial_sign", "infinite_avoidance", "selector_family", "first_order_consequence", "structure_sentence", "graph_density_bound", "relational_consequence", "quadratic_sharp", "quadratic_nonnegative", "recurrence_shortcut", "minimum_horn_proof", "proof_macro_synthesis",
                   "network_boundary_shortcut", "proof_macro_application",
                   "polynomial_path_sum", "polynomial_orbit", "equational_shortcut", "finite_operator_synthesis", "reasoning_bottleneck",
                   "finite_operator_transport", "adaptive_insight_selection",
                   "finite_operator_macro_synthesis", "finite_operator_reinterpretation"})


def _int_fields(d, keys):
    return {k: d[k] for k in keys if type(d.get(k)) is int and d[k] >= 0}


def _fits(value, limit):
    try:
        return len(wire(value).encode("ascii")) <= limit
    except (ValueError, TypeError, ArithmeticError, RecursionError):
        return False


def summarize(problem, certificate, verdict):
    """Canonical guidance derived only from a replayed certificate."""
    kind = problem["kind"]
    c = certificate["receipt"]
    if type(c) is dict and c.get("method") == "laboratory/1":
        proof = c["derivation"]
        insight = dict(decision=proof.get("rule",kind),scope=verdict["scope"])
        for key in ("counterexample","density","upper","theory"):
            if key in verdict and _fits(verdict[key],1200):
                insight[key] = verdict[key]
        if _fits(proof,1200):
            insight["witness"] = proof
        return insight
    if kind == "polynomial_orbit":
        insight = {"scope":verdict["scope"]}
        if "counterexample" in c:
            actions = sorted(problem["maps"])
            insight.update(decision="refutation", path=[actions[i] for i in c["counterexample"]])
            if not _fits(insight, 2500):
                insight.pop("path")
                insight["path_length"] = len(c["counterexample"])
        else:
            insight.update(decision="unreachable" if "exclude" in problem else "orbit_identity",
                           equations=len(c["equations"]))
            if _fits(c["equations"], 1400):
                insight["inductive_equations"] = c["equations"]
        return insight
    if kind in SCALE_KINDS:
        insight = dict(decision=kind, scope="verified against the supplied finite contract")
        if _fits(c,1200):
            insight["witness"] = c
        return insight
    if kind == "uniform_reachability":
        return dict(decision=c["kind"], scope=verdict["scope"], **{
            k: c[k] for k in ("macros", "trap", "runs", "modulus") if k in c})
    if kind == "avoidance_density":
        return dict(decision="exact_density",density=c["density"],period=c["period"])
    if kind == "global_polynomial_sign":
        return dict(decision="global_sign",domain=problem["domain"],normal=c["normal"],negative=c.get("negative"))
    if kind == "infinite_avoidance":
        return dict(decision="infinite_avoidance",period=c.get("period"),longest_safe_length=c.get("height"))
    if kind == "selector_family":
        return {"decision":"affine_selector_family","minimum_k":c["cost"],"polynomial":c["polynomial"]}
    if kind == "first_order_consequence":
        if "steps" in c:
            return {"decision":"composed_first_order_proof","lemmas":len(c["steps"])-1}
        if "countermodel" in c:
            return {"decision":"countermodel","order":c["countermodel"]["order"]}
        return {"decision":"first_order_proof","depth":c["depth"],"steps":len(c["trace"])}
    if kind == "structure_sentence":
        return {"decision":"finite_sentence","truth":c["truth"],
                "factor_orders":[len(set(v)) for v in c.get("coordinates") or []]}
    if kind == "graph_density_bound":
        if "bags" in c:
            return dict(decision="tree_gluing", theory=verdict["theory"])
        if "parts" in c:
            return {"decision":"sidorenko_by_components","components":len(c["parts"]),
                    "edge_exponent":len(problem["edges"])}
        return {"decision":"sidorenko_via_folds","folds":len(c["folds"]),
                "edge_exponent":len(problem["edges"])}
    if kind == "relational_consequence":
        if "chain" in c:
            return {"decision":"composed_universal_proof","lemmas":len(c["chain"])}
        if "model" in c:
            return {"decision":"countermodel","order":len(set(c["model"]["values"]))}
        return {"decision":"universal_implication","inferences":len(c["trace"]),
                "splits":sum(type(i) is list or i<0 for i in c["trace"])}
    if kind == "quadratic_sharp":
        return {"decision":"sharp_directional_bound", "coefficient":c["coefficient"],
                "contact":c["contact"]}
    if kind == "quadratic_nonnegative":
        if "counterexample" in c:
            return {"decision":"refutation", "vector":c["counterexample"]}
        return {"decision":"weighted_squares","steps":len(c["squares"]),
                "minimum":len(c["pivots"]) == len(c["squares"])}
    if verdict.get("polarity") == "refutation":
        if kind == "polynomial_path_sum":
            return {"decision": "refutation", "scope": verdict.get("scope", "polynomial potential under the declared degree bound"), "weights": len(c["obstruction"])}
        insight = {"decision":"refutation","scope":"the declared claim, not another conjecture"}
        for k in ("index","actual","claimed","closed","model"):
            if k in c and _fits(c[k], 500):
                insight[k] = c[k]
        return insight
    if kind == "recurrence_shortcut":
        if c["mode"] == "projection":
            from fractions import Fraction
            from .recurrence55 import shorthand
            q = tuple(Fraction(a) for a in c["filter"])
            insight = {"decision":"substitute_checked_observable",
                       "substitution":"b[n] = "+shorthand(q),
                       "follows":"b[n+1] = "+c["root"]+"*b[n]",
                       "initial":c["b0"],
                       "bridge":"The target has the same projected sequence; the monic filter and first %d source initial values uniquely lift it." % (len(q)-1),
                       "valid_indices":"all integers n >= 0"}
        else:
            insight = {"decision":"direct_recurrence",
                       "bridge":"Exact recurrence and initial values imply equality by uniqueness.",
                       "valid_indices":"all integers n >= 0"}
    elif kind == "minimum_horn_proof":
        insight = {"decision":"use_verified_proof_subgraph",
                   "scope":"conditional on the supplied hypotheses and rules",
                   **_int_fields(c, ("lower_bound","cost"))}
        if _fits(c.get("steps"), 450):
            insight["steps"] = c.get("steps")
    elif kind in ("proof_macro_synthesis", "proof_macro_application"):
        insight = {"decision":"invoke_with_checked_premises",
                   "scope":"only under the original typed rule schemas",
                   "checked_tapes":len(c.get("tapes", []))}
        if kind == "proof_macro_application":
            insight["action"] = "Reused on the new original rule set; all expanded premises were rechecked."
            for k in ("conditional_on","conclusion","primitive_steps_replayed"):
                if k in verdict and _fits(verdict[k],350):
                    insight[k] = verdict[k]
        if _fits(c.get("operator"), 1400):
            insight["operator"] = c["operator"]
    elif kind == "polynomial_path_sum":
        insight = {"decision": "sum_by_endpoints", "identity": "P(end) - P(start)",
                   "terms": len(c["potential"]), "scope": verdict.get("scope", "polynomial potential under the declared degree bound")}
        if "initial" in problem:
            insight.update(initial=problem["initial"], equations=len(c["equations"]))
        if _fits(c["potential"], 1400):
            insight["potential"] = c["potential"]
    elif kind == "equational_shortcut":
        steps = c.get("steps",[])
        insight = {"decision":"use_checked_equational_shortcut",
                   "scope":"only under the declared sorted laws",
                   "rewrite_steps":len(steps)}
        path = [{k: step[k] for k in ("law","direction","path") if k in step}
                for step in steps if type(step) is dict]
        if _fits(path, 1200):
            insight["checked_rewrites"] = path
    elif kind == "finite_operator_synthesis":
        insight = {"decision":"invoke_synthesized_operator",
                   "scope":"exact output on every input tuple of the declared finite carriers"}
        for k in ("program","expression","nodes","root","operator","cost"):
            if k in c and _fits(c[k], 750):
                insight[k] = c[k]
    elif kind == "finite_operator_macro_synthesis":
        insight = {"decision":"reuse_checked_temporary_grammar",
                   "scope":"the expanded new operator was checked on every input over the original primitives",
                   "symbol":problem["symbol"]}
        program = c["target_certificate"].get("program")
        if _fits(program,1200):
            insight["program"] = program
    elif kind == "finite_operator_reinterpretation":
        insight = {"decision":"reuse_same_program_under_checked_new_semantics",
                   "scope":"all input tuples of the new finite structure, not an isomorphism claim"}
        prog=c["target_certificate"].get("program")
        if _fits(prog,1200):
            insight["program"] = prog
    elif kind == "finite_operator_transport":
        insight = {"decision":"reuse_operator_after_checked_reinterpretation",
                   "scope":"the declared finite carriers, primitive operations and transported target"}
        for k in ("sorts","operations","elements","target_certificate"):
            if k in c and _fits(c[k],600):
                insight[k] = c[k]
    elif kind == "adaptive_insight_selection":
        insight = {"decision":"join_replayed_subresults_at_the_declared_gap",
                   "scope":"only the supplied Horn rules and exact gap interpretations"}
        insight["goal"] = problem["frontier"]["goal"]
        insight["discharged"] = sorted(c["positive"])
        insight["horn_steps"] = len(c["steps"])
        if verdict.get("lead") is not None and _fits(verdict["lead"],1300):
            insight["lead"] = verdict["lead"]
    elif kind == "reasoning_bottleneck":
        insight = {"decision":"inspect_declared_proof_bottleneck",
                   "scope":"conditional diagnostic in the supplied proof graph; not a proof that any proposed gap holds"}
        report = verdict.get("diagnosis",{})
        for k in ("state","mandatory","repairs","cuts"):
            v = report.get(k)
            if v is not None and _fits(v,600):
                insight[k] = v
    else:
        insight = {"decision":"work_on_terminal_model",
                   "scope":"same Dirichlet response and minimum energy for every boundary assignment",
                   "effective_edge_count":len(c["reduced_edges"])}
        if _fits(c["reduced_edges"], 1200):
            insight["effective_edges"] = c["reduced_edges"]
    if not _fits(insight, 2700):
        return {"decision":insight["decision"],
                "detail":"Fetch the verified certificate for the full mathematical expression."}
    return insight


def compute(problem, *, budget=10000):
    from . import engine
    from .explore_routes import _orbit
    if type(problem) is not dict or type(problem.get("kind")) is not str or problem["kind"] not in KINDS:
        return {"status":"open","certificate":None,"work":0,
                "reason":"No MRA route for this contract. Choose another typed tool or leave the question open.",
                "host_calls":0,"host_tokens":None}
    start=perf_counter_ns()
    result = engine.research(problem, budget=budget, evaluation=True)
    certificate = result.get("certificate")
    if certificate is None and (problem["kind"] in SCALE_KINDS or _orbit(problem)):
        return {**result,"host_calls":0,"host_tokens":0}
    if certificate is None:
        return {"status":"open","certificate":None,"work":result.get("work",0),"problem":digest(problem),
                "limits":_int_fields(result, ("lower_bound","upper_bound","cost")),
                "reason":result.get("reason","No verified shortcut under the granted budget."),
                "host_calls":0,"host_tokens":None}
    # The native extension engine has already independently replayed this
    # exact output within this request. Do not pay for identical proof
    # replay again merely to render a host card.
    verdict = result.get("replay")
    if not isinstance(verdict, dict) or verdict.get("accepted") is not True:
        raise RuntimeError("cannot deliver an uncertified MRA result")
    return {"status":result["status"],"work":result["work"],"problem":digest(problem),
            "insight":summarize(problem,certificate,verdict),"certificate":certificate,
            **({"relevance":verdict["relevance"]} if "relevance" in verdict else {}),
            "scope":verdict.get("scope",problem["kind"]),
            "polarity":verdict.get("polarity"),
            "accounting":{"native_search_allowance":budget,
                          "constructor_units":result["work"],
                          "public_boundary_replay_units":verdict.get("work"),
                          "local_elapsed_ns":perf_counter_ns()-start,
                          **({"structural":result["accounting"]} if "accounting" in result and problem["kind"] in SCALE_KINDS else {}),
                          **({"routes":result["routes"]} if "routes" in result else {}),
                          "unit_scope":("orbit work includes boundary replay; elapsed time is separate"
                                        if _orbit(problem) else
                                        "constructor accounting varies by native route; boundary replay and wall time are separate")},
            "host_calls":0,"host_tokens":result.get("host_tokens")}

"""One checked delivery path for MRA, integrated with the native FORGE kernel."""
from __future__ import annotations

from time import perf_counter_ns

from .ir import digest, wire

KINDS = frozenset({"recurrence_shortcut", "minimum_horn_proof", "proof_macro_synthesis",
                   "network_boundary_shortcut", "proof_macro_application"})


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
    if verdict.get("polarity") == "refutation":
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
    if type(problem) is not dict or type(problem.get("kind")) is not str or problem["kind"] not in KINDS:
        return {"status":"open","certificate":None,"work":0,
                "reason":"No MRA route for this contract. Choose another typed tool or leave the question open.",
                "host_calls":0,"host_tokens":None}
    start=perf_counter_ns()
    result = engine.research(problem, budget=budget, evaluation=True)
    certificate = result.get("certificate")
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
            "scope":verdict.get("scope",problem["kind"]),
            "polarity":verdict.get("polarity"),
            "accounting":{"native_search_allowance":budget,
                          "constructor_units":result["work"],
                          "public_boundary_replay_units":verdict.get("work"),
                          "local_elapsed_ns":perf_counter_ns()-start,
                          "unit_scope":"constructor accounting varies by native route; boundary replay and wall time are separate"},
            "host_calls":0,"host_tokens":None}

"""Discover a conserved obstruction *after* changing representation.

If g∘F_a = G_a∘g for every generator, then the same identity holds
for all words by induction. If I∘G_a=I, unequal values at g(s), g(t)
rule out reaching t from s in the original nonlinear source system.
This is a sufficient obstruction, never a decision to reach t.
"""
from fractions import Fraction
from math import prod
import re
from .ir import digest, wire

KIND = "polynomial_projected_separation"
TAG = "projected-polynomial-separation/v1"
EXPECTED = {"kind", "variables", "maps", "observables", "degree", "max_features",
            "invariant_degree", "separate"}
FAIL = (ValueError, TypeError, IndexError, KeyError, ArithmeticError, RecursionError)


def _require(b, message):
    if not b:
        raise ValueError(message)


def _q(v):
    _require(type(v) is int or (type(v) is str and len(v) <= 1200 and
             re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", v)), "not an exact rational")
    z = Fraction(v)
    _require(max(z.numerator.bit_length(), z.denominator.bit_length()) <= 2048,
             "rational coefficient exceeds limit")
    return z


def _points(problem):
    wire(problem)
    _require(type(problem) is dict and set(problem) == EXPECTED and problem["kind"] == KIND,
             "invalid projected separation contract")
    _require(type(problem["separate"]) is dict and set(problem["separate"]) == {"initial","target"},
             "expected original initial and target points")
    _require(type(problem["invariant_degree"]) is int and 1 <= problem["invariant_degree"] <= 4,
             "invariant degree must be 1..4")
    n = len(problem["variables"])
    out = []
    for k in ("initial", "target"):
        p = problem["separate"][k]
        _require(type(p) is list and len(p) == n <= 4, "point dimension mismatch")
        out.append([_q(x) for x in p])
    return out


def _projection_packet(p):
    return {k: v for k, v in p.items() if k not in {"kind","invariant_degree","separate"}} | {
        "kind": "polynomial_observation_model"}


def _eval(f, p):
    v = Fraction(0)
    for coeff, exponents in f:
        _require(len(exponents) == len(p) and all(type(e) is int and 0 <= e <= 12 for e in exponents),
                 "invalid projected exponent")
        v += _q(coeff) * prod(x**s for x, s in zip(p, exponents))
        _require(max(v.numerator.bit_length(), v.denominator.bit_length()) <= 2048,
                 "projected value exceeds limit")
    return str(v)


def _reduced_packet(problem, representation, endpoints, budget=None):
    features, actions = representation["features"], representation["updates"]
    _require(type(features) is list and 1 <= len(features) <= 4, "invariant kernel supports at most 4 features")
    cost = sum(1+sum(1+sum(e) for _,e in f) for f in features) * 2
    if budget is not None:
        _require(cost <= budget, "endpoint substitution exceeds budget")
    a, b = [[_eval(f, p) for f in features] for p in endpoints]
    return {"kind": "polynomial_first_integrals", "variables": [f"u{i}" for i in range(len(features))],
            "maps": actions, "degree": problem["invariant_degree"],
            "separate": {"initial": a, "target": b}}, cost


def verify(problem, certificate):
    from . import invariants53, semiconjugacy53
    try:
        points = _points(problem)
        _require(type(certificate) is dict and set(certificate) == {"kind","source","model","obstruction"}
                 and certificate["kind"] == TAG and certificate["source"] == digest(problem),
                 "projected obstruction belongs to a different problem")
        q = _projection_packet(problem)
        model = certificate["model"]
        _require(semiconjugacy53.verify(q, model) is True, "projection did not replay")
        reduced, _ = _reduced_packet(problem, model, points)
        child = certificate["obstruction"]
        return type(child) is dict and child.get("claim") == "unreachable" and invariants53.verify(reduced, child) is True
    except FAIL:
        return False


def discover(problem, *, budget=100000):
    from . import invariants53, semiconjugacy53
    cost = 0
    try:
        _require(type(budget) is int and 0 <= budget <= 100000, "invalid budget")
        points = _points(problem)
        q = _projection_packet(problem)
        model = semiconjugacy53.discover(q, budget=budget)
        cost = model["work"]
        _require(0 <= cost <= budget and model.get("status") == "verified",
                 model.get("reason", "no closed observation model"))
        reduced, n = _reduced_packet(problem, model["certificate"], points, budget-cost)
        cost += n
        res = invariants53.discover(reduced, budget=budget-cost)
        cost += res["work"]
        _require(0 <= cost <= budget and res.get("status") == "verified",
                 res.get("reason", "no polynomial obstruction in the generated representation"))
        c = {"kind":TAG, "source":digest(problem), "model":model["certificate"],
             "obstruction":res["certificate"]}
        _require(verify(problem, c), "composed original-claim replay rejected")
        return {"status":"verified","work":cost,"certificate":c,"projection":reduced["separate"],
                "result":{"claim":"target_unreachable", "invariants_in_model":res["certificate"]["invariants"],
                          "logic":"checked all-word projection followed by invariant separation"}}
    except FAIL as e:
        return {"status":"open","work":cost,"certificate":None,"reason":str(e)[:180]}

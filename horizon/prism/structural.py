"""Compile bounded, typed obligations to original-domain certificates."""

import json
import re
from dataclasses import replace
from fractions import Fraction
from time import monotonic_ns

from frontier.forge.engine import SCALE_KINDS as KINDS
from frontier.forge.ir import digest, wire
from frontier.forge.optproof55 import _ids, _parse


def guard(ok):
    if not ok:
        raise ValueError("invalid structural contract or witness")


def parse(p):
    kind = p["kind"]
    if kind == "finite_guidance":
        guard(set(p) == {"kind", "legal", "prices", "tests"})
        guard(all(type(p[k]) is dict for k in ("legal", "prices", "tests")))
        guard(0 < len(p["legal"]) <= 12 and len(p["tests"]) <= 12)
        for w in p["prices"].values():
            guard(type(w) is int and w >= 0)
        for options in p["legal"].values():
            guard(
                type(options) is list and options and set(options) <= p["prices"].keys()
            )
        for cost, obs in p["tests"].values():
            guard(
                type(cost) is int
                and cost >= 0
                and type(obs) is dict
                and obs.keys() == p["legal"].keys()
            )
            guard(all(type(x) is str for x in obs.values()))
        return
    if kind == "nuisance_completion":
        guard(set(p) == {"kind", "candidate", "measurements", "nuisance", "target"})
        n, m = len(p["candidate"]), len(p["target"])
        guard(0 < m <= n <= 16 and len(p["measurements"]) == len(p["nuisance"]) == m)
        for row in [p["candidate"], p["target"]] + p["measurements"] + p["nuisance"]:
            guard(
                type(row) is list
                and all(type(x) is int and abs(x) <= 10**6 for x in row)
            )
        guard(all(len(row) == n for row in p["measurements"] + p["nuisance"]))
        return
    if kind == "shared_horn_proof":
        guard(
            set(p) - {"proposal"}
            == {"kind", "hypotheses", "goals", "rules", "max_cost"}
        )
        if "proposal" in p:
            _ids(p["proposal"])
        goals = _ids(p["goals"])
        guard(goals and type(p["max_cost"]) is int and p["max_cost"] >= 0)
        hs, _, rules, _ = _parse(
            {
                "kind": "minimum_horn_proof",
                "goal": goals[0],
                "hypotheses": p["hypotheses"],
                "rules": p["rules"],
            }
        )
        return hs, goals, rules
    signed = kind == "signed_assignment"
    guard(
        kind in KINDS
        and set(p)
        == (
            {"kind", "vertices", "edges"}
            if signed
            else {"kind", "vertices", "edges", "paths"}
        )
    )
    vertices = set(_ids(p["vertices"]))
    edges = p["edges"]
    guard(vertices and type(edges) is list and len(edges) <= 1024)
    for e in edges:
        guard(type(e) is list and len(e) == 3)
        u, v, w = e
        guard(
            u in vertices
            and v in vertices
            and type(w) is int
            and (abs(w) == 1 if signed else abs(w) <= 10**12)
        )
    if not signed:
        guard(type(p["paths"]) is list and 0 < len(p["paths"]) <= 128)
        for path in p["paths"]:
            guard(type(path) is list and 0 < len(path) <= 256)
            guard(all(type(i) is int and 0 <= i < len(edges) for i in path))
    return vertices, edges


def check(p, c):
    """No SCALE import, trust in solver metadata, or search during replay."""
    guard(
        set(c) == {"kind", "problem", "receipt"}
        and c["kind"] == "structural_witness"
        and c["problem"] == digest(p)
    )
    r = c["receipt"]
    if p["kind"] == "nuisance_completion":
        parse(p)
        from sympy import Matrix

        guard(type(r) is list and len(r) == len(p["candidate"]))
        guard(
            all(
                type(x) is str
                and len(x) <= 512
                and re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", x)
                for x in r
            )
        )
        x = Matrix(list(map(Fraction, r)))
        L, N = Matrix(p["measurements"]), Matrix(p["nuisance"]).T
        guard(L * x == Matrix(p["target"]) and (L * N).det() != 0)
        guard(N.row_join(x - Matrix(p["candidate"])).rank() == N.cols)
    elif p["kind"] == "finite_guidance":
        parse(p)
        guard(type(r) is dict and set(r) == {"worst", "tree", "prices"})
        prices = {}

        def walk(node, cell, spent):
            guard(type(node) is dict)
            if set(node) == {"deliver"}:
                j = node["deliver"]
                guard(all(j in p["legal"][w] for w in cell))
                prices[j] = max(prices.get(j, 0), spent + p["prices"][j])
                return
            guard(set(node) == {"test", "branches"} and type(node["branches"]) is dict)
            cost, obs = p["tests"][node["test"]]
            groups = {}
            for w in cell:
                groups.setdefault(obs[w], []).append(w)
            guard(len(groups) > 1 and groups.keys() == node["branches"].keys())
            for v, worlds in groups.items():
                walk(node["branches"][v], worlds, spent + cost)

        walk(r["tree"], p["legal"], 0)
        guard(
            wire(prices) == wire(r["prices"])
            and type(r["worst"]) is int
            and r["worst"] == max(prices.values())
        )
    elif p["kind"] == "shared_horn_proof":
        guard(type(r) is dict)
        known, goals, rules = parse(p)
        guard(
            set(r) == {"steps", "cost"}
            and type(r["steps"]) is list
            and type(r["cost"]) is int
        )
        cost = 0
        for i in r["steps"]:
            prem, head, w = rules[i]
            guard(head not in known and set(prem) <= known)
            known.add(head)
            cost += w
        guard(set(goals) <= known and cost == r["cost"] <= p["max_cost"])
    else:
        vs, edges = parse(p)
        guard(
            type(r) is dict and set(r) == vs and all(type(v) is int for v in r.values())
        )
        if p["kind"] == "signed_assignment":
            guard(all(abs(x) == 1 for x in r.values()))
            guard(all(r[u] * r[v] == s for u, v, s in edges))
        else:
            guard(all(r[v] - r[u] <= w for u, v, w in edges))
            for path in p["paths"]:
                last = edges[path[0]][0]
                for i in path:
                    u, v, w = edges[i]
                    guard(last == u and r[v] - r[u] == w)
                    last = v
    return {"accepted": True, "scope": p["kind"], "polarity": "proof", "work": units(p)}


def units(p):
    """One replay unit per input record and 64-byte block."""
    dense = (
        len(p.get("candidate", [])) ** 3 if p["kind"] == "nuisance_completion" else 0
    )
    return 1 + dense + len(wire(p)) // 64 + len(p.get("rules", p.get("edges", [])))


def compile_proof(p, budget):
    start = monotonic_ns()
    work, ops, peak = 0, [], 0

    def finish(status, reason, cert=None, replay=None):
        return {
            "status": status,
            "reason": reason,
            "certificate": cert,
            "replay": replay,
            "work": work,
            "budget": budget,
            "host_calls": 0,
            "host_tokens": 0,
            "accounting": {
                "operators": ops,
                "elapsed_ns": monotonic_ns() - start,
                "peak_evidence_bytes": peak,
                "work": work,
            },
        }

    work = min(1, budget)
    if not budget:
        return finish("open", "exhausted")
    try:
        import scale

        p = json.loads(wire(p))
        price = units(p)
        if budget - work < price:
            return finish("open", "exhausted during admission")
        work += price
        if budget - work < 3 * price:
            return finish("open", "insufficient reconstruction and replay reserve")
        parsed = parse(p)
        key = digest(p)
        state = scale.State(
            scale.Frame(
                key,
                "single",
                "explicit premises",
                "none",
                p["kind"],
                "finite witness",
                budget,
                "empty",
            ),
            work,
        )
        # Reconstruct, serialize and check even after a proposed plan.
        reserve = 3 * price

        def run(name, payload, extra=0):
            nonlocal state, work, peak
            result = scale.apply(state, name, payload, reserve=reserve + extra)
            state = result.state
            ops.append([name, result.outcome.value, state.work - work])
            work = state.work
            peak = state.peak_evidence_bytes
            if result.outcome != scale.Outcome.CERTIFIED:
                raise ValueError(result.reason)
            return json.loads(result.receipt.output)

        if p["kind"] == "shared_horn_proof":
            hs, goals, rules = parsed
            payload = {
                "facts": sorted(hs),
                "rules": {i: [list(q), h, c] for i, (q, h, c) in rules.items()},
            }
            # A proposed event set is an untrusted restriction. Reserve a
            # complete closure on the original rules before trying it.
            proposal = p.get("proposal", [])
            fallback = 4 * price + sum(1 + len(r[0]) for r in rules.values())
            if (
                proposal
                and set(proposal) <= rules.keys()
                and work + reserve + 2 * fallback <= budget
                and sum(rules[i][2] for i in proposal) <= p["max_cost"]
            ):
                narrow = dict(payload, rules={i: payload["rules"][i] for i in proposal})
                known, trace = run("P1", narrow, fallback)
                if not set(goals) <= set(known):
                    known, trace = run("P1", payload)
            else:
                known, trace = run("P1", payload)
            if not set(goals) <= set(known):
                return finish(
                    "open",
                    "missing goals: " + str(sorted(set(goals) - set(known)))[:240],
                )
            work += price
            state = replace(state, work=work)
            needed = set(goals) - hs
            steps = []
            for i in reversed(trace):
                q, h, _ = rules[i]
                if h in needed:
                    steps.append(i)
                    needed.update(q)
            steps.reverse()
            cost = sum(rules[i][2] for i in steps)
            if cost > p["max_cost"]:
                # Only pay for the combinatorial pass if the linear proof fails.
                if len(rules) > 48 or work + reserve >= budget:
                    return finish("open", "shared plan beyond admission limit")
                options = run("P2", dict(payload, goals=list(goals)))
                if not options or options[0][0] > p["max_cost"]:
                    return finish("open", "proof price exceeds cap")
                cost, ids = options[0]
                _, steps = run(
                    "P1",
                    {
                        "facts": sorted(hs),
                        "rules": {i: payload["rules"][i] for i in ids},
                    },
                )
            receipt = {"steps": steps, "cost": cost}
        else:
            args = {k: v for k, v in p.items() if k != "kind"}
            if p["kind"] == "finite_guidance":
                receipt = run("G1", args)
            elif p["kind"] == "nuisance_completion":
                receipt = run("S4", args)
            elif p["kind"] == "signed_assignment":
                answer = run("P5", args)
                if "conflict" in answer:
                    return finish("open", "inconsistent signs, no positive witness")
                receipt = answer["signs"]
            else:
                receipt = run("P3", args)
        work += 2 * price
        cert = {"kind": "structural_witness", "problem": key, "receipt": receipt}
        replay = check(p, cert)
        return finish("verified", "checked on original premises", cert, replay)
    except ImportError:
        return finish("open", "install the SCALE mathematical library")
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        ArithmeticError,
        RecursionError,
    ) as exc:
        return finish("open", str(exc)[:240])

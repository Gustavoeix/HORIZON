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
    if kind == "factor_product":
        return _tables(p)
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
            set(p) - {"proposal", "max_depth"}
            == {"kind", "hypotheses", "goals", "rules", "max_cost"}
        )
        if "max_depth" in p:
            guard(type(p["max_depth"]) is int and 1 <= p["max_depth"] <= 512)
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


def _tables(p):
    """Bound dimensions before any shifts, products or square loops."""
    guard(set(p) == {"kind", "n", "terms"})
    n, terms = p["n"], p["terms"]
    guard(type(n) is int and 1 <= n <= 32 and type(terms) is list and len(terms) <= 128)
    bound = n
    for term in terms:
        guard(type(term) is list and len(term) == 2)
        ids, values = term
        guard(
            type(ids) is list
            and 1 <= len(ids) <= 8
            and all(type(i) is int and 0 <= i < n for i in ids)
            and len(set(ids)) == len(ids)
        )
        guard(
            type(values) is list
            and len(values) == 1 << len(ids)
            and all(type(x) is int and 0 <= x <= 255 for x in values)
            and values[0] == 0
        )
        bound += max(values)
    guard(bound <= 255)
    return n, terms


def _product_price(p, r):
    n, terms = _tables(p)
    guard(type(r) is dict and set(r) == {"blocks", "links", "factors", "total"})
    blocks = r["blocks"]
    guard(
        type(blocks) is list
        and 1 <= len(blocks) <= n
        and all(
            type(m) is int and 0 < m < 1 << n and m.bit_count() <= 16 for m in blocks
        )
    )
    guard(type(r["links"]) is list and len(r["links"]) == n - len(blocks))
    guard(type(r["factors"]) is list and len(r["factors"]) == len(blocks))
    guard(all(type(x) is int and 0 < x < 1 << 256 for x in r["factors"] + [r["total"]]))
    price = sum(len(table) * (len(ids) * (len(ids) - 1)) // 8 for ids, table in terms)
    for block in blocks:
        width = sum(len(ids) for ids, _ in terms if any(block & (1 << i) for i in ids))
        price += 1 + len(terms) + ((1 << block.bit_count()) - 1) * (1 + width)
    guard(price <= 1_000_000)
    return price


def _check_product(p, r):
    """Check the separation equation, a strict spanning forest and each factor."""
    from math import prod

    price = _product_price(p, r)
    n, terms = p["n"], p["terms"]
    # Marginals may only decrease when adding another position.
    for ids, table in terms:
        for x in range(len(table)):
            for i in range(len(ids)):
                a = 1 << i
                if x & a:
                    continue
                for j in range(i):
                    b = 1 << j
                    if not x & b:
                        guard(
                            table[x + a] - table[x] >= table[x + a + b] - table[x + b]
                        )
    components = [{i} for i in range(n)]
    for link in r["links"]:
        guard(
            type(link) is list and len(link) == 4 and all(type(x) is int for x in link)
        )
        t, i, j, z = link
        guard(0 <= t < len(terms))
        ids, table = terms[t]
        guard(0 <= i < j < len(ids) and 0 <= z < len(table))
        a, b = 1 << i, 1 << j
        guard(
            not z & (a | b)
            and table[z + a] + table[z + b] > table[z] + table[z + a + b]
        )
        left, right = components[ids[i]], components[ids[j]]
        guard(left != right)
        joined = left | right
        for k in joined:
            components[k] = joined
    masks = sorted({sum(1 << i for i in c) for c in components})
    guard(masks == r["blocks"])

    def local_value(mask, tables):
        return sum(
            values[sum(1 << j for j, i in enumerate(ids) if mask & (1 << i))]
            for ids, values in tables
        )

    guard(
        sum(local_value(b, terms) for b in masks)
        == sum(table[-1] for _, table in terms)
    )
    for block, factor in zip(masks, r["factors"]):
        bits = [1 << i for i in range(n) if block & (1 << i)]
        touches = [term for term in terms if any(block & (1 << i) for i in term[0])]
        total = 0
        for k in range(1 << len(bits)):
            mask = sum(bit for i, bit in enumerate(bits) if k & (1 << i))
            total += 1 << local_value(mask, touches)
        guard(total == factor)
    guard(prod(r["factors"]) == r["total"])
    return price


def _check_plan(p, r):
    known, goals, rules = parse(p)
    timed = "max_depth" in p
    fields = {"steps", "cost"}
    if timed:
        fields.add("depth")
        if "groups" in r:
            fields.update(("groups", "height"))
    guard(type(r) is dict and set(r) == fields and type(r["cost"]) is int)
    steps = r["steps"]
    guard(type(steps) is list and len(steps) <= len(rules))
    arrival = dict.fromkeys(known, 0)
    cost = 0
    for i in steps:
        prem, head, w = rules[i]
        guard(head not in arrival and set(prem) <= arrival.keys())
        arrival[head] = 1 + max((arrival[x] for x in prem), default=0)
        cost += w
    guard(set(goals) <= arrival.keys() and cost == r["cost"] <= p["max_cost"])
    if timed:
        guard(
            type(r["depth"]) is int
            and r["depth"] == max(arrival[x] for x in goals) <= p["max_depth"]
        )
    if "groups" not in r:
        return 0
    # Binary midpoint splitting fixes the proof tree without extra syntax.
    groups = r["groups"]
    guard(type(groups) is list and len(groups) <= len(steps))
    heights = dict.fromkeys(known, 0)
    todo = set(steps)
    for group in groups:
        guard(type(group) is list and 0 < len(group) <= len(todo))
        prem, last, _ = rules[group[0]]
        guard(set(prem) <= heights.keys())
        todo.remove(group[0])
        if len(group) > 1:
            guard(len(prem) == 1)
            for key in group[1:]:
                nxt, head, _ = rules[key]
                guard(nxt == (last,))
                todo.remove(key)
                last = head
        heights[last] = 1 + max(
            (len(group) - 1).bit_length(), max((heights[x] for x in prem), default=0)
        )
    guard(
        not todo
        and type(r["height"]) is int
        and r["height"] == max(heights[x] for x in goals) <= r["depth"]
    )
    return 1 + len(steps)


def check(p, c):
    """No SCALE import, trust in solver metadata, or search during replay."""
    guard(
        set(c) == {"kind", "problem", "receipt"}
        and c["kind"] == "structural_witness"
        and c["problem"] == digest(p)
    )
    extra = 0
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
        extra = _check_plan(p, r)
    elif p["kind"] == "factor_product":
        extra = _check_product(p, r)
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
    return {
        "accepted": True,
        "scope": p["kind"],
        "polarity": "proof",
        "work": units(p) + extra,
    }


def units(p):
    """One replay unit per input record and 64-byte block."""
    dense = (
        len(p.get("candidate", [])) ** 3 if p["kind"] == "nuisance_completion" else 0
    )
    if p["kind"] == "factor_product":
        dense = sum(len(table) for _, table in _tables(p)[1]) + p["n"]
    if p["kind"] == "shared_horn_proof":
        dense = sum(len(rule["premises"]) for rule in p["rules"])
    return 1 + dense + len(wire(p)) // 64 + len(p.get("rules", p.get("edges", [])))


def compile_proof(p, budget, *, series=None, host=None, decompose=True):
    start = monotonic_ns()
    work, ops, peak = 0, [], 0
    planning = None
    component_methods = []
    enumeration_floor = None
    stages = {"admission": 0, "reconstruction": 0, "replay": 0}
    retained = False
    calls = tokens = 0

    def finish(status, reason, cert=None, replay=None):
        return {
            "status": status,
            "reason": reason,
            "certificate": cert,
            "replay": replay,
            "work": work,
            "budget": budget,
            "host_calls": calls,
            "host_tokens": tokens,
            "accounting": {
                "operators": ops,
                "planning": planning,
                "component_methods": component_methods,
                "complete_P2_join_floor": enumeration_floor,
                "stages": stages,
                "retained": retained,
                "other_work": work - sum(op[2] for op in ops),
                "elapsed_ns": monotonic_ns() - start,
                "peak_evidence_bytes": peak,
                "work": work,
            },
        }

    work = stages["admission"] = min(1, budget)
    if not budget:
        return finish("open", "exhausted")
    try:
        import scale

        encoded = wire(p)
        read = 1 + len(encoded) // 64
        work = stages["admission"] = min(budget, 1 + read)
        if work >= budget:
            return finish("open", "exhausted during input admission")
        p = json.loads(encoded)
        price = units(p)
        work = stages["admission"] = min(budget, 1 + price)
        if work >= budget:
            return finish("open", "exhausted during admission")
        if budget - work < 3 * price:
            return finish("open", "insufficient reconstruction and replay reserve")
        parsed = parse(p)
        key = digest(p)
        state = scale.State(
            scale.Frame(
                key
                if series is None
                else "append-only tables on " + str(p["n"]) + " positions",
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
        parents = ()
        if series is not None:
            guard(p["kind"] == "factor_product")
            if series._state is not None:
                prior = series._state
                guard(prior.frame.budget == budget)
                peak = prior.peak_evidence_bytes
                state = replace(prior, work=work)
                parents = (prior.library[-1].key,)
        # Reconstruct, serialize and check even after a proposed plan.
        reserve = 3 * price

        def run(name, payload, extra=0):
            nonlocal state, work, peak
            result = scale.apply(
                state, name, payload, dependencies=parents, reserve=reserve + extra
            )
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
            deadline = p.get("max_depth", max(1, len(rules)))

            if host is not None and work + reserve + 3 * fallback + host[1] <= budget:
                from horizon.lens import proof_view

                def charge(n):
                    nonlocal work
                    guard(work + n <= budget - reserve)
                    work += n

                before = work
                view = proof_view(p, parsed, charge)
                charge(price)
                ops.append(["projection", "checked", work - before])
                if work + reserve + 2 * fallback + host[1] <= budget:
                    propose, prepaid, cap = host
                    calls, tokens = 1, None
                    charge(prepaid)
                    try:
                        response, usage = propose(view, cap)
                        guard(type(usage) is int and 0 <= usage <= cap)
                        tokens = usage
                        proposal = _ids(response)
                        status = "proposed"
                    except Exception:  # noqa: BLE001 - untrusted host failure
                        # No inference retry or free recovery of the host grant.
                        proposal, status = [], "refused"
                    ops.append(["host", status, prepaid])
                state = replace(state, work=work)

            def trace_goals(packet, extra=0):
                nonlocal work, state
                known, trace = run("P1", packet, extra + price)
                work += price
                stages["reconstruction"] += price
                state = replace(state, work=work)
                if not set(goals) <= set(known):
                    return None
                needed = set(goals) - hs
                steps = []
                for i in reversed(trace):
                    q, h, _ = rules[i]
                    if h in needed:
                        steps.append(i)
                        needed.update(q)
                return list(reversed(steps))

            def metrics(steps):
                arrivals = dict.fromkeys(hs, 0)
                price_sum = 0
                for i in steps:
                    prem, head, w = rules[i]
                    price_sum += w
                    arrivals[head] = 1 + max((arrivals[x] for x in prem), default=0)
                return price_sum, max(arrivals[x] for x in goals)

            steps = None
            if (
                proposal
                and set(proposal) <= rules.keys()
                and work + reserve + 2 * fallback <= budget
                and sum(rules[i][2] for i in proposal) <= p["max_cost"]
            ):
                narrow = dict(payload, rules={i: payload["rules"][i] for i in proposal})
                try:
                    steps = trace_goals(narrow, fallback)
                    if steps is not None and metrics(steps)[1] > deadline:
                        steps = None
                except ValueError:
                    steps = None
            if steps is None:
                steps = trace_goals(payload)
            if steps is None:
                return finish("open", "one or more goals were not derived")
            cost, depth = metrics(steps)
            if cost > p["max_cost"] or depth > deadline:
                args = dict(payload, goals=list(goals))
                if "max_depth" in p or len(rules) > 48 or len(goals) >= 4:
                    # Only a concrete overrun justifies searching the quotient.
                    rescue = 0
                    if len(rules) <= 48 and "max_depth" not in p:
                        rescue = max(0, (budget - work - reserve) // 2)
                    try:
                        # Do not form a Cartesian product of independent
                        # frontiers. Selection itself is a charged operation.
                        parts = []
                        if (
                            decompose
                            and len(goals) > 1
                            and budget - work - reserve - rescue >= 3 * price
                        ):
                            from horizon.lens import independent_goals

                            work += price
                            state = replace(state, work=work)
                            ops.append(["dependency_scan", "checked", price])
                            parts = independent_goals(hs, goals, payload["rules"])
                        if len(parts) < 2:
                            parts = [args]
                        steps = []
                        remaining = p["max_cost"]
                        for part in parts:
                            plan = run(
                                "P2_depth",
                                dict(part, limit=remaining, deadline=deadline),
                                rescue,
                            )
                            remaining -= plan["cost"]
                            component_methods.append(plan["method"])
                            steps.extend(plan["steps"])
                        cost, depth = metrics(steps)
                        planning = plan["method"] if len(parts) == 1 else "independent"
                        if planning == "prefix":
                            # Every joint support picks a distinct event per
                            # nonseed goal. This prices only exhaustive P2.
                            count = 1 << len(set(goals) - hs)
                            enumeration_floor = count + count * (count - 1) // 2
                    except ValueError:
                        if not rescue:
                            raise
                if planning is None:
                    options = run("P2", args)
                    if not options or options[0][0] > p["max_cost"]:
                        return finish("open", "proof price exceeds cap")
                    cost, ids = options[0]
                    _, steps = run(
                        "P1", dict(payload, rules={i: payload["rules"][i] for i in ids})
                    )
                    planning = "antichain"
            receipt = {"steps": steps, "cost": cost}
            if "max_depth" in p:
                receipt["depth"] = depth
                if (
                    depth > 3
                    and work + reserve + fallback <= budget
                    and sum(len(rules[k][0]) == 1 for k in steps) >= 4
                ):
                    # Failure to shorten a proof must never lose its original replay.
                    try:
                        result = run(
                            "balance", dict(payload, steps=steps, goals=list(goals))
                        )
                        if result["height"] < depth:
                            receipt.update(
                                groups=result["groups"], height=result["height"]
                            )
                    except ValueError:
                        pass
        elif p["kind"] == "factor_product":
            # Square validation and each subset evaluation are priced a second
            # time for AXIOM. Never expose a partly evaluated local sum.
            receipt = run(
                "factor_product",
                {"n": p["n"], "terms": p["terms"]},
                (budget - work - reserve) // 2,
            )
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
        extra = 0
        if p["kind"] == "factor_product":
            extra = _product_price(p, receipt)
        elif p["kind"] == "shared_horn_proof" and "groups" in receipt:
            extra = 1 + len(receipt["steps"])
        if work + 2 * price + extra > budget:
            return finish("open", "insufficient replay reserve")
        stages["reconstruction"] += price
        stages["replay"] = price + extra
        work += 2 * price + extra
        cert = {"kind": "structural_witness", "problem": key, "receipt": receipt}
        replay = check(p, cert)
        guard(replay["work"] == price + extra)
        if series is not None:
            from scale.library import publish

            proposal = publish(
                replace(state, work=work), key, state.facts[-1], "operator"
            )
            ops.append(["publish", proposal.outcome.value, proposal.state.work - work])
            work = proposal.state.work
            peak = max(peak, proposal.state.peak_evidence_bytes)
            if proposal.outcome == scale.Outcome.CERTIFIED:
                series._state = proposal.state
                retained = True
        return finish("verified", "checked on original premises", cert, replay)
    except ImportError:
        return finish("open", "install the SCALE mathematical library")
    except (
        AttributeError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        ArithmeticError,
        RecursionError,
    ) as exc:
        return finish("open", str(exc)[:240])

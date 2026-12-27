"""Infer inductive polynomial equations on a rational orbit, then use them.

Samples constrain candidate equations. Only symbolic pullback identities
justify induction. A rejected or incomplete search proves nothing.
"""

from collections import deque
from math import prod

from . import invariants53 as iv
from . import potential
from .ir import digest, wire

KIND = "polynomial_orbit"
_ERRORS = (ValueError, TypeError, ArithmeticError, KeyError, IndexError, iv._Limit)


def _point(raw, n):
    iv._need(type(raw) is list and len(raw) == n, "wrong point dimension")
    return tuple(iv._rational(x, 128) for x in raw)


def _read(p, fuel):
    fuel.spend(1 + len(wire(p)) // 64)
    if p["kind"] == potential.KIND:
        n, d, branches = potential.parse({k: v for k, v in p.items() if k != "initial"})
        actions = [[potential.sparse(t) for t in b["next"]] for b in branches]
        costs = [potential.sparse(b["cost"]) for b in branches]
        goal, data = "sum", costs
    else:
        fields = {"kind", "variables", "degree", "maps", "initial"}
        iv._need(
            p["kind"] == KIND and set(p) - fields in ({"exclude"}, {"identity"}),
            "expected one orbit goal",
        )
        base = {k: p[k] for k in ("variables", "maps", "degree")}
        n, d, actions, _ = iv._packet(dict(base, kind=iv.KIND))
        if "exclude" in p:
            goal, data = "exclude", _point(p["exclude"], n)
        else:
            goal, data = "identity", iv._poly(p["identity"], n, d, 70, 128)
    k = max([1] + [sum(e) for a in actions for f in a for e in f]) - 1
    return n, d, actions, _point(p["initial"], n), goal, data, k


class _Span:
    """Sparse Q-linear reduction, retaining expressions in the input columns."""

    def __init__(self, fuel):
        self.rows = {}
        self.fuel = fuel

    def reduce(self, vector):
        self.fuel.spend(len(vector) + 1)
        v, weights = vector.copy(), {}
        for i, (row, source) in self.rows.items():
            self.fuel.spend()
            if i in v:
                a = v[i]
                iv._lincomb_add(v, row, -a, self.fuel)
                iv._lincomb_add(weights, source, a, self.fuel)
        return v, weights

    def insert(self, vector, key):
        v, w = self.reduce(vector)
        if not v:
            return False
        i = min(v)
        a = v[i]
        self.fuel.spend(len(v) + len(w) + 1)
        w = {j: -x for j, x in w.items()}
        w[key] = 1
        self.rows[i] = tuple(
            {j: iv._small(iv._exact_quotient(x, a)) for j, x in z.items()}
            for z in (v, w)
        )
        return True


def _samples(start, actions, basis, goal, data, fuel):
    # At most one expansion per rank increase. For nonlinear maps this
    # filtering is a search choice only. Dependence never licenses a proof.
    rank = _Span(fuel)
    queue = deque([(start, [])])
    seen = set()
    rows = []
    while queue:
        x, word = queue.popleft()
        fuel.spend(1)
        if x in seen:
            continue
        seen.add(x)
        if (goal == "exclude" and x == data) or (
            goal == "identity" and iv._value(data, x, fuel)
        ):
            return None, word
        fuel.spend(len(basis) * (1 + len(x)))
        row = {
            i: iv._small(prod(v**m for v, m in zip(x, e))) for i, e in enumerate(basis)
        }
        row = {i: c for i, c in row.items() if c}
        if rank.insert(row, len(rows)):
            rows.append(row)
            if len(word) >= 70:
                continue
            for j, a in enumerate(actions):
                queue.append((tuple(iv._value(f, x, fuel) for f in a), word + [j]))
    return rows, None


def _combine(vectors, weights, fuel):
    out = {}
    for i, c in weights.items():
        iv._lincomb_add(out, vectors[i], c, fuel)
    return out


def _pullbacks(actions, basis, n, fuel):
    zero = (0,) * n
    images = []
    for action in actions:
        cache = {zero: {zero: 1}}
        for e in basis[1:]:
            fuel.spend()
            i = next(i for i, x in enumerate(e) if x)
            prev = tuple(v - (j == i) for j, v in enumerate(e))
            cache[e] = iv._mul(cache[prev], action[i], fuel)
        images.append(cache)
    return images


def _close(equations, images, multipliers, fuel):
    # Descend to the greatest subspace whose pullbacks are combinations
    # of its own equations with multipliers in the permitted span.
    while True:
        ideal = _Span(fuel)
        for a in multipliers:
            for i, f in enumerate(equations):
                fuel.spend(len(f))
                shifted = {tuple(x + y for x, y in zip(e, a)): v for e, v in f.items()}
                ideal.insert(shifted, (i, a))
        restrictions = {}
        links = []
        for j, image in enumerate(images):
            links.append([])
            for i, f in enumerate(equations):
                remainder, expansion = ideal.reduce(_combine(image, f, fuel))
                links[-1].append(expansion)
                for e, c in remainder.items():
                    restrictions.setdefault((j, e), {})[i] = c
        if not restrictions:
            return equations, links, ideal
        equations = [
            _combine(equations, v, fuel)
            for v in iv._kernel(len(equations), restrictions.values(), fuel)
        ]


def _telescope(basis, images, costs, ideal, fuel):
    # Solve simultaneous difference equations modulo the discovered relations.
    columns = _Span(fuel)
    target = {}
    for j, c in enumerate(costs):
        target.update({(j, e): v for e, v in ideal.reduce(c)[0].items()})
    for a in basis[1:]:
        if not target:
            break
        col = {}
        for j, image in enumerate(images):
            delta = image[a].copy()
            iv._lincomb_add(delta, {a: 1}, -1, fuel)
            col.update({(j, e): v for e, v in ideal.reduce(delta)[0].items()})
        columns.insert(col, a)
    remainder, law = columns.reduce(target)
    iv._need(not remainder, "no endpoint law derived under these bounds")
    proof = []
    for image, c in zip(images, costs):
        delta = _combine(image, law, fuel)
        iv._lincomb_add(delta, law, -1, fuel)
        iv._lincomb_add(delta, c, -1, fuel)
        rem, w = ideal.reduce(delta)
        iv._need(not rem, "unresolved cost residual")
        proof.append(w)
    return law, proof


def _pack(equations, links, proof, fuel):
    # Backward slice the proof through mutually supporting equations.
    live = set()
    todo = list(proof)
    while todo:
        v = todo.pop()
        fuel.spend(1 + len(v))
        for i, _ in v:
            if i not in live:
                live.add(i)
                todo.extend(branch[i] for branch in links)
    ordered = sorted(live)
    index = {i: j for j, i in enumerate(ordered)}

    def encode(v):
        return [
            [index[i], c.numerator if c.denominator == 1 else str(c), list(a)]
            for (i, a), c in sorted(v.items())
        ]

    return {
        "equations": [iv._encode(equations[i]) for i in ordered],
        "induction": [[encode(branch[i]) for i in ordered] for branch in links],
        "conclusion": [encode(v) for v in proof],
    }


def _supports(n, actions, goal, data, fuel):
    """Dependency-closed projections. A projected hit cannot refute exclusion."""

    def support(polys):
        found = set()
        for f in polys:
            fuel.spend(1 + len(f))
            for e in f:
                found.update(i for i, b in enumerate(e) if b)
        return found

    def close(indices):
        live = set(indices)
        todo = sorted(live)
        while todo:
            i = todo.pop()
            added = support(a[i] for a in actions) - live
            live.update(added)
            todo.extend(sorted(added))
        return tuple(sorted(live))

    full = tuple(range(n))
    if goal == "exclude":
        sets = {close([i]) for i in full}
        # Strict subsets can miss cross-coordinate relations. Retain the
        # maximal proper cones and always allow the original full problem.
        sets.discard(full)
        for s in sorted(sets, key=lambda s: (len(s), s)):
            if not any(set(s) < set(t) for t in sets):
                yield s
    else:
        active = close(support([data] if goal == "identity" else data))
        if active and active != full:
            yield active
    yield full


def _candidate(n, d, actions, start, goal, data, k, fuel, active):
    projected = len(active) < n
    if projected:
        # Keep original exponent slots. No inverse coordinate translation
        # or projected assumptions are needed in the public certificate.
        actions = [[f if i in active else {} for i, f in enumerate(a)] for a in actions]
        start = tuple(x if i in active else 0 for i, x in enumerate(start))
        if goal == "exclude":
            data = tuple(x if i in active else 0 for i, x in enumerate(data))
        k = max([1] + [sum(e) for a in actions for f in a for e in f]) - 1

    zero = (0,) * n

    def features(bound):
        out = [zero]
        for e in iv._basis(len(active), bound):
            powers = list(zero)
            for i, power in zip(active, e):
                powers[i] = power
            out.append(tuple(powers))
        fuel.spend(len(out))
        return out

    basis = features(d)
    rows, word = _samples(start, actions, basis, goal, data, fuel)
    if word is not None:
        iv._need(not projected or goal != "exclude", "projected point reached")
        return {"counterexample": word}
    seeds = [
        {basis[i]: c for i, c in v.items()} for v in iv._kernel(len(basis), rows, fuel)
    ]
    if goal == "exclude":
        iv._need(
            any(iv._value(f, data, fuel) for f in seeds),
            "target in sampled span; reachability unknown",
        )
    images = _pullbacks(actions, basis, n, fuel)
    eqs, links, ideal = _close(seeds, images, features(k), fuel)
    cert = {}
    if goal == "exclude":
        idx = next((i for i, f in enumerate(eqs) if iv._value(f, data, fuel)), None)
        iv._need(idx is not None, "no separating equation found; reachability unknown")
        proof = [{(idx, zero): 1}]
    elif goal == "identity":
        rem, w = ideal.reduce(data)
        if rem:
            # Rank in the original feature space can miss a later violation.
            # Reopen only with new coordinates from the failed pullbacks.
            extra = set()
            for image in images:
                extra.update(_combine(image, data, fuel))
            extra.difference_update(basis)
            if extra:
                _, word = _samples(
                    start, actions, basis + sorted(extra), goal, data, fuel
                )
                if word is not None:
                    return {"counterexample": word}
            raise ValueError("identity not discharged by the inductive space")
        proof = [w]
    else:
        law, proof = _telescope(basis, images, data, ideal, fuel)
        cert["potential"] = [
            [c.numerator, c.denominator, *e] for e, c in sorted(law.items())
        ]
    cert.update(_pack(eqs, links, proof, fuel))
    return cert


def discover(problem, *, budget):
    fuel = iv._Fuel(budget)
    try:
        n, d, actions, start, goal, data, k = _read(problem, fuel)
        # Optional restrictions together may spend at most half of the
        # residual allowance. Unsuccessful attempts stay on the ledger.
        reserve = (budget - fuel.used) // 2
        for active in _supports(n, actions, goal, data, fuel):
            projected = len(active) < n
            trial = (
                iv._Fuel(max(0, budget - fuel.used - reserve)) if projected else fuel
            )
            try:
                cert = _candidate(n, d, actions, start, goal, data, k, trial, active)
                break
            except (iv._Limit, ValueError):
                if not projected:
                    raise
            finally:
                if projected:
                    fuel.spend(trial.used)
        cert["source"] = digest(problem)
        fuel.spend(1 + len(wire(cert)) // 64)
        return {"certificate": cert, "work": fuel.used}
    except _ERRORS as exc:
        return {"certificate": None, "reason": str(exc)[:180], "work": fuel.used}


def _rhs(terms, eqs, n, k, fuel):
    """Multiply the supplied cofactors out directly. No search or row reduction."""
    iv._need(type(terms) is list and len(terms) <= 2450, "invalid link list")
    rhs = {}
    for row in terms:
        fuel.spend()
        iv._need(type(row) is list and len(row) == 3, "invalid link")
        i, v, a = row
        iv._need(type(i) is int and 0 <= i < len(eqs), "unknown equation")
        iv._need(
            type(a) is list
            and len(a) == n
            and all(type(x) is int and x >= 0 for x in a)
            and sum(a) <= k,
            "invalid multiplier",
        )
        c = iv._rational(v, iv.MAX_BITS)
        fuel.spend(len(eqs[i]))
        for e, b in eqs[i].items():
            j = tuple(x + y for x, y in zip(e, a))
            rhs[j] = iv._small(rhs.get(j, 0) + c * b)
    return {e: c for e, c in rhs.items() if c}


def _check(problem, cert, fuel):
    n, d, actions, start, goal, data, k = _read(problem, fuel)
    fuel.spend(1 + len(wire(cert)) // 64)
    iv._need(
        type(cert) is dict and cert.get("source") == digest(problem), "source mismatch"
    )
    if "counterexample" in cert:
        word = cert["counterexample"]
        iv._need(
            goal != "sum"
            and set(cert) == {"source", "counterexample"}
            and type(word) is list
            and len(word) <= 70,
            "invalid refutation",
        )
        x = start
        for j in word:
            fuel.spend()
            iv._need(type(j) is int and 0 <= j < len(actions), "invalid action")
            x = tuple(iv._value(f, x, fuel) for f in actions[j])
        iv._need(
            x == data if goal == "exclude" else iv._value(data, x, fuel) != 0,
            "the path does not contradict the claim",
        )
        return (
            "refutation",
            "a finite path from the supplied initial state violates the stated goal",
        )

    keys = {"source", "equations", "induction", "conclusion"}
    if goal == "sum":
        keys.add("potential")
    iv._need(set(cert) == keys, "wrong proof fields")
    equations, links, proof = cert["equations"], cert["induction"], cert["conclusion"]
    iv._need(
        type(equations) is list
        and len(equations) <= 70
        and type(links) is list
        and len(links) == len(actions)
        and type(proof) is list
        and len(proof) == (len(actions) if goal == "sum" else 1),
        "wrong proof shape",
    )
    eqs = [iv._poly(raw, n, d, 70, iv.MAX_BITS) for raw in equations]
    for f in eqs:
        iv._need(f and iv._value(f, start, fuel) == 0, "false initial equation")
    for action, branch in zip(actions, links):
        iv._need(
            type(branch) is list and len(branch) == len(eqs), "missing induction step"
        )
        for f, terms in zip(eqs, branch):
            actual = iv._independent_image(f, action, n, fuel)
            iv._need(actual == _rhs(terms, eqs, n, k, fuel), "induction failed")

    if goal == "sum":
        rows = cert["potential"]
        iv._need(
            type(rows) is list and len(rows) <= len(potential.basis(n, d)),
            "invalid potential",
        )
        law = {}
        for row in rows:
            iv._need(
                type(row) is list
                and len(row) == n + 2
                and all(type(v) is int and v.bit_length() <= iv.MAX_BITS for v in row)
                and row[1] > 0
                and row[0] != 0
                and min(row[2:]) >= 0
                and 0 < sum(row[2:]) <= d
                and tuple(row[2:]) not in law,
                "invalid potential term",
            )
            law[tuple(row[2:])] = iv._rational(f"{row[0]}/{row[1]}", iv.MAX_BITS)
        for action, cost, terms in zip(actions, data, proof):
            after = iv._independent_image(law, action, n, fuel)
            rhs = _rhs(terms, eqs, n, k, fuel)
            for poly in (law, cost):
                fuel.spend(len(poly))
                for e, c in poly.items():
                    rhs[e] = iv._small(rhs.get(e, 0) + c)
            iv._need(
                after == {e: c for e, c in rhs.items() if c}, "false endpoint identity"
            )
        return (
            "proof",
            "P(end) - P(start) for all paths from the declared initial state only",
        )

    result = _rhs(proof[0], eqs, n, k, fuel)
    if goal == "exclude":
        iv._need(
            iv._value(result, data, fuel) != 0, "target satisfies separating equation"
        )
        return (
            "proof",
            "the excluded point is unreachable from the declared initial state",
        )
    iv._need(result == data, "wrong target identity")
    return (
        "proof",
        "the identity vanishes on every state reachable from the declared initial state",
    )


def verify(problem, certificate, *, budget=iv.MAX_FUEL):
    fuel = iv._Fuel(budget)
    try:
        polarity, scope = _check(problem, certificate, fuel)
        return {
            "accepted": True,
            "polarity": polarity,
            "scope": scope,
            "work": fuel.used,
        }
    except _ERRORS as exc:
        return {"accepted": False, "work": fuel.used, "reason": str(exc)[:180]}

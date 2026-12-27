"""Infer inductive polynomial equations on a rational orbit, then use them.

Samples constrain candidate equations. Only symbolic pullback identities
justify induction. A rejected or incomplete search proves nothing.
"""

import json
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


def _scale_op(name, payload, fuel, source):
    """Only typed, certified SCALE results can suggest a proof. AXIOM still replays it."""
    try:
        import scale
    except ImportError as exc:
        raise ValueError("SCALE unavailable") from exc
    frame = scale.Frame(
        source,
        "exact",
        "polynomial coefficients",
        "none",
        "original orbit",
        "finite",
        fuel.limit - fuel.used,
        "empty",
    )
    result = scale.apply(scale.State(frame), name, payload)
    fuel.spend(result.state.work)
    iv._need(
        result.outcome == scale.Outcome.CERTIFIED, result.reason or "SCALE refused"
    )
    return json.loads(result.receipt.output)


def _direct_equation(n, actions, f, k, fuel):
    """Check divisibility of every pullback by the goal itself."""
    zero = (0,) * n
    if not f:
        return _pack([], [[] for _ in actions], [{}], fuel)
    links = []
    lead = max(f)
    for action in actions:
        residual = {}
        for e, c in f.items():
            term = {zero: 1}
            for poly, b in zip(action, e):
                for _ in range(b):
                    term = iv._mul(term, poly, fuel)
            iv._lincomb_add(residual, term, c, fuel)
        quotient = {}
        while residual:
            fuel.spend(len(residual) + len(f))
            top = max(residual)
            shift = tuple(x - y for x, y in zip(top, lead))
            iv._need(
                min(shift) >= 0 and sum(shift) <= k, "requires auxiliary equations"
            )
            v = iv._small(iv._exact_quotient(residual[top], f[lead]))
            quotient[0, shift] = v
            shifted = {tuple(x + y for x, y in zip(e, shift)): c for e, c in f.items()}
            iv._lincomb_add(residual, shifted, -v, fuel)
        links.append([quotient])
    return _pack([f], links, [{(0, zero): 1}], fuel)


def _affine_law(n, actions, costs, fuel, source):
    """Ask S3 whether coefficient matching forces every slope of P."""
    eye = [tuple(int(i == j) for i in range(n)) for j in range(n)]
    known = []
    for action, cost in zip(actions, costs):
        terms = set(eye).union(cost, *action)
        fuel.spend(len(terms) * (n + 1))
        for e in sorted(terms):
            row = [f.get(e, 0) - int(e == eye[i]) for i, f in enumerate(action)]
            if any(row):
                known.append([row, cost.get(e, 0)])
            else:
                iv._need(not cost.get(e), "unmatched cost monomial")
    iv._need(known, "no observable slope")
    ans = _scale_op(
        "S3", {"known": known, "exposed": list(map(list, eye))}, fuel, source
    )
    iv._need(ans["query"] is None, "slopes underdetermined")
    slopes = [iv._rational(ans["forced"][str(i)], iv.MAX_BITS) for i in range(n)]
    return {
        "potential": [
            [c.numerator, c.denominator, *e] for e, c in zip(eye, slopes) if c
        ],
        "equations": [],
        "induction": [[] for _ in actions],
        "conclusion": [[] for _ in actions],
    }


def _lift(n, d, actions, start, goal, data, fuel, source):
    """Build only the monomials needed by a closed linear observation."""
    zero = (0,) * n
    features = sorted(data) if goal == "identity" else [zero] + iv._basis(n, 1)
    seen = set(features)
    images = [{} for _ in actions]
    for e in features:
        iv._need(len(features) <= 10, "dense lift too wide")
        for action, cache in zip(actions, images):
            term = {zero: 1}
            for poly, b in zip(action, e):
                for _ in range(b):
                    term = iv._mul(term, poly, fuel)
            fuel.spend(1 + len(term))
            cache[e] = term
            for a in sorted(term):
                iv._need(sum(a) <= d, "monomial lift exceeds degree")
                if a not in seen:
                    seen.add(a)
                    features.append(a)
    m = len(features)
    iv._need(0 < m <= 10, "empty or oversized linear lift")
    # S2 is dense. Bound its hidden dot products as well as its pivot ticks.
    dense = (1 + (goal == "identity")) * len(actions) * m**3 + m**2
    iv._need(dense <= fuel.limit - fuel.used, "dense lift exceeds construction grant")
    fuel.spend(dense)
    matrices = [
        [[str(cache[e].get(a, 0)) for a in features] for e in features]
        for cache in images
    ]
    seed = [str(iv._value({e: 1}, start, fuel)) for e in features]
    if goal == "identity":
        payload = {
            "goals": [[str(data.get(e, 0)) for e in features]],
            "constants": [seed],
            "unary": matrices,
            "binary": [],
        }
        key = "rows"
    else:
        # Pullbacks of the seed by transposed maps span reachable observations.
        # Their annihilator supplies candidates, never an exclusion on its own.
        payload = {
            "goals": [seed],
            "constants": [],
            "binary": [],
            "unary": [list(map(list, zip(*a))) for a in matrices],
        }
        key = "kernel"
    rows = _scale_op("S2", payload, fuel, source)[key]
    eqs = [
        {
            e: iv._rational(x, iv.MAX_BITS)
            for e, x in zip(features, row, strict=True)
            if x != "0"
        }
        for row in rows
    ]
    iv._need(eqs, "lift has no annihilator")
    eqs, links, ideal = _close(eqs, images, [zero], fuel)
    if goal == "identity":
        rem, w = ideal.reduce(data)
        iv._need(not rem, "identity not in closure")
    else:
        i = next((i for i, f in enumerate(eqs) if iv._value(f, data, fuel)), None)
        iv._need(i is not None, "target not separated by lift")
        w = {(i, zero): 1}
    return _pack(eqs, links, [w], fuel)


def _recognize(packet, source, fuel, log):
    n, d, actions, start, goal, data, k = packet
    before = fuel.used
    if (
        goal == "identity"
        and iv._value(data, start, fuel)
        or goal == "exclude"
        and data == start
    ):
        log.append(["initial", "counterexample", fuel.used - before])
        return {"counterexample": []}
    # Only apply cheap sufficient tests. Keep at least half for the original
    # method and replay. A refusal never proves nonexistence.
    options = []
    if goal == "identity":
        options.append(("principal", _direct_equation, (n, actions, data, k)))
    elif goal == "sum":
        options.append(("S3", _affine_law, (n, actions, data)))
    if goal == "identity" or (goal == "exclude" and (not k or d > 1)):
        options.append(("S2", _lift, (n, d, actions, start, goal, data)))
    reserve = (fuel.limit - fuel.used + 1) // 2
    for name, method, args in options:
        room = fuel.limit - fuel.used - reserve
        if room <= 0:
            break
        trial = iv._Fuel(room)
        try:
            cert = (
                method(*args, trial)
                if name == "principal"
                else method(*args, trial, source)
            )
        except _ERRORS as exc:
            log.append([name, "declined", trial.used, str(exc)[:96]])
        else:
            log.append([name, "candidate", trial.used])
            return cert
        finally:
            fuel.spend(trial.used)
    return None


def discover(problem, *, budget, adaptive=True):
    fuel = iv._Fuel(budget)
    log = []
    try:
        packet = _read(problem, fuel)
        n, d, actions, start, goal, data, k = packet
        source = digest(problem)
        cert = _recognize(packet, source, fuel, log) if adaptive else None
        if cert is None:
            reserve = (budget - fuel.used) // 2
            for active in _supports(n, actions, goal, data, fuel):
                projected = len(active) < n
                name = "projection" if projected else "induction"
                trial = (
                    iv._Fuel(max(0, budget - fuel.used - reserve))
                    if projected
                    else fuel
                )
                before = trial.used
                try:
                    cert = _candidate(
                        n, d, actions, start, goal, data, k, trial, active
                    )
                    log.append([name, "candidate", trial.used - before])
                    break
                except (iv._Limit, ValueError) as exc:
                    log.append([name, "declined", trial.used - before, str(exc)[:96]])
                    if not projected:
                        raise
                finally:
                    if projected:
                        fuel.spend(trial.used)
        cert["source"] = source
        fuel.spend(1 + len(wire(cert)) // 64)
        return {"certificate": cert, "work": fuel.used, "routes": log}
    except _ERRORS as exc:
        return {
            "certificate": None,
            "reason": str(exc)[:180],
            "work": fuel.used,
            "routes": log,
        }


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

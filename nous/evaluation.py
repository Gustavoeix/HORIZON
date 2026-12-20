"""EXELIXIS and frozen evaluation."""

import copy

from .core import digest, search
from .logic import freeze, replay, term, verify


def family(p):
    # Collapse variable renaming and transfer across domains.
    from .logic import abstract

    a, b = term(p["lhs"]), term(p["rhs"])

    def shape(x, y):
        m = {}
        return digest([abstract(x, m), abstract(y, m)])

    return min(shape(a, b), shape(b, a))


def trial(p, ops, w, budget, **kw):
    r = search(p, ops, w, budget, **kw)
    ok = r["status"] == "proved" and verify(p, r["certificate"])
    return (int(ok), -r["expanded"])


def evolve(mem, suite, budget=100):
    if not suite:
        raise ValueError("regression suite required")
    ops = mem.get("ops", {})
    pool = mem.get("pool", {})
    w = mem.get("theta", {})
    gaps = mem.history("gap")
    from collections import Counter

    recurring = Counter(
        family(dict(g["problem"], lhs=g["obligation"][0], rhs=g["obligation"][1]))
        for g in gaps
    )
    gaps.sort(
        key=lambda g: (
            -recurring[
                family(
                    dict(g["problem"], lhs=g["obligation"][0], rhs=g["obligation"][1])
                )
            ]
        )
    )
    for g in gaps:
        p = g["problem"]
        attempt = search(p, ops, w, budget)
        if attempt["status"] == "proved":
            from .logic import extract

            for op in extract(p, attempt["certificate"]):
                key = "macro-" + digest([op["pattern"], op["result"], op["trace"]])[:20]
                if key not in ops:
                    pool[key] = op

    def run(candidate):
        return [trial(p, candidate, w, budget) for p in suite]

    baseline = run(ops)
    accepted = []
    log = []
    for k, o in sorted(list(pool.items()), key=lambda kv: -len(kv[1]["trace"])):
        candidate = copy.deepcopy(ops)
        candidate[k] = o
        if replay(freeze(o["pattern"]), o["source"], o["trace"]) != freeze(o["result"]):
            raise ValueError("operator")
        scores = run(candidate)
        promote = all(a >= b for a, b in zip(scores, baseline)) and scores != baseline
        log.append([k, baseline, scores, promote])
        if promote:
            ops = candidate
            baseline = scores
            accepted.append(k)
            del pool[k]
    if accepted:
        stack = mem.get("versions", [])
        mem.put(
            "versions",
            stack
            + [
                dict(
                    ops=mem.get("ops", {}),
                    pool=mem.get("pool", {}),
                    suite=suite,
                    budget=budget,
                )
            ],
        )
        mem.put("ops", ops)
    mem.put("pool", pool)
    event = dict(
        recurring=dict(recurring),
        accepted=accepted,
        comparisons=log,
        gaps=len(gaps),
        suite=suite,
    )
    event["version"] = mem.record("evolution", event)
    return event


def rollback(mem):
    stack = mem.get("versions", [])
    if not stack:
        raise ValueError("no previous release")
    prev = stack.pop()
    for key in ("ops", "pool"):
        mem.put(key, prev[key])
    mem.put("versions", stack)
    return mem.record("rollback", dict(remaining=len(stack)))


def audit(mem, suite, budget):
    stack = mem.get("versions", [])
    if not stack or not suite:
        raise ValueError("release and suite required")
    w = mem.get("theta", {})
    if any(
        trial(p, mem.get("ops"), w, budget) < trial(p, stack[-1]["ops"], w, budget)
        for p in suite
    ):
        return dict(rollback=rollback(mem))
    return dict(regression=False)


def benchmark(mem, cases, external=None, budget=200):
    from .kernel import check_witness

    seen = mem.history("training", -1)
    trained = [r["problem"] for r in seen]
    for kind in ["evolution", "policy_guard"]:
        for e in mem.history(kind, -1):
            trained.extend(e["suite"])
    if any(not p.get("family") for p in trained):
        raise ValueError("label all training and validation families before evaluation")
    shapes = {family(p) for p in trained}
    groups = {p.get("family") for p in trained}
    groups.update(e["problem"]["family"] for e in mem.history("horn_training", -1))
    if any(
        not p.get("family") or p["family"] in groups or family(p) in shapes
        for p in cases
    ):
        raise ValueError("family leakage")
    if not cases:
        raise ValueError("empty evaluation")
    w = mem.get("theta", {})
    ops = mem.get("ops", {})
    rows = []
    known_pairs = set()
    for o in ops.values():
        seq = [x[0] for x in o["trace"]]
        known_pairs.update(zip(seq, seq[1:]))
    for p in cases:
        key = digest(p)
        for arm in [
            "A",
            "B",
            "C",
            "D",
            "no_policy",
            "no_macros",
            "forward_only",
            "no_normalization",
        ]:
            if arm in ("A", "B"):
                r = (external or {}).get(arm, {}).get(key)
                if r is None:
                    rows.append(dict(case=key, arm=arm, status="missing"))
                    continue
            else:
                r = search(
                    p,
                    {} if arm in ("C", "no_macros") else ops,
                    {} if arm in ("C", "no_policy") else w,
                    budget,
                    reverse=arm != "forward_only",
                    normalize=arm != "no_normalization",
                )
            try:
                cert = r["certificate"]
                valid = len(cert) == 2 and verify(p, cert)
            except (KeyError, IndexError, ValueError, TypeError):
                valid = False
            route = [a for side, a in r.get("route", [])]
            wtn = r.get("witness")
            d = p["domain"]
            refuted = check_witness(p, wtn)
            pairs = set()
            if valid:
                for branch in cert:
                    names = [a for a, path in branch]
                    pairs.update(zip(names, names[1:]))
            solved = bool(valid or refuted)
            rows.append(
                dict(
                    case=key,
                    arm=arm,
                    status=r.get("status"),
                    valid=valid,
                    solved=solved,
                    expanded=r.get("expanded"),
                    tokens=r.get("tokens"),
                    intermediate_steps=sum(map(len, cert)) - sum(bool(x) for x in cert)
                    if valid
                    else None,
                    transferred=valid
                    and any(a in ops and ops[a]["source"] != d for a in route),
                    composition=len(set(route)) if valid else None,
                    invariant=r.get("invariant") if refuted else None,
                    unseen_pairs=len(pairs - known_pairs) if valid else None,
                )
            )
    summary = {}
    solved_rate = {}
    for arm in {x["arm"] for x in rows}:
        items = [x for x in rows if x["arm"] == arm and x["status"] != "missing"]
        if items:
            summary[arm] = sum(x["valid"] for x in items) / len(items)
        if items:
            solved_rate[arm] = sum(x["solved"] for x in items) / len(items)
    return dict(
        solve_rate=solved_rate,
        rows=rows,
        proof_rate=summary,
        model=digest([w, ops]),
        budget=budget,
    )


def guard_policy(mem, before, suite, budget):
    """Retain new weights only when they preserve the validation frontier."""
    ops = mem.get("ops", {})
    after = mem.get("theta", {})
    results = [
        (trial(p, ops, before, budget), trial(p, ops, after, budget)) for p in suite
    ]
    regressed = any(a > b for a, b in results)
    mem.record(
        "policy_guard",
        dict(
            previous=before,
            candidate=after,
            reverted=regressed,
            scores=results,
            suite=suite,
        ),
    )
    if regressed:
        mem.put("theta", before)
    return not regressed

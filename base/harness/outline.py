"""Ground compositional proof outlines with explicit reviewed translations."""
import re

from .store import dump, require, sha


def ids(xs, limit):
    require(isinstance(xs, list) and len(xs) <= limit and
            all(isinstance(x, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", x) for x in xs) and
            len(xs) == len(set(xs)), "invalid identifiers")
    return xs


def text(x, length):
    require(isinstance(x, str) and 0 < len(x.strip()) <= length, "invalid statement description")
    return x


def snapshot(s, events, request):
    require(s.get("target") and events, "lock target first")
    require(set(request) == {"scope", "symbols", "assumptions", "goal", "reviews"},
            "expected scope, symbols, assumptions, goal and reviews")
    require(len(dump(request).encode()) <= 80_000, "outline request too large")
    symbols = request["symbols"]
    require(isinstance(symbols, dict) and 1 <= len(symbols) <= 80, "invalid symbol table")
    ids(list(symbols), 80)
    for value in symbols.values():
        text(value, 1200)
    ass = ids(request["assumptions"], 16)
    goal = ids([request["goal"]], 1)[0]
    require(set(ass + [goal]) <= symbols.keys(), "unknown outline symbol")
    interpretation = {"target": sha(s["target"]), "scope": text(request["scope"], 2000), "symbols": symbols}
    lock = sha(interpretation)
    rules = []
    omitted = []
    for rid in ids(request["reviews"], 32):
        rec = s.get("m:" + rid, {})
        if (rec.get("kind") != "outline-rule" or rec.get("status") != "audited" or
                rec.get("scope") != {"outline": lock} or
                any(s.get("m:" + d, {}).get("status") not in {"audited", "verified"}
                    for d in rec.get("deps", []))):
            omitted.append(rid)
            continue
        claim = rec["claim"]
        require(isinstance(claim, dict) and
                set(claim) in ({"premises", "conclusion"}, {"premises", "cases"}), "unsupported rule")
        pre = ids(claim["premises"], 8)
        cases = "cases" in claim
        out = ids(claim["cases"] if cases else [claim["conclusion"]], 6)
        require(len(out) >= (2 if cases else 1) and set(pre + out) <= symbols.keys(), "unknown rule symbol")
        rules.append(dict(id=rid, hash=sha(rec), pre=pre, out=out, cases=cases))
    return {"interpretation": interpretation, "lock": lock, "assumptions": ass, "goal": goal,
            "rules": rules, "excluded_reviews": omitted, "head": events[-1]["id"]}


def closure(assumptions, rules):
    derived = {a: None for a in assumptions}
    while True:
        n = len(derived)
        for r in rules:
            if not r["cases"] and r["out"][0] not in derived and all(p in derived for p in r["pre"]):
                derived[r["out"][0]] = r
        if len(derived) == n:
            return derived


def trace(have, wanted):
    used = set()

    def visit(atom):
        r = have.get(atom)
        if r is not None and r["id"] not in used:
            used.add(r["id"])
            for p in r["pre"]:
                visit(p)

    for a in wanted:
        visit(a)
    return used


def atom(a):
    return ["atom", a]


def combine(op, xs):
    if len(xs) == 1:
        return xs[0]
    m = len(xs) // 2
    return [op, combine(op, xs[:m]), combine(op, xs[m:])]


def encode_rule(r):
    conclusion = combine("or", [atom(x) for x in r["out"]])
    return ["imp", combine("and", [atom(x) for x in r["pre"]]), conclusion] if r["pre"] else conclusion


def missing(have, goal, rules):
    return [{"review": r["id"], "needs": [a for a in r["pre"] if a not in have]}
            for r in rules if not r["cases"] and r["out"] == [goal]]


def solve(s, search, verify):
    ass, goal, rules = s["assumptions"], s["goal"], s["rules"]
    have = closure(ass, rules)
    result = {k: s[k] for k in ("interpretation", "lock", "assumptions", "goal", "excluded_reviews", "head")}
    result.update(status="open", closes_target=False, proved_original=False, available=sorted(have))
    used = None
    if goal in have:
        used = trace(have, [goal])
    else:
        diagrams = []
        for r in rules:
            if not r["cases"]:
                continue
            if not all(p in have for p in r["pre"]):
                diagrams.append({"review": r["id"], "missing_exhaustiveness_premises": [p for p in r["pre"] if p not in have]})
                continue
            branches = [(a, closure([*ass, a], rules)) for a in r["out"]]
            diagrams.append({"review": r["id"], "open_cases": [a for a, env in branches if goal not in env]})
            if all(goal in env for _, env in branches):
                used = {r["id"]} | trace(have, r["pre"])
                for _, env in branches:
                    used |= trace(env, [goal])
                result["case_split"] = {"review": r["id"], "cases": r["out"]}
                break
        if used is None:
            result.update(blockers=missing(have, goal, rules), attempted_splits=diagrams)
            return result
    selected = [r for r in rules if r["id"] in used]
    problem = {"assumptions": [atom(a) for a in ass] + [encode_rule(r) for r in selected],
               "goal": atom(goal), "logic": "intuitionistic"}
    result.update(review_support={r["id"]: r["hash"] for r in selected},
                  conditional_on="Declared hypotheses and the mathematical truth of the cited reviewed translations.",
                  encoded_problem=problem)
    report = search(problem, steps=500)
    cert = report.get("certificate")
    if cert and verify(problem, cert).get("valid"):
        result.update(status="checked_outline", encoded_certificate=cert)
    else:
        result.update(status="kernel_incomplete", kernel_status=report.get("status"))
    return result

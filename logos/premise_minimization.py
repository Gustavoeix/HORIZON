"""Replayable premise minimization and counterfactuals for finite ground Horn logic.

This service has no authority to certify natural-language/formal equivalence.
All labels denote propositional atoms, not formulas silently assumed as axioms.
"""
from collections import defaultdict, deque

SCOPE = "ground positive Horn consequence with the explicitly submitted rules"


def parse(spec):
    if not isinstance(spec, dict) or set(spec) != {"facts", "rules", "goal"}:
        raise ValueError("expected facts, rules and goal")
    def atom(value):
        if type(value) is not str or not value or len(value) > 96:
            raise ValueError("expected bounded atom label")
        return value
    def atoms(value, bound):
        if type(value) is not list or len(value) > bound:
            raise ValueError("bounded list of atoms")
        a = tuple(atom(v) for v in value)
        if len(set(a)) != len(a):
            raise ValueError("duplicate atom")
        return a
    facts = atoms(spec["facts"], 32)
    goal = atom(spec["goal"])
    if type(spec["rules"]) is not list or len(spec["rules"]) > 256:
        raise ValueError("bounded Horn rule list")
    rules = []
    for rule in spec["rules"]:
        if type(rule) is not dict or set(rule) != {"if", "then"}:
            raise ValueError("one explicit Horn rule")
        rules.append((atoms(rule["if"], 16), atom(rule["then"])))
    return facts, tuple(rules), goal


def _budget(budget):
    if type(budget) is not int or not 1 <= budget <= 100000:
        raise ValueError("work budget must be an integer in [1, 100000]")
    return budget


def _closure(facts, rules):
    known = set(facts)
    queue = deque(facts)
    remaining = []
    triggers = defaultdict(list)
    steps = []
    def add(index, head):
        if head not in known:
            known.add(head)
            queue.append(head)
            steps.append(index)
    for i, (premises, head) in enumerate(rules):
        remaining.append(len(premises))
        for p in premises:
            triggers[p].append(i)
        if not premises:
            add(i, head)
    while queue:
        for i in triggers[queue.popleft()]:
            remaining[i] -= 1
            if remaining[i] == 0:
                add(i, rules[i][1])
    return known, steps


def solve(spec, budget=100000):
    facts, rules, goal = parse(spec)
    budget = _budget(budget)
    reservation = (1 + 2 * len(facts)) * (1 + len(facts) + sum(1 + len(p) for p, _ in rules))
    if reservation > budget:
        return dict(status="open", scope=SCOPE, obligation="insufficient conservative work reservation")
    closed, _ = _closure(facts, rules)
    if goal not in closed:
        cert = dict(kind="countermodel", model=sorted(closed))
    else:
        retained = list(facts)
        for f in facts:
            candidate = [x for x in retained if x != f]
            if goal in _closure(candidate, rules)[0]:
                retained = candidate
        _, order = _closure(retained, rules)
        # Keep only rules in the dependency slice reaching the goal.
        needed = {goal} - set(retained)
        proof = []
        for i in reversed(order):
            premises, head = rules[i]
            if head in needed:
                proof.append(i)
                needed.remove(head)
                needed.update(set(premises) - set(retained))
        cert = dict(kind="minimal", retained=retained, proof=list(reversed(proof)),
                    deletions={f: sorted(_closure([x for x in retained if x != f], rules)[0])
                               for f in retained})
    result = verify(spec, cert)
    if result not in ("proved", "refuted"):
        raise AssertionError("independent premise replay failed")
    return dict(status=result, scope=SCOPE, certificate=cert, reserved_work=reservation,
                minimality="inclusion, not minimum cardinality" if result == "proved" else None)


def verify(spec, cert):
    facts, rules, goal = parse(spec)
    atoms = set(facts) | {goal} | {x for p, q in rules for x in (*p, q)}
    def model(raw, bases):
        if type(raw) is not list or len(raw) > len(atoms) or any(type(v) is not str for v in raw):
            return False
        m = set(raw)
        return (len(m) == len(raw) and m <= atoms and set(bases) <= m and goal not in m
                and all(q in m or not set(p) <= m for p, q in rules))
    if type(cert) is not dict:
        return "rejected"
    if set(cert) == {"kind", "model"} and cert["kind"] == "countermodel":
        return "refuted" if model(cert["model"], facts) else "rejected"
    if set(cert) != {"kind", "retained", "proof", "deletions"} or cert["kind"] != "minimal":
        return "rejected"
    r, proof, deletions = cert["retained"], cert["proof"], cert["deletions"]
    if (type(r) is not list or len(r) > len(facts) or any(type(x) is not str for x in r)
            or len(set(r)) != len(r) or not set(r) <= set(facts) or type(deletions) is not dict
            or set(deletions) != set(r) or type(proof) is not list or len(proof) > len(rules)):
        return "rejected"
    known = set(r)
    for i in proof:
        if type(i) is not int or not 0 <= i < len(rules):
            return "rejected"
        args, head = rules[i]
        if not all(p in known for p in args) or head in known:
            return "rejected"
        known.add(head)
    if goal not in known or any(not model(deletions[f], set(r) - {f}) for f in r):
        return "rejected"
    return "proved"

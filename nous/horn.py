"""Positive, function-free Horn reasoning. All constants are rigid."""

from .core import digest, probabilities, update


def atom(x, variables=False):
    if (
        not isinstance(x, (tuple, list))
        or not x
        or any(not isinstance(a, str) or not a for a in x)
    ):
        raise ValueError("atom")
    if x[0].startswith("?") or (not variables and any(a.startswith("?") for a in x)):
        raise ValueError("ground atom required")
    return tuple(x)


def rules(p):
    out = {}
    for k, r in p["rules"].items():
        body = [atom(a, True) for a in r["if"]]
        head = atom(r["then"], True)
        if not body or any(
            x.startswith("?") and not any(x in a for a in body) for x in head
        ):
            raise ValueError("unsafe rule")
        out[k] = (body, head)
    return out


def join(body, known, env=None, parents=()):
    if not body:
        yield env, parents
        return
    for fact in known.get(body[0][0], ()):
        if len(fact) != len(body[0]):
            continue
        d = dict(env or {})
        if all(
            (d.setdefault(v, x) if v.startswith("?") else v) == x
            for v, x in zip(body[0], fact)
        ):
            yield from join(body[1:], known, d, parents + (fact,))


def instantiate(a, d):
    return tuple(d.get(x, x) for x in a)


def check(p, proof):
    laws = rules(p)
    known = set(map(atom, p["facts"]))
    for node in proof:
        parents = list(map(atom, node["parents"]))
        conclusion = atom(node["fact"])
        body, head = laws[node["rule"]]
        if (
            len(parents) != len(body)
            or not set(parents) <= known
            or conclusion in known
        ):
            return False
        d = {}
        for a, b in zip(body, parents):
            if len(a) != len(b):
                return False
            for v, x in zip(a, b):
                if v.startswith("?"):
                    if d.setdefault(v, x) != x:
                        return False
                elif v != x:
                    return False
        if instantiate(head, d) != conclusion:
            return False
        known.add(conclusion)
    return atom(p["goal"]) in known


def schema(body, head):
    names = {}
    pred = {}

    def form(a):
        return [pred.setdefault(a[0], len(pred))] + [
            names.setdefault(x, len(names)) if x.startswith("?") else ("const", x)
            for x in a[1:]
        ]

    return "horn-" + digest([form(x) for x in body + [head]])[:16]


def solve(mem, p, budget=100, train=False):
    laws = rules(p)
    goal = atom(p["goal"])
    relevant = {goal[0]}
    # Backward predicate closure discards unrelated implications.
    while True:
        more = {
            a[0] for body, head in laws.values() if head[0] in relevant for a in body
        }
        if more <= relevant:
            break
        relevant |= more
    facts = set(map(atom, p["facts"]))
    derived = {}
    theta = mem.get("theta", {})
    observations = []
    exhausted = False
    while goal not in facts and len(derived) < budget:
        index = {}
        for a in sorted(facts):
            index.setdefault(a[0], []).append(a)
        options = {}
        for k, (body, head) in laws.items():
            if head[0] not in relevant:
                continue
            for env, parents in join(body, index):
                new = instantiate(head, env)
                if new not in facts:
                    key = schema(body, head)
                    options.setdefault(key, []).append((new, k, parents))
        if not options:
            exhausted = True
            break
        s = [
            "horn",
            "arity:" + str(len(goal) - 1),
            "predicates:" + str(len(relevant)),
            "branch:" + str(len(options)),
        ]
        pi = probabilities(theta, s, options)
        key = max(options, key=lambda a: (any(x[0] == goal for x in options[a]), pi[a]))
        new, k, parents = max(
            options[key], key=lambda x: sum(i == j for i, j in zip(x[0], goal))
        )
        derived[new] = dict(fact=new, rule=k, parents=parents)
        facts.add(new)
        observations.append((s, sorted(options), key, new))
    used = {goal}
    for a, node in reversed(list(derived.items())):
        if a in used:
            used.update(node["parents"])
    proof = [node for a, node in derived.items() if a in used]
    win = goal in facts
    if win and not check(p, proof):
        raise ArithmeticError("invalid Horn proof")
    if train:
        for s, actions, key, a in observations:
            reward = 1 if win and a in used else -0.1
            update(theta, s, actions, key, reward)
            mem.record("experience", (s, actions, key, reward))
        mem.put("theta", theta)
        mem.record("horn_training", dict(problem=p, proved=win))
    return dict(
        status="proved" if win else "open",
        proof=proof,
        expanded=len(derived),
        saturated=exhausted,
        frontier=[] if win else sorted(facts),
    )

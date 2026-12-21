"""DIANOIA, HEURISTIKE, PHRONESIS and SOPHIA."""

import hashlib
import json
import math
import random
import sqlite3

from .logic import (
    DOMAINS,
    counterexample,
    decompose,
    extract,
    freeze,
    moves,
    nodes,
    term,
    verify,
)


def dump(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


def digest(v):
    return hashlib.sha256(dump(v).encode()).hexdigest()


class Memory:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=30)
        self.db.execute(
            "create table if not exists state (key text primary key,value text)"
        )
        self.db.execute(
            "create table if not exists events (id integer primary key,kind text,data text)"
        )

    def get(self, k, default=None):
        row = self.db.execute("select value from state where key=?", (k,)).fetchone()
        return default if row is None else json.loads(row[0])

    def put(self, k, v):
        self.db.execute("insert or replace into state values(?,?)", (k, dump(v)))

    def record(self, k, v):
        return self.db.execute(
            "insert into events(kind,data) values(?,?)", (k, dump(v))
        ).lastrowid

    def history(self, k, n=100):
        return [
            json.loads(r[0])
            for r in self.db.execute(
                "select data from events where kind=? order by id desc limit ?", (k, n)
            )
        ]

    def counts(self):
        return dict(self.db.execute("select kind,count(*) from events group by kind"))


def library(ops):
    return tuple(
        (
            k,
            freeze(o["pattern"]),
            freeze(o["result"]),
            tuple(o["requires"]),
            freeze(o["trace"]),
        )
        for k, o in sorted(ops.items())
    )


def context(t, goal, d):
    ns = list(nodes(t))
    g = list(nodes(goal))
    return [
        "bias",
        d,
        "laws:" + DOMAINS[d],
        "unit:" + str(any(x == "e" for p, x in ns)),
        "size:" + str(len(ns) > len(g)),
        "depth:" + str(max(len(p) for p, x in ns) // 2),
        "repeat:" + str(len(set(x for p, x in ns)) < len(ns)),
    ]


def probabilities(w, s, actions):
    scores = {a: sum(w.get(a + "|" + f, 0) for f in s) for a in actions}
    peak = max(scores.values())
    ex = {a: math.exp(v - peak) for a, v in scores.items()}
    total = sum(ex.values())
    return {a: v / total for a, v in ex.items()}


def update(w, s, actions, chosen, reward, rate=0.15):
    for a, p in probabilities(w, s, actions).items():
        for f in s:
            key = a + "|" + f
            w[key] = 0.999 * w.get(key, 0) + rate * reward * ((a == chosen) - p) / len(
                s
            )


def distance(t, g):
    a = dict(nodes(t))
    b = dict(nodes(g))
    return sum(a.get(p) != b.get(p) for p in a.keys() | b.keys())


def search(
    problem,
    ops=None,
    w=None,
    budget=200,
    seed=0,
    reverse=True,
    explore=0,
    disabled=(),
    normalize=True,
):
    d = problem["domain"]
    l, r = map(term, (problem["lhs"], problem["rhs"]))
    if d not in DOMAINS:
        raise ValueError("domain")
    witness = counterexample(l, r, d)
    if witness:
        from .kernel import check_witness

        if not check_witness(problem, witness):
            raise ArithmeticError("witness")
        return dict(
            status="refuted",
            witness=witness,
            expanded=0,
            attempts=[],
            invariant="support"
            if d in ("union", "max")
            else "order"
            if d == "words"
            else "multiplicity",
        )
    lib = library(ops or {})
    rng = random.Random(seed)
    init = (l, r)
    queue = [(0, init)]
    paths = {init: (((), ()), [], [])}
    attempts = []
    expanded = 0
    best = init
    stale = 0
    while queue:
        # Alternate best-first and shallow search when progress stalls.
        if normalize and reverse and not disabled and stale >= 6:
            from .normal import reconstruct

            proof = reconstruct(problem)
            cost = sum(map(len, proof)) if proof else 0
            if proof and expanded + cost <= budget:
                graph = decompose(problem, proof)
                return dict(
                    status="proved",
                    certificate=proof,
                    route=[(0, "normalize")],
                    expert=[],
                    attempts=attempts,
                    expanded=expanded + cost,
                    graph=graph,
                )
            normalize = False
        idx = min(
            range(len(queue)),
            key=lambda i: len(paths[queue[i][1]][1]) if stale >= 6 else queue[i][0],
        )
        _, pair = queue.pop(idx)
        cert, route, expert = paths[pair]
        if pair[0] == pair[1]:
            if not verify(problem, cert):
                raise ArithmeticError("certificate")
            return dict(
                status="proved",
                certificate=cert,
                route=route,
                expert=expert,
                attempts=attempts,
                expanded=expanded,
                graph=decompose(problem, cert),
            )
        if expanded >= budget:
            break
        expanded += 1
        stale = (stale + 1) % 7
        for side in range(2 if reverse else 1):
            t, g = pair[side], pair[1 - side]
            s = context(t, g, d)
            choices = [x for x in moves(t, d, lib) if x[0] not in disabled]
            if not choices:
                continue
            actions = sorted({a for a, v, tr in choices})
            probs = probabilities(w or {}, s, actions)
            for a, v, tr in choices:
                nxt = (g, v) if side else (v, g)
                obs = (s, actions, a)
                if nxt in paths:
                    attempts.append((*obs, -0.15))
                    continue
                delta = distance(t, g) - distance(v, g)
                attempts.append((*obs, 1 if v == g else 0.2 if delta > 0 else -0.05))
                if distance(v, g) < distance(*best):
                    best = nxt
                    stale = 0
                c = list(cert)
                c[side] += tr
                paths[nxt] = (tuple(c), route + [(side, a)], expert + [obs])
                score = (
                    distance(v, g)
                    + 0.6 * len(route)
                    - 3 * probs[a]
                    - explore * rng.random()
                )
                queue.append((-1e9 if v == g else score, nxt))
    return dict(
        status="open",
        expanded=expanded,
        attempts=attempts,
        obligation=best,
        partial=paths[best][0],
    )


def learn(mem, problem, result, seed=0):
    w = mem.get("theta", {})
    ops = mem.get("ops", {})
    pool = mem.get("pool", {})
    rng = random.Random(seed)
    old = mem.history("experience", 500)
    for obs in rng.sample(old, min(len(old), 16)):
        update(w, *obs, rate=0.05)
    for obs in result["attempts"]:
        update(w, *obs, rate=0.025)
        mem.record("experience", obs)
    if result["status"] == "proved":
        if not verify(problem, result["certificate"]):
            raise ValueError("invalid")
        for obs in result["expert"]:
            update(w, *obs, 1)
            mem.record("experience", (*obs, 1))
        for op in extract(problem, result["certificate"]):
            key = "macro-" + digest([op["pattern"], op["result"], op["trace"]])[:20]
            if key not in ops:
                pool[key] = op
    elif result["status"] == "open":
        mem.record("gap", dict(problem=problem, obligation=result["obligation"]))
    else:
        mem.record("counterexample", dict(problem=problem, witness=result["witness"]))
    mem.put("theta", w)
    mem.put("pool", pool)
    mem.record("training", dict(problem=problem, status=result["status"], seed=seed))


def reuse_refutation(mem, p):
    """Transport an assignment to new generators, then evaluate the new identity."""
    from .kernel import check_witness

    def names(problem):
        return list(
            dict.fromkeys(
                v
                for side in ("lhs", "rhs")
                for path, v in nodes(term(problem[side]))
                if isinstance(v, str) and v != "e"
            )
        )

    target = names(p)
    for record in mem.history("counterexample"):
        old = record["problem"]
        if old["domain"] != p["domain"]:
            continue
        source = names(old)
        if len(source) != len(target):
            continue
        env = {x: record["witness"][y] for x, y in zip(target, source)}
        if check_witness(p, env):
            return dict(
                status="refuted", witness=env, expanded=0, attempts=[], reused=True
            )


def meta_choice(mem, p):
    """Contextual UCB over exploration scales for expert iteration."""
    state = context(term(p["lhs"]), term(p["rhs"]), p["domain"])
    key = "meta:" + digest(state)
    stats = mem.get(key, [[0, 0] for _ in range(3)])
    total = sum(n for n, value in stats)

    def ucb(i):
        n, value = stats[i]
        return value / n + math.sqrt(2 * math.log(1 + total) / n) if n else float("inf")

    arm = max(range(3), key=ucb)
    return key, stats, arm


def cycle(mem, p, budget=200, seed=0, train=True, demonstration=None):
    if demonstration is None:
        key, stats, arm = meta_choice(mem, p)
        r = reuse_refutation(mem, p) or search(
            p,
            mem.get("ops"),
            mem.get("theta"),
            budget,
            seed,
            explore=(0.0, 0.3, 1.25)[arm] if train else 0,
        )
    else:
        graph = decompose(p, demonstration)
        expert = []
        for n in graph["nodes"]:
            goal = term(p["rhs" if n["side"] == "lhs" else "lhs"])
            acts = sorted(
                {a for a, v, tr in moves(n["before"], p["domain"], ())} | {n["axiom"]}
            )
            expert.append((context(n["before"], goal, p["domain"]), acts, n["axiom"]))
        r = dict(
            status="proved",
            certificate=demonstration,
            graph=graph,
            attempts=[],
            expert=expert,
            expanded=0,
        )
    if train:
        if demonstration is None and r["status"] != "refuted":
            rollout(mem, p, min(budget, 2 * len(list(nodes(term(p["lhs"]))))), seed)
        learn(mem, p, r, seed)
        if demonstration is None and r["status"] != "refuted":
            stats[arm][0] += 1
            stats[arm][1] += int(r["status"] == "proved") - r["expanded"] / max(
                1, budget
            )
            mem.put(key, stats)
            mem.record("meta", dict(context=key, arm=arm, statistics=stats))
    return {k: v for k, v in r.items() if k not in ("attempts", "expert")}


def rollout(mem, p, budget, seed):
    """On-policy episodic REINFORCE with a potential difference and terminal bonus."""
    w = mem.get("theta", {})
    lib = library(mem.get("ops", {}))
    rng = random.Random(seed)
    d = p["domain"]
    pair = [term(p["lhs"]), term(p["rhs"])]
    cert = [[], []]
    trajectory = []
    seen = set()
    while pair[0] != pair[1] and len(trajectory) < budget:
        options = []
        for i in (0, 1):
            choices = [
                x for x in moves(pair[i], d, lib) if (i, pair[i], x[1]) not in seen
            ]
            if choices:
                options.append((i, choices))
        if not options:
            break
        i, choices = rng.choice(options)
        t, g = pair[i], pair[1 - i]
        s = context(t, g, d)
        actions = sorted({x[0] for x in choices})
        pi = probabilities(w, s, actions)
        a = rng.choices(actions, list(pi.values()))[0]
        _, v, tr = rng.choice([x for x in choices if x[0] == a])
        seen.add((i, t, v))
        pair[i] = v
        cert[i].extend(tr)
        trajectory.append(
            (s, actions, a, 0.1 * (distance(t, g) - distance(v, g)) - 0.02)
        )
    won = verify(p, cert)
    value = 2 if won else -0.5
    original = w.copy()
    gradient = {}
    for s, actions, a, r in reversed(trajectory):
        value = r + 0.95 * value
        for b, prob in probabilities(original, s, actions).items():
            for f in s:
                key = b + "|" + f
                gradient[key] = gradient.get(key, 0) + value * ((a == b) - prob) / len(
                    s
                )
    for k, v in gradient.items():
        w[k] = w.get(k, 0) + 0.03 * v
    mem.put("theta", w)
    mem.record(
        "rollout",
        dict(success=won, length=len(trajectory), return_value=value, seed=seed),
    )
    return won

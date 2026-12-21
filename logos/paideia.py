"""Contextual Beta bandit. Reward is for audited closures only."""

from .morphe import key


def features(s, d):
    t = s.G[0]

    def shape(x):
        if isinstance(x, tuple):
            return [x[0], *(shape(y) for y in x[1:])]
        if type(x) == int:
            return "integer"
        return d.get("objects", {}).get(x, "symbol")

    return key(
        [
            shape(t),
            sorted(d.get("objects", {}).values()),
            d.get("signature", {}),
            [shape(h) for h in s.gamma],
            len(s.B),
            s.H[-1:],
            sorted(d.get("operators", [])),
        ]
    )


def learn(policy, event):
    from .structural_policy import observe

    # Historical events must still reproduce their historical model. Fresh
    # events have a closed schema; discard censored or merely partial attempts
    # before updating *any* weights, contextual counts, or trajectory tables.
    version = event.get("feedback_version")
    if version is not None:
        if version != 2:
            raise ValueError("unknown feedback schema")
        granted, cost = event["allowance"], event["cost"]
        if type(granted) is not int or type(cost) is not int or not 1 <= cost <= granted:
            raise ValueError("invalid feedback accounting")
        positive = (
            event["status"] in ("proved", "refuted", "maximum")
            and event["validity"] in ("E2", "E4")
            and not event["obligations"]
            and event["reward"] == 1
        )
        negative = (
            event["status"] == "open" and event.get("bounded_miss") is True
            and event["reward"] == 0
        )
        if not (positive or negative):
            return
    got_graph = "graph_encoding" in event
    if got_graph:
        from .graph_policy import observe as observe_graph
        observe_graph(policy, event)
    if event.get("search_policy_examples"):
        from .search_policy import observe as observe_search
        observe_search(policy, event)
    if event.get("proof_neural_rows"):
        from .proof_guidance import observe as observe_proof
        observe_proof(policy, event)
    observe(policy, event)
    trajectory(policy, event)
    network(policy, event["action"], event["encoding"], event["reward"])
    row = policy.setdefault(event["feature"], {}).setdefault(
        event["action"], [0, 0, 0.0]
    )
    row[0] += event["reward"]
    row[1] += 1
    row[2] += (event["seconds"] - row[2]) / row[1]


def replay(events):
    model = {}
    for e in events:
        if e["status"] != "sample_fit":
            learn(model, e)
    return model


def encode(s, d):
    """Bounded structural channel shared across different concrete expressions."""
    from math import log1p
    from .morphe import free

    terms = s.gamma + s.G

    def tree(t):
        if isinstance(t, tuple):
            yield t[0]
            for v in t[1:]:
                yield from tree(v)

    ops = [v for t in terms for v in tree(t)]
    return [
        1.0,
        *(
            min(1.0, log1p(n) / 4)
            for n in [
                len(ops),
                len(s.gamma),
                len(set().union(*(free(t) for t in terms))),
                len(s.B),
                len(s.D),
                len(s.H),
            ]
        ),
        *(
            float(op in ops)
            for op in ("implies", "eq", "forall", "exists", "and", "or", "mul", "le")
        ),
        float("Z" in d.get("objects", {}).values()),
    ]


def network(model, a, x, target=None):
    """One small tanh hidden layer per arm. Online log-loss gradient."""
    import math, random

    def dot(u, v):
        return sum(i * j for i, j in zip(u, v, strict=True))

    weights = model.get("neural", {}).get(a)
    if weights is None:
        if target is None:
            return 0.5
        rng = random.Random(a)
        weights = [[[rng.uniform(-0.2, 0.2) for _ in x] for _ in range(6)], [0.0] * 6]
        model.setdefault("neural", {})[a] = weights
    hidden, out = weights
    h = [math.tanh(dot(row, x)) for row in hidden]
    p = 1 / (1 + math.exp(-max(-30, min(30, dot(out, h)))))
    if target is not None:
        step = 0.04 * (target - p)
        for i, z in enumerate(h):
            for j, v in enumerate(x):
                hidden[i][j] += step * out[i] * (1 - z * z) * v
            out[i] += step * z
    return p


def group(a):
    if a in ("sat", "finite", "refute", "repairs"):
        return "model"
    if a in ("synth", "reuse", "invariant", "graph", "recurrence", "relations"):
        return "construct"
    if a in ("egraph", "ideal", "congruence"):
        return "algebra"
    return "logic"


def trajectory(model, e):
    """Learn discounted prefix values separately from direct verification credit."""
    if "prefix" not in e:
        return
    table = model.setdefault("trajectory", {})
    actions = e["prefix"]

    def observe(k, value):
        r = table.setdefault(key(k), [0.0, 0])
        r[1] += 1
        r[0] += (value - r[0]) / r[1]

    observe(["group", e["start"], group(e["action"])], e["reward"])
    observe(["state", e["feature"]], e["reward"])
    observe(["sequence", e["start"], actions], e["reward"])
    # Existing portfolios keep premises and goal unchanged between operators;
    # merely occurring before a verified closure is not evidence of usefulness.
    if e["reward"] and "feedback_version" not in e:
        for i in range(1, len(actions)):
            observe(["sequence", e["start"], actions[:i]], 0.8 ** (len(actions) - i))
    for lemma in e.get("used", []):
        observe(["lemma", lemma], 1)
    for lemma in e.get("blocked", []):
        observe(["lemma", lemma], 0)
    if e.get("transferred"):
        observe(["transfer", e["transferred"]], e["reward"])

"""Bounded typed syntax-DAG policy. Scores route operators; never certify results."""
from functools import lru_cache
from hashlib import blake2s
from math import exp, log1p, sqrt, tanh
from random import Random

from .morphe import binders, key, sort

KEY = "graph_policy_v1"
DIMS, VOCAB, ROLES = 12, 192, 8
MAX_NODES, MAX_EDGES, MAX_DEPTH = 160, 512, 32
MAX_RECORDS = 2048
# Edges: first operand, second operand, further operand, binder body,
# goal, premise, request-to-role aggregate, lexical alias.
R_L, R_R, R_ALL, R_BOUND, R_GOAL, R_PREM, R_ROOT, R_VAR = range(ROLES)
TARGETS = ("goal", "graph", "maps", "examples", "samples")


@lru_cache(maxsize=2048)
def _token(name):
    return int.from_bytes(blake2s(name.encode(), digest_size=4).digest(), "big") % VOCAB


def _type(t):
    return t if t in {"Z", "N", "Q", "R", "Bool"} else "Nominal"


class _TooLarge(Exception):
    pass


def encode(s, request, allowance):
    """Post-order typed DAG (de Bruijn bound variables, canonical free aliases).

    For discovery inputs only a typed task token is represented; raw graph
    vertices or transition maps are not yet encoded. Returns None at limits.
    """
    nodes, memo, symbols = [], {}, {}
    declarations = request.get("objects", {})
    signature = request.get("signature", {})
    edge_count = 0

    def add(label, arcs=(), nonce=None):
        nonlocal edge_count
        cache = (label, arcs, nonce)
        if cache in memo:
            return memo[cache]
        if len(nodes) >= MAX_NODES or edge_count + len(arcs) > MAX_EDGES:
            raise _TooLarge
        i = len(nodes)
        memo[cache] = i
        nodes.append([_token(label), [list(a) for a in arcs]])
        edge_count += len(arcs)
        return i

    def walk(t, env, depth):
        if depth > MAX_DEPTH:
            raise _TooLarge
        if type(t) is int:
            label = "zero" if not t else ("negative" if t < 0 else "positive") + str(min(abs(t).bit_length(), 8))
            return add("literal:Z:" + label, nonce=("literal", t))
        if type(t) is str:
            index = next((i for i, (symbol, _) in enumerate(env) if symbol == t), None)
            if index is not None:
                return add("bound:" + _type(env[index][1]) + ":" + str(index))
            alias = symbols.setdefault(t, len(symbols))
            kind = _type(declarations.get(t))
            type_node = add("free-type:" + kind)
            return add("free-index:" + str(min(alias, 12)), ((R_VAR, type_node),), alias)
        op = t[0]
        if op in binders:
            child = walk(t[3], ((t[1], t[2]),) + env, depth + 1)
            return add(op + ":" + _type(t[2]), ((R_BOUND, child),))
        children = tuple((R_L if i == 0 else R_R if i == 1 else R_ALL,
                          walk(child, env, depth + 1)) for i, child in enumerate(t[1:]))
        kind = _type(sort(t, {**declarations, **dict(reversed(env))}, signature))
        label = "call:" + str(len(children)) if op in signature else op
        # Preserve alias/equality relationships without treating literal names as signals.
        nonce = ("function", symbols.setdefault(("function", op), len(symbols))) if op in signature else None
        equal = len(children) == 2 and children[0][1] == children[1][1]
        return add(label + ":" + kind + (":diagonal" if equal else ""), children, nonce)

    if len(s.gamma) + len(s.G) > MAX_EDGES:
        return None
    try:
        task = next((kind for kind in TARGETS if kind in request), "other")
        if task == "goal":
            roots = [(R_GOAL, walk(t, (), 0)) for t in s.G]
            roots.extend((R_PREM, walk(t, (), 0)) for t in s.gamma)
        else:
            roots = []
        root = add("task:" + task, tuple(roots))
    except (_TooLarge, RecursionError):
        return None
    return {"nodes": nodes, "root": root, "budget": allowance}


def _validate(x):
    nodes, root, budget = x["nodes"], x["root"], x["budget"]
    if not 1 <= len(nodes) <= MAX_NODES or type(root) is not int or root != len(nodes) - 1:
        raise ValueError("graph encoding size")
    if type(budget) is not int or not 1 <= budget <= 100000:
        raise ValueError("graph encoding grant")
    edges = 0
    for i, (kind, arcs) in enumerate(nodes):
        if type(kind) is not int or not 0 <= kind < VOCAB:
            raise ValueError("graph encoding token")
        edges += len(arcs)
        if edges > MAX_EDGES:
            raise ValueError("graph encoding edges")
        for r, j in arcs:
            if type(r) is not int or type(j) is not int or not 0 <= r < ROLES or not 0 <= j < i:
                raise ValueError("graph encoding order")


@lru_cache(maxsize=VOCAB)
def _embedding(i):
    rng = Random("logos-graph-token:" + str(i))
    return tuple(rng.uniform(-.18, .18) for _ in range(DIMS))


def _new():
    return {"emb": {}, "rel": [[.7] * DIMS for _ in range(ROLES)],
            "heads": {}, "seen": [], "n": 0}


def _forward(m, x):
    states = []
    rel = m["rel"]
    for token, arcs in x["nodes"]:
        v = list(m["emb"].get(str(token), _embedding(token)))
        norm = max(1., sqrt(len(arcs)))
        for r, j in arcs:
            h = states[j]
            for k in range(DIMS):
                v[k] += rel[r][k] * h[k] / norm
        states.append([tanh(z) for z in v])
    return states, [
        .8 * states[x["root"]][k] + .2 * sum(a[k] for a in states) / len(states)
        for k in range(DIMS)
    ] + [log1p(x["budget"]) / 12., 1.]


def _output(weights, h):
    z = sum(a * b for a, b in zip(weights, h, strict=True))
    return 1. / (1. + exp(-max(-24., min(24., z))))


def scores(policy, x, names):
    """Output (success likelihood, expected log work, uncertainty, observations)."""
    model = policy.get(KEY)
    if model is None or x is None:
        return {}
    _, h = _forward(model, x)
    return {
        name: (_output(row["p"], h), _output(row["work"], h),
               sqrt((_output(row["p"], h) * (1 - _output(row["p"], h)) + .05)/(row["n"]+1)),
               row["n"])
        for name in names
        if (row := model["heads"].get(name))
    }


def observe(policy, event):
    """Deterministic joint success/value fit from canonical vetted events only."""
    x = event.get("graph_encoding")
    if event.get("feedback_version") != 2 or event.get("graph_version") != 1 or x is None:
        return
    _validate(x)
    if x["budget"] != event["allowance"]:
        raise ValueError("graph feedback grant mismatch")
    action = event["action"]
    # Repeating the identical structural experiment cannot inflate certainty.
    # Include the result and cost: distinct concrete instances may collide.
    config = event.get("graph_configuration", ())
    row_key = key([action, x, config, event["reward"], event["cost"]])
    m = policy.setdefault(KEY, _new())
    if row_key in m["seen"]:
        return
    m["seen"].append(row_key)
    if len(m["seen"]) > MAX_RECORDS:
        del m["seen"][0]
    if action not in m["heads"]:
        rng = Random("logos-graph-head:" + action)
        m["heads"][action] = {"p": [rng.uniform(-.08,.08) for _ in range(DIMS+2)],
                              "work":[0.]*(DIMS+2), "n":0}
    head = m["heads"][action]
    hs, h = _forward(m, x)
    p, work = _output(head["p"], h), _output(head["work"], h)
    tgt = log1p(event["cost"]) / 12.
    dp, dw = event["reward"] - p, .35 * (tgt - work)
    gradients = [dp*head["p"][k]+dw*head["work"][k] for k in range(DIMS)]
    rate = .12 / sqrt(1. + head["n"]/32.)
    for k, v in enumerate(h):
        head["p"][k] += rate * dp * v
        head["work"][k] += rate * dw * v
    buffers = [[.2*z/len(hs) for z in gradients] for _ in hs]
    for k, z in enumerate(gradients):
        buffers[x["root"]][k] += .8*z
    # Accumulate shared-edge gradients with frozen forward gates.
    rg = [[0.]*DIMS for _ in range(ROLES)]
    for i in range(len(hs)-1, -1, -1):
        token, arcs = x["nodes"][i]
        before = [a*(1-b*b) for a,b in zip(buffers[i],hs[i])]
        em = m["emb"].setdefault(str(token), list(_embedding(token)))
        norm = max(1., sqrt(len(arcs)))
        for k,z in enumerate(before):
            em[k] = max(-2., min(2., em[k] + rate*z))
        for r,j in arcs:
            for k,z in enumerate(before):
                rg[r][k] += z * hs[j][k] / norm
                buffers[j][k] += z * m["rel"][r][k] / norm
    for r in range(ROLES):
        for k in range(DIMS):
            m["rel"][r][k] = max(-1.35, min(1.35, m["rel"][r][k] + rate*rg[r][k]))
    head["n"] += 1
    m["n"] += 1

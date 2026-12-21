"""Advisory edge-value network trained on replayed search paths."""
from math import isfinite, tanh
from random import Random

KEY = "search_edge_policy_v1"
_WIDTH = 14
_HIDDEN = 8
_ACTIONS = frozenset((
    "given/refl", "contradiction", "focus", "cut", "not_intro", "exists_intro",
    "forall_elim", "intro", "choose", "split", "back", "forward", "project",
    "cases", "resolve", "induction", "forall_intro", "exists_elim", "bridge", "horn",
))


def _action(reason):
    return reason[0] if isinstance(reason, (tuple, list)) else reason


def _features(before, after):
    c, g = before[0]
    n = len(after)
    c1, g1 = after[0] if after else ((), None)
    op = g[0] if isinstance(g, tuple) else ""
    nxt = g1[0] if isinstance(g1, tuple) else ""
    return [1.0, min(len(c), 64) / 64, min(len(c1),64) / 64,
            min(len(before),16) / 16, min(n,16) / 16,
            float(n < len(before)), float(g in c), float(g1 in c1),
            float(op in ("forall","exists")),float(nxt in ("forall","exists")),
            float(op in ("and","or")),float(nxt in ("and","or")),
            float(op in ("implies","not")),float(nxt in ("implies","not"))]


def _new():
    rng = Random("logos.search.edge.1")
    return dict(rows=[[rng.uniform(-0.18,0.18) for _ in range(_WIDTH)]
                      for _ in range(_HIDDEN)], heads={})


def _predict(policy, action, x):
    h = [tanh(sum(w*z for w,z in zip(row,x,strict=True))) for row in policy["rows"]]
    head = policy["heads"][action]
    q = tanh(head["b"] + sum(w*z for w,z in zip(head["weights"],h,strict=True)))
    return h, head, q


def prior(policy, before, reason, after):
    action = _action(reason)
    if not policy or action not in policy.get("heads", {}):
        return 0.0
    _, head, q = _predict(policy, action, _features(before, after))
    return q * (head["n"] / (head["n"] + 8)) / 4


def examples(s, r):
    """Recheck against original hypotheses; public hints never create labels."""
    from .search import check, decode
    if not check(s, r):
        return []
    if "mixed" in r:
        from .mixed_search import replay
        n=len(r["mixed"])
        inds={j*(n-1)//11 for j in range(12)}
        outputs=[]
        for i,(active,focus,label,after) in enumerate(replay(s,r["mixed"])):
            action=_action(label[1]) if label[0]=="step" else label[0]
            if i in inds and action in _ACTIONS:
                focused=(active[focus],)+active[:focus]+active[focus+1:]
                x=_features(tuple((f[1],f[2]) for f in focused),tuple((f[1],f[2]) for f in after))
                outputs.append(dict(action=action,x=x,y=2.0/(1+n-i)-0.5))
        return outputs
    if "induction" in r:
        from .search_routes import induction_goals
        paths = list(zip(induction_goals(s), r["induction"], strict=True))
    else:
        paths = [(s, r["path"])]
    outputs = []
    take = 12 // len(paths)
    for state, path in paths:
        current = ((state.gamma, state.G[0]),)
        inds = {i * (len(path)-1) // max(1,take-1) for i in range(take)}
        for i, (why, target) in enumerate(path):
            target = decode(target)
            action = _action(why)
            if i in inds and action in _ACTIONS:
                # Distance to this validated proof end, not the true optimum.
                target_value = 2.0 / (1 + len(path) - i) - 0.5
                outputs.append(dict(action=action, x=_features(current,target), y=target_value))
            current = target
    return outputs


def observe(model, event):
    examples_ = event.get("search_policy_examples", ())
    if not examples_ or (event.get("status"),event.get("validity"),event.get("reward")) != ("proved","E4",1):
        return
    if len(examples_) > 12:
        raise ValueError("too many replayed edge examples")
    for e in examples_:
        a,x,y = e["action"], e["x"], e["y"]
        if (a not in _ACTIONS or len(x) != _WIDTH
            or not all(type(z) in (int,float) and isfinite(z) and 0 <= z <= 1 for z in x)
            or type(y) not in (int,float) or not isfinite(y) or not -0.5 <= y <= 0.5):
            raise ValueError("invalid replayed edge example")
    if KEY not in model:
        model[KEY] = _new()
    p = model[KEY]
    for e in examples_:
        a,x,y = e["action"], e["x"], e["y"]
        if a not in p["heads"]:
            p["heads"][a] = dict(b=0.0, weights=[0.0] * _HIDDEN, n=0)
        h,head,q = _predict(p,a,x)
        grad = 0.09 * (y-q) * (1-q*q) / (1+head["n"]/32)**0.5
        for j,z in enumerate(h):
            update = grad * head["weights"][j] * (1-z*z)
            for i, v in enumerate(x):
                p["rows"][j][i] += update * v
            head["weights"][j] += grad * z
        head["b"] += grad
        head["n"] += 1

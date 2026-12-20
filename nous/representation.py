"""Typed context normalization for the discovery adapter."""

from .core import digest


def scope(formula):
    variables = []
    free = set()

    def walk(t, env, path):
        if isinstance(t, str):
            if t not in env:
                free.add(t)
        elif isinstance(t, list) and t:
            if t[0] in ("forall", "exists") and len(t) == 4:
                tag, x, sort, body = t
                if not isinstance(x, str):
                    raise ValueError("binder must be a symbol")
                walk(sort, env, path + [2])
                variables.append(
                    dict(
                        quantifier=tag,
                        name=x,
                        domain=sort,
                        address=path,
                        outer=list(env),
                    )
                )
                walk(body, env + (x,), path + [3])
            else:
                for i, part in enumerate(t[1:], 1):
                    walk(part, env, path + [i])

    walk(formula, (), [])
    return dict(binders=variables, free=sorted(free))


def context_shape(goal, context):
    names = {}

    def general(t, env):
        if isinstance(t, str):
            if t in env:
                return ["bound", env[::-1].index(t)]
            return ["free", names.setdefault(t, len(names))]
        if not isinstance(t, list) or not t:
            return t
        if t[0] in ("forall", "exists") and len(t) == 4:
            return [t[0], general(t[2], env), general(t[3], env + (t[1],))]
        return [t[0]] + [general(x, env) for x in t[1:]]

    return digest([general(g, ()) for g in [goal] + context])


def analogy(goal, context, embedding):
    tags = {
        "subset",
        "member",
        "exists",
        "forall",
        "iff",
        "implies",
        "union",
        "intersection",
        "and",
        "or",
    }
    attrs = set()
    for role, expr in [("goal", goal)] + [("hypothesis", x) for x in context]:
        tag = (
            expr[0]
            if expr[0] in tags
            else "comparison"
            if expr[0] in ("eq", "lt", "le")
            else "opaque"
        )
        attrs.add("node/" + role + "/" + tag)
    features = [
        embedding["embedding"][a] for a in sorted(attrs) if a in embedding["embedding"]
    ]
    if not features:
        return []
    key = "".join("1" if sum(col) >= 0 else "0" for col in list(zip(*features))[:14])
    available = [x for x in embedding["neighborhoods"] if len(x) == len(key)]
    if not available:
        return []
    nearest = min(available, key=lambda x: sum(i != j for i, j in zip(key, x)))
    return dict(
        features=sorted(attrs),
        distance=sum(i != j for i, j in zip(key, nearest)),
        source_indices=embedding["neighborhoods"][nearest][:5],
        status="retrieval_only",
    )

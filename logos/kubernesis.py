from math import sqrt, log
from .paideia import features, encode, network


def rank(s, d, options, model):
    rows = model.get(features(s, d), {})

    from .morphe import key
    from .paideia import group

    table = model.get("trajectory", {})
    from dataclasses import replace

    initial = features(replace(s, H=(), B=(), D=(), K=()), d)

    def utility(op):
        wins, n, seconds = rows.get(op.name, [0, 0, 0])
        p = (wins + 1 + network(model, op.name, encode(s, d))) / (n + 3)
        bonus = sqrt(log(2 + sum(v[1] for v in rows.values())) / (1 + n))
        if op.name == "finite":
            from .aporia import space

            if space(s, d)[0] > d.get("budget", 128):
                p -= 0.2
        w = d.get("weights", {})
        return (
            p
            + 0.15 * table.get(key(["group", initial, group(op.name)]), [0])[0]
            + 0.25 * table.get(key(["sequence", initial, [*s.H, op.name]]), [0])[0]
            + w.get("explore", 0.1) * bonus
            - w.get("time", 0.2) * seconds
            - w.get("compute", 0.01) * op.estimate_cost(s)
            - w.get("risk", 0.1) * (1 - p)
            - w.get("tokens", 0.0001) * d.get("estimated_tokens", {}).get(op.name, 0)
        )

    return sorted(options, key=utility, reverse=True)

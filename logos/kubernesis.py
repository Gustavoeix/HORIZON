from math import sqrt, log
from .paideia import features, encode, network


def rank(s, d, options, model, budget=None, telemetry=None):
    rows = model.get(features(s, d), {})

    from .morphe import key
    from .paideia import group

    table = model.get("trajectory", {})
    from dataclasses import replace

    initial = features(replace(s, H=(), B=(), D=(), K=()), d)

    from .structural_policy import KEY, describe, prior
    enc = encode(s, d)
    struct = describe(s, d) if KEY in model and 'structural_policy' not in d.get('ablate', []) else None

    graph = {}
    if d.get("graph_policy") is True and "graph_policy" not in d.get("ablate", []):
        from .graph_policy import KEY as GRAPH, encode as dag, scores
        if GRAPH in model:
            graph = scores(model, dag(s, d, budget or d.get("budget",128)),
                           [o.name for o in options])
        if telemetry is not None:
            for a,(value,work,uncertainty,n) in graph.items():
                telemetry[a] = dict(success=value,log_work=work,uncertainty=uncertainty,observations=n)

    def utility(op):
        wins, n, seconds = rows.get(op.name, [0, 0, 0])
        learned = network(model, op.name, enc)
        if struct is not None:
            learned = prior(model, op.name, struct, learned)
        predicted_log_work, uncertainty = 0., 0.
        if op.name in graph:
            value, predicted_log_work, uncertainty, count = graph[op.name]
            learned = (count * value + 3 * learned) / (count + 3)
        p = (wins + 1 + learned) / (n + 3)
        bonus = sqrt(log(2 + sum(v[1] for v in rows.values())) / (1 + n))
        if op.name == "finite":
            from .aporia import space

            left = d.get("budget", 128) if budget is None else budget
            if space(s, d)[0] > left:
                p -= 0.2
        w = d.get("weights", {})
        return (
            p
            + 0.15 * table.get(key(["group", initial, group(op.name)]), [0])[0]
            + 0.25 * table.get(key(["sequence", initial, [*s.H, op.name]]), [0])[0]
            + w.get("explore", 0.1) * bonus
            - w.get("time", 0.2) * seconds
            - w.get("compute", 0.01) * op.estimate_cost(s)
            - w.get("graph_work", 0.08) * predicted_log_work
            + w.get("graph_uncertainty", 0.08) * uncertainty
            - w.get("risk", 0.1) * (1 - p)
            - w.get("tokens", 0.0001) * d.get("estimated_tokens", {}).get(op.name, 0)
        )

    return sorted(options, key=utility, reverse=True)

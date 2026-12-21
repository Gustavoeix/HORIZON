"""Experimental backward proof calculus. Formulas use explicit prefix notation."""

import gzip, json
from pathlib import Path
from .core import probabilities
from .deep_graph import load, OUT


def goals(action, g, p):
    """Each result is (new local assumptions, required conclusion)."""

    def unary(x):
        return [([], x)]

    def both(a, b):
        return [([], a), ([], b)]

    match action, g:
        case "hypothesis", _:
            if g not in p["context"]:
                raise ValueError("absent hypothesis")
            return []
        case "lemma" | "reduce", _:
            m = p["middle"]
            return [([], m), ([m], g)]
        case "define", _:
            name, value = p["name"], p["value"]
            if name in json.dumps([g, value, p.get("context", [])]):
                raise ValueError("fresh identifier required")

            def fold(t):
                if t == value:
                    return name
                if isinstance(t, list):
                    return [t[0]] + [fold(x) for x in t[1:]] if t else []
                return t

            folded = fold(g)
            if folded == g:
                raise ValueError("absent subexpression")
            return [
                ([], ["capture_free", name, value, g]),
                ([["definition", name, value]], folded),
            ]
        case "split", _:
            a = p["proposition"]
            return [([], ["decidable", a]), ([a], g), ([["not", a]], g)]
        case "contradict", _:
            return [([], ["stable", g]), ([["not", g]], ["false"])]
        case "branch", ["and", a, b]:
            return both(a, b)
        case "implies", ["implies", a, b]:
            return [([a], b)]
        case "iff", ["iff", a, b]:
            return both(["implies", a, b], ["implies", b, a])
        case "forall", ["forall", x, t, b]:
            return [([["fresh", x, t]], b)]
        case "exists", ["exists", x, t, b]:
            return both(
                ["typed", p["witness"], t],
                ["substitute_capture_free", b, x, p["witness"]],
            )
        case "fun_ext", ["eq", a, b]:
            return unary(["pointwise_eq", a, b])
        case "set_ext", ["eq", a, b]:
            return both(["subset", a, b], ["subset", b, a])
        case "antisymmetry", ["eq", a, b]:
            return [
                ([], ["partial_order", p["type"]]),
                ([], ["le", a, b]),
                ([], ["le", b, a]),
            ]
        case "congruence", ["eq", ["app", f, x], ["app", h, y]] if f == h:
            return unary(["eq", x, y])
        case "member_union", ["member", x, ["union", a, b]]:
            return unary(["or", ["member", x, a], ["member", x, b]])
        case "member_intersection", ["member", x, ["intersection", a, b]]:
            return both(["member", x, a], ["member", x, b])
        case "subset_intersection", ["subset", x, ["intersection", a, b]]:
            return both(["subset", x, a], ["subset", x, b])
        case "union_subset", ["subset", ["union", a, b], x]:
            return both(["subset", a, x], ["subset", b, x])
        case "adjunction", ["subset", ["image", f, a], b]:
            return unary(["subset", a, ["preimage", f, b]])
        case "pushforward", ["subset", ["image", f, a], ["image", h, b]] if f == h:
            return unary(["subset", a, b])
        case "pullback", ["subset", ["preimage", f, a], ["preimage", h, b]] if f == h:
            return unary(["subset", a, b])
        case "injective", ["eq", a, b]:
            f = p["map"]
            return both(["injective", f], ["eq", ["app", f, a], ["app", f, b]])
        case "compose_injections", ["injective", ["compose", f, h]]:
            return both(["injective", h], ["injective", f])
        case "strengthen", ["nat_induction", predicate, arg]:
            # Generalize a dependent argument before producing the step.
            lifted = ["forall_parameter", arg, predicate]
            return both(["at", lifted, 0], ["successor_step", lifted])
        case "descent", ["forall_nat", predicate]:
            return unary(
                ["forall_nat", ["implies", ["all_smaller", predicate], predicate]]
            )
        case "finite_induction", ["forall_finite", pred]:
            return both(["at", pred, ["empty"]], ["fresh_insert_step", pred])
        case "quotient", ["forall_quotient", q, pred]:
            return both(["surjective", q], ["forall_representatives", q, pred])
        case "compact_cover", ["finite_subcover", space, cover]:
            return [
                ([], ["compact", space]),
                ([], ["open_family", cover]),
                ([], ["covers", cover, space]),
            ]
        case "indicator", ["eq", ["indicator", a, f, x], ["app", h, y]] if (
            x == y and f == h
        ):
            return unary(["member", x, a])
        case "least", ["least_nat", predicate]:
            return unary(["exists_nat", predicate])
        case "choice", ["choose", predicate]:
            return unary(["exists_witness", predicate])
        case "maximum" | "minimum", [op, items, f] if op == action:
            if not items:
                raise ValueError("nonempty domain")
            scores = [(p["values"][i], i) for i in items]
            if not all(type(v) == int for v, i in scores):
                raise ValueError("integer scores required")
            best = (max if op == "maximum" else min)(scores, key=lambda t: t[0])[1]
            return both(
                ["table_represents", f, items, p["values"]],
                ["witness_in_domain", best, items],
            )
    raise ValueError("goal does not match schema")


def plan(request):
    folder = Path(__file__).resolve().parents[1] / OUT
    model = json.loads(gzip.decompress((folder / "model.json.gz").read_bytes()))
    if request["mode"] == "catalog":
        return model["catalog"]
    if request["mode"] == "program":
        from .deep_induction import instantiate

        programs = json.loads(
            gzip.decompress((folder / "programs.json.gz").read_bytes())
        )
        return instantiate(programs[request["id"]], request)
    if request["mode"] == "status":
        return json.loads((folder / "summary.json").read_bytes())
    if request["mode"] == "neighbors":
        representation = json.loads(
            gzip.decompress((folder / "representation.json.gz").read_bytes())
        )
        embedding = representation["embedding"]
        items = [embedding[x] for x in set(request["features"]) if x in embedding]
        if not items:
            return []
        key = "".join("1" if sum(col) >= 0 else "0" for col in list(zip(*items))[:14])
        return representation["neighborhoods"].get(key, [])
    if request["mode"] == "rank":
        from .deep_returns import vector

        costs = json.loads(gzip.decompress((folder / "cost.json.gz").read_bytes()))
        paths = {a: item["path"] for a, item in model["catalog"].items()}
        state = request["state"]
        options = request["applicable"]
        prior = rank(model, state, options)
        estimates = {
            a: sum(costs["values"].get(x, 0) for x in vector(state, options, a, paths))
            for a in prior
            if a in costs["support"]
        }
        return dict(
            policy=prior,
            estimated_cost=estimates,
            observations={a: costs["support"].get(a, 0) for a in prior},
        )
    pending = [(request.get("context", []), request["goal"])]
    log = []
    for step in request["steps"]:
        action = step["operator"]
        if action not in model["catalog"]:
            raise ValueError("operator unavailable")
        context, goal = pending.pop(step.get("index", 0))
        children = goals(action, goal, dict(step.get("params", {}), context=context))
        pending.extend((context + extra, g) for extra, g in children)
        log.append([action, goal, children])
    return dict(status="open", obligations=pending, derivation=log)


def rank(model, state, actions):
    paths = model["catalog"]
    options = [a for a in set(actions) if a in paths]
    scores = {}
    for a in options:
        score = 1.0
        path = paths[a]["path"]
        for i, item in enumerate(path):
            siblings = sorted(
                {
                    paths[b]["path"][i]
                    for b in options
                    if paths[b]["path"][:i] == path[:i]
                }
            )
            score *= probabilities(
                model["weights"], state + ["parent=" + str(path[:i])], siblings
            )[item]
        scores[a] = score
    return scores

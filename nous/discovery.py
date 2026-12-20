"""Unified conditional AND/OR planning for the native NOUS coordinator."""

import gzip, json, math
from functools import lru_cache
from .consolidate import ROOT, coarse, FAMILY
from .core import digest, probabilities, update, cycle
from .deep import goals, rank
from .deep_returns import vector
from .ground_rules import infer
from .grounding import propose, types
from .contracts import instantiate
from .ground_fit import bridges
from .poiesis import induction, validate_finite, concepts
from .horn import solve
from .semantic import dispatch_experimental


@lru_cache(None)
def artifact(name):
    return json.loads(gzip.decompress((ROOT / name).read_bytes()))


def symbols(t):
    if isinstance(t, list):
        for x in t:
            yield from symbols(x)
    elif isinstance(t, str):
        yield t


def substitute(term, x, value):
    if not isinstance(term, list):
        return value if term == x else term
    if not term:
        return []
    if term[0] in ("exists", "forall") and len(term) == 4:
        tag, y, sort, body = term
        sort = substitute(sort, x, value)
        if x == y:
            return [tag, y, sort, body]
        if y in set(symbols(value)):
            fresh = y + "_"
            while fresh in set(symbols([term, value, x])):
                fresh += "_"
            body = substitute(body, y, fresh)
            y = fresh
        return [tag, y, sort, substitute(body, x, value)]
    return [term[0]] + [substitute(a, x, value) for a in term[1:]]


def local_state(goal, ctx, blocked, previous):
    roots = {v[0] for v in [goal] + ctx if isinstance(v, list) and v}
    return sorted(
        ["root=" + r for r in roots]
        + [
            "type=Prop",
            "goals=1",
            "hypotheses=" + str(min(3, len(ctx))),
            "objects=" + str(min(4, sum(x[0] == "definition" for x in ctx))),
            "quantified=" + str(bool(roots & {"forall", "exists"})),
            "blocked=" + str(blocked),
            "dependencies=" + str(min(4, len(ctx))),
            "frontier=1",
            "nesting=" + str(bool(ctx)),
            "previous=" + previous,
        ]
    )


def strategies(g, ctx, data):
    params = data.get("params", {})
    for r in infer(g, ctx, params):
        if not r["unbound"]:
            yield r["operator"], [(ctx, x) for x in r["open"]], r["domain"]
    for r in instantiate(artifact("release/contracts.json.gz")["schemas"], g, ctx):
        yield r["operator"], [(ctx, x) for x in r["open"]], r["domain"]
    if g[0] == "forall" and len(g) == 4:
        _, x, sort, body = g
        y = "eigen"
        while y in set(symbols([g, ctx])):
            y += "_"
        yield (
            "forall",
            [(ctx + [["typed", y, sort]], substitute(body, x, y))],
            "fresh variable in local scope",
        )
    if g[0] == "exists" and len(g) == 4:
        _, x, sort, body = g
        witnesses = [
            v[1] for v in ctx if len(v) == 3 and v[0] == "typed" and v[2] == sort
        ]
        if "witness" in params:
            witnesses.append(params["witness"])
        for y in witnesses:
            yield (
                "exists",
                [(ctx, ["typed", y, sort]), (ctx, substitute(body, x, y))],
                "witness belongs to declared type",
            )
    for name in (
        "branch",
        "implies",
        "iff",
        "congruence",
        "member_union",
        "member_intersection",
        "subset_intersection",
        "union_subset",
        "strengthen",
        "descent",
        "finite_induction",
        "quotient",
        "compact_cover",
        "indicator",
        "least",
        "choice",
        "minimum",
        "maximum",
        "compose_injections",
        "set_ext",
        "fun_ext",
    ):
        if name in ("fun_ext", "set_ext") and data.get("equality_kind") != name:
            continue
        try:
            parts = goals(name, g, params)
        except (ValueError, KeyError):
            continue
        yield (
            name,
            [(ctx + extra, x) for extra, x in parts],
            "check types and interpretation of " + name,
        )
    # Build chains from actual premises; never insert a guessed lemma as a fact.
    facts = [x for x in ctx if len(x) == 3 and x[0] in ("eq", "subset", "lt", "le")]
    for lemma in bridges(facts):
        mid = lemma["conclusion"]
        if mid == g:
            yield "lemma", [], dict(conditions=lemma["open"], evidence=lemma["assume"])
        elif len(g) == 3 and mid[0] == g[0] and mid[1] == g[1] and mid[2] != g[1]:
            yield (
                "lemma",
                [(ctx, [g[0], mid[2], g[2]])],
                dict(
                    intermediate=mid, evidence=lemma["assume"], conditions=lemma["open"]
                ),
            )
    # Reverse transitivity at the target boundary.
    for op, x, y in facts:
        if len(g) == 3 and op == g[0] and g[2] == y and x != y and x != g[1]:
            yield (
                "reduce",
                [(ctx, [op, g[1], x])],
                dict(
                    via=x, evidence=[op, x, y], condition="transitive on common carrier"
                ),
            )


def order_choices(g, ctx, choices, learned, previous, blocked):
    ck = artifact("release/training.json.gz")
    model = dict(artifact("deep/model.json.gz"), weights=ck["fine"])
    paths = {a: item["path"] for a, item in model["catalog"].items()}
    costs = artifact("deep/cost.json.gz")
    state = local_state(g, ctx, blocked, previous)
    options = sorted({a for a, _, _ in choices})
    fine = rank(model, state, options)
    prior = probabilities(
        ck["coarse"], coarse(state, paths.get(previous, [previous])[0]), sorted(FAMILY)
    )
    local = probabilities(learned, state, options)

    def score(choice):
        a, parts, guard = choice
        family = paths.get(a, ["reverse"])[0]
        burden = sum(x not in c for c, x in parts)
        future = 0
        if a in costs["support"]:
            future = sum(
                costs["values"].get(k, 0) for k in vector(state, options, a, paths)
            )
        return (
            burden
            + 0.15 * math.tanh(future)
            - prior[family]
            - 0.3 * fine.get(a, 0)
            - 0.3 * local[a]
        )

    return sorted(choices, key=score), state


def converge(nodes):
    # Least fixed point. Circular supports cannot close an obligation.
    closed = {i for i, n in enumerate(nodes) if n["status"] == "given"}
    changed = True
    while changed:
        changed = False
        for i, n in enumerate(nodes):
            if i in closed:
                continue
            for edge in n["routes"]:
                if set(edge["needs"]) <= closed:
                    closed.add(i)
                    n.update(status="conditional", selected=edge)
                    changed = True
                    break
    residual = []
    guards = []
    seen = set()
    todo = [0]
    while todo:
        i = todo.pop()
        if i in seen:
            continue
        seen.add(i)
        n = nodes[i]
        if i not in closed:
            residual.append(i)
        elif "selected" in n:
            guards.append(n["selected"]["guard"])
            todo.extend(n["selected"]["needs"])
    if residual:
        residual = [
            i for i, n in enumerate(nodes) if i not in closed and not n["routes"]
        ] or residual
    return dict(status=nodes[0]["status"], open_nodes=residual, review=guards)


def plan(mem, d):
    g = d["goal"]
    ctx = d.get("context", [])
    if not all(isinstance(x, list) and x and isinstance(x[0], str) for x in [g] + ctx):
        raise ValueError("prefix formulas required")
    budget = d.get("budget", max(24, 4 * len(list(symbols([g, ctx])))))
    if type(budget) != int or budget < 1:
        raise ValueError("positive budget")
    learned = mem.get("discovery_policy", {})
    nodes = []
    ids = {}
    pending = []
    experiences = []

    def intern(c, x, previous):
        key = digest([c, x])
        if key not in ids:
            i = len(nodes)
            ids[key] = i
            # Given nodes bypass expansion, so check the context before closing.
            given = x in c and not types(c)["conflicts"]
            status = "given" if given else "open"
            nodes.append(dict(goal=x, context=c, status=status, routes=[]))
            if status == "open":
                pending.append((i, previous))
        return ids[key]

    intern(ctx, g, "start")
    expansions = 0
    while pending and expansions < budget:
        i, previous = pending.pop(0)
        node = nodes[i]
        x, c = node["goal"], node["context"]
        expansions += 1
        if not isinstance(x, list) or not x or not isinstance(x[0], str):
            node["obstacle"] = "unsupported goal shape"
            continue
        conflicts = types(c + [x])["conflicts"]
        if conflicts:
            node["obstacle"] = conflicts
            continue
        choices = []
        for a, parts, guard in strategies(x, c, d):
            if any(
                not isinstance(y, list) or not y or not isinstance(y[0], str)
                for local, y in parts
            ):
                continue
            if any(y == x and local == c for local, y in parts):
                continue
            if any(types(local + [y])["conflicts"] for local, y in parts):
                continue
            choices.append((a, parts, guard))
        if not choices:
            node["obstacle"] = "no matching transformation"
            continue
        ordered, state = order_choices(
            x,
            c,
            choices,
            learned,
            previous,
            bool(d.get("obstacles")) or len(choices) == 1,
        )
        costs = {}
        for a, parts, guard in ordered:
            deps = [intern(local, y, a) for local, y in parts]
            node["routes"].append(dict(operator=a, needs=deps, guard=guard))
            cost = sum(nodes[z]["status"] != "given" for z in set(deps))
            costs[a] = min(cost, costs.get(a, cost))
        if len(set(costs.values())) > 1:
            experiences.append((state, costs))
    result = converge(nodes)
    if d.get("adapt", True):
        for state, costs in experiences:
            best = min(costs.values())
            winners = [a for a, v in costs.items() if v == best]
            for a in winners:
                update(learned, state, sorted(costs), a, 1 / len(winners), 0.02)
        if experiences:
            if not all(math.isfinite(v) for v in learned.values()):
                raise ArithmeticError("policy")
            mem.record("discovery_cost", experiences)
            mem.put("discovery_policy", learned)
    result.update(
        nodes=nodes,
        expanded=expansions,
        unexpanded=[i for i, _ in pending],
        obstacles=[i for i, n in enumerate(nodes) if "obstacle" in n],
    )
    return result


def lift_quadratic(system):
    """Lift affine transitions to degree-two monomials for the linear synthesizer."""
    from itertools import combinations_with_replacement
    from .ground_rules import synthesize

    n = len(system["variables"])
    pairs = list(combinations_with_replacement(range(n), 2))
    index = {pair: n + k for k, pair in enumerate(pairs)}
    actions = []
    for transition in system["actions"]:
        A, b = transition["matrix"], transition["offset"]
        matrix = [row + [0] * len(pairs) for row in A]
        offset = list(b)
        for i, j in pairs:
            row = [b[j] * A[i][k] + b[i] * A[j][k] for k in range(n)] + [0] * len(pairs)
            for k in range(n):
                for l in range(n):
                    row[index[tuple(sorted((k, l)))]] += A[i][k] * A[j][l]
            matrix.append(row)
            offset.append(b[i] * b[j])
        actions.append(dict(matrix=matrix, offset=offset))
    lifted = dict(
        system,
        variables=["m" + str(i) for i in range(n + len(pairs))],
        actions=actions,
        initial=None,
    )
    results = []
    for item in synthesize(lifted):
        if item["kind"] == "conservation" and any(item["coefficients"][n:]):
            results.append(
                dict(
                    kind="quadratic",
                    linear=item["coefficients"][:n],
                    products=[
                        [i, j, c]
                        for (i, j), c in zip(pairs, item["coefficients"][n:])
                        if c
                    ],
                    open=item["open"],
                    status="candidate",
                )
            )
    return dict(model=system, candidates=results)


def exact_part(mem, d):
    budget = d.get("budget", 200)
    if "problem" in d:
        p = d["problem"]
        r = cycle(
            mem,
            p,
            budget,
            d.get("seed", 0),
            d.get("synthetic") is True,
            d.get("certificate"),
        )
        r["concepts"] = concepts(p)
        return r
    if "horn" in d:
        return solve(mem, d["horn"], budget, d.get("synthetic") is True)
    if "finite" in d:
        p = d["finite"]
        r = induction(**p)
        if not validate_finite(p, r):
            raise ArithmeticError("finite certificate")
        return r
    if "chain" in d:
        return dispatch_experimental(dict(d["chain"], mode="chain"))
    raise ValueError("expected goal, problem, horn, finite or chain")


def discover(mem, request):
    from .ground_fit import concepts as fibers
    from .structural import plan as continuation
    from .ground_algebra import induce

    d = dict(request)
    if not set(d).intersection(("goal", "problem", "horn", "finite", "chain")):
        raise ValueError("missing mathematical target")
    identity = {k: v for k, v in d.items() if k not in ("refresh", "tokens")}
    fingerprint = digest(
        [
            identity,
            mem.get("ops", {}),
            mem.get("theta", {}),
            mem.get("structural_status"),
            # Bind the plan to the weights used before any online update.
            mem.get("discovery_policy", {}) if "goal" in d else None,
        ]
    )
    key = "1.0.0:discovery:" + fingerprint
    previous = mem.get(key)
    if previous and not d.get("refresh") and not d.get("synthetic"):
        return dict(previous, cache_hit=True)
    track = {
        k: exact_part(
            mem,
            {
                **{
                    f: d[f]
                    for f in ("budget", "seed", "synthetic", "certificate")
                    if f in d
                },
                k: d[k],
            },
        )
        for k in ("problem", "horn", "finite", "chain")
        if k in d
    }
    result = dict(local=track, cache_hit=False)
    if "goal" in d:
        # Model suggestions never enter the context without explicit premises.
        from .representation import scope, context_shape, analogy

        formula = d["goal"]
        context = d.get("context", [])
        if not all(
            isinstance(x, list) and x and isinstance(x[0], str)
            for x in [formula] + context
        ):
            raise ValueError("prefix formulas required")
        shape = context_shape(formula, context)
        previous = mem.get("shape:" + shape, [])
        frame = scope(formula)
        d.setdefault("quantifiers", frame["binders"])
        d.setdefault("obstacles", previous[-1]["blocked"] if previous else [])
        analysis = propose(d)
        analysis["scope"] = frame
        analysis["previous"] = previous[-3:]
        analysis["retrieval"] = analogy(
            formula, context, artifact("deep/representation.json.gz")
        )
        result["grounding"] = analysis
        result["derivation"] = plan(mem, d)
        result["status"] = result["derivation"]["status"]
        previous.append(
            dict(
                id=fingerprint,
                blocked=result["derivation"]["obstacles"],
                status=result["status"],
            )
        )
        mem.put("shape:" + shape, previous)
        result["review_brief"] = dict(
            goal=formula,
            issues=[
                result["derivation"]["nodes"][i]["goal"]
                for i in result["derivation"]["obstacles"][:5]
            ],
            guards=result["derivation"]["review"],
        )
        if "map" not in d:
            for fact in d.get("context", []):
                match fact:
                    case ["eq", ["app", f, x], ["app", h, y]] if f == h:
                        analysis["fiber_candidates"] = dict(
                            objects=fibers(f, x, y)[:3],
                            requires=[
                                "common map",
                                "same domain",
                                "well-defined factorization",
                            ],
                        )
                        break
    else:
        result["status"] = (
            next(iter(track.values()))["status"] if len(track) == 1 else "multiple"
        )
        if "action" in d:
            from .ground_rules import synthesize

            result["invariants"] = synthesize(d["action"])
    if "action" in d and d.get("degree") == 2:
        result["lift"] = lift_quadratic(d["action"])
    if "goal" in d and "action" in d:
        result["invariant_obligations"] = [
            dict(
                candidate=item,
                obligations=[
                    ["initial_value", item["coefficients"]],
                    ["preserved_by", item["coefficients"], d["action"]["source"]],
                ],
            )
            for item in result["grounding"].get("invariants", [])
            if item["kind"] == "conservation"
        ]
    if "polynomial" in d:
        from .semantic import parse

        if parse(d["polynomial"])[1] != ["="]:
            raise ValueError("level set requires equality")
        result["level_set"] = induce(d["polynomial"])
    if "prefix" in d:
        model = mem.get("phase2_model")
        if model and len(d["prefix"]) >= 2:
            result["continuations"] = continuation(
                model, d.get("language", "tex"), d["prefix"]
            )
    if d.get("source_index") is not None:
        from .grounding import dispatch

        result["source_candidates"] = dispatch(
            dict(mode="source", index=d["source_index"])
        )
    if d.get("program"):
        from .deep import plan as program

        result["program"] = program(dict(d["program"], mode="program"))
    result["id"] = fingerprint
    mem.put(key, result)
    return result

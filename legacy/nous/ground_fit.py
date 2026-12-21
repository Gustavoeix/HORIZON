"""Conditional construction learning over cached fragments."""

from collections import Counter, defaultdict
from pathlib import Path
import math, re
from .core import digest, update
from .ground_rules import rules
from .ground_mining import OUT, read, store, IDENT
from .deep_graph import load
from .semantic import parse, abstract_pair


def concepts(f, x, y):
    return [
        ["fiber", f, ["app", f, x]],
        [
            "kernel_relation",
            f,
            ["iff", ["related", x, y], ["eq", ["app", f, x], ["app", f, y]]],
        ],
        ["quotient", ["domain", f], ["kernel", f]],
        ["defect", f, ["sub", ["app", f, y], ["app", f, x]]],
    ]


def contract(op, second):
    if op == "eq":
        return second
    if second == "eq":
        return op
    return "lt" if "lt" in (op, second) else "le"


def bridges(facts):
    incoming = defaultdict(list)
    outgoing = defaultdict(list)
    for i, (rel, l, r) in enumerate(facts):
        if rel in ("eq", "le", "lt", "subset") and l != r:
            incoming[digest(r)].append(i)
            outgoing[digest(l)].append(i)
    for key in sorted(incoming.keys() & outgoing.keys()):
        for i in incoming[key]:
            for j in outgoing[key]:
                r, x, y = facts[i]
                s, _, z = facts[j]
                if x == z or ("subset" in (r, s) and not r == s):
                    continue
                goal = ["subset" if r == "subset" else contract(r, s), x, z]
                if goal in facts:
                    continue
                yield dict(
                    kind="cut",
                    assume=[facts[i], facts[j]],
                    conclusion=goal,
                    via=y,
                    dependencies=[i, j],
                    reason="shared endpoint",
                    open=[
                        "same ordered carrier or set universe",
                        "shared lexical scope",
                        "discharge both premises",
                    ],
                )


def generate(rec):
    items = []
    facts = []
    positions = []
    for offset, kind, op, f, x, y in rec["relations"]:
        if kind == "relation":
            try:
                terms, _ = parse(x + {"eq": "=", "le": "<=", "lt": "<"}[op] + y)
            except (KeyError, ValueError, SyntaxError, RecursionError):
                continue
            if any(t[0] == "opaque" for t in terms):
                continue
            facts.append([op, x, y])
            positions.append(offset)
        if kind == "same_map":
            premise = [op, ["app", f, x], ["app", f, y]]
            guard = "injective" if op == "eq" else "order_reflecting"
            items.append(
                dict(
                    kind="cancellation",
                    assume=[premise],
                    conclusion=[op, x, y],
                    source=offset,
                    open=[[guard, f], "same typed map", "establish premise"],
                    reason="common outer map",
                )
            )
            items.append(
                dict(
                    kind="kernel" if op == "eq" else "potential",
                    source=offset,
                    assume=[premise],
                    construct=concepts(f, x, y)[:3]
                    if op == "eq"
                    else concepts(f, x, y)[3:],
                    open=[
                        "check map domains",
                        "establish equality of fibers"
                        if op == "eq"
                        else "ordered additive group and sign of defect",
                    ],
                )
            )
            if (
                re.fullmatch(IDENT, x)
                and x in re.findall(IDENT, y)
                and x not in re.findall(IDENT, f)
            ):
                items.append(
                    dict(
                        kind="invariant" if op == "eq" else "monovariant",
                        source=offset,
                        structure=["endomorphism", "T"],
                        action=["lambda", x, y],
                        initial=["initial_set", "?I"],
                        property=premise,
                        open=[
                            "show closure of domain",
                            "establish initial value or bound",
                            "prove formula for each reachable state",
                            "justify universal scope",
                        ],
                    )
                )
        if kind == "pointwise":
            items.append(
                dict(
                    kind="extensionality" if op == "eq" else "pointwise_order",
                    source=offset,
                    assume=[[op, ["app", x, f], ["app", y, f]]],
                    conclusion=[op, x, y],
                    open=[
                        "common function space with extensional relation",
                        "establish comparison for every argument",
                    ],
                )
            )
    for lemma in bridges(facts):
        offsets = [positions[i] for i in lemma["dependencies"]]
        if len(set(offsets)) == 2 and abs(offsets[0] - offsets[1]) <= 600:
            lemma["source"] = offsets
            items.append(lemma)
    return items


def state(rec, graph, items):
    roles = Counter(n["role"] for n in graph["nodes"])
    return [
        "bias",
        "goal=" + str(bool(roles["goal"] + roles["reduce"])),
        "blocked=" + str(bool(roles["contradict"] + roles["split"])),
        "quantifiers=" + str(min(len(rec["quantifiers"]), 3)),
        "types=" + str(min(len(rec["binders"]), 3)),
        "explicit=" + str(min(3, len(rec["context"]))),
        "deps=" + str(min(len(graph["dependencies"]), 4)),
        "operators=" + str(len(set(x["kind"] for x in items))),
        "lemmas=" + str(any("conclusion" in x for x in items)),
        "invariants=" + str(any("property" in x for x in items)),
        "auxiliary=" + str(any("construct" in x for x in items)),
        "open=" + str(min(6, sum(len(x["open"]) for x in items))),
        "restrictions=" + str(any(x["kind"] == "cancellation" for x in items)),
    ] + sorted({str(t[1]) for t in rec["relations"]})


def train():
    queue = load("queue.json.gz")
    priority = {r["index"]: r["group"] for r in queue["representatives"]}
    records = {
        int(j): r
        for file in sorted(OUT.glob("constraints-*.json.gz"))
        for j, r in read(file.name).items()
    }
    assert set(records) == set(queue["unresolved"])
    catalog = defaultdict(list)
    pending = defaultdict(list)
    situations = []
    cache = {}
    linked = set()
    grammar = defaultdict(list)
    abstractions = {}
    pairs = {}
    for path in sorted(Path("deep").glob("graph-*.json.gz")):
        data = {}
        for graph in load(path.name):
            j = graph["index"]
            if j not in records:
                continue
            rec = records[j]
            key = digest(rec)
            if key not in cache:
                cache[key] = generate(rec)
            items = cache[key]
            graph_nodes = graph["nodes"]
            for h, offset in enumerate(rec["context"]):
                words = re.findall(IDENT, offset[2])
                if words and offset[1] == "declared_binder" and offset[3]:
                    grammar[words[0] + "/" + str(len(offset[3]))].append([j, h])
            for i, item in enumerate(items):
                catalog[item["kind"]].append([j, i])
                if item["kind"] == "cut":
                    a, b = item["assume"]
                    signature = (a[0], b[0])
                    terms = tuple(("var", x) for x in [a[1], a[2], b[2]])
                    if signature in pairs and str(signature) not in abstractions:
                        env = {}
                        abstractions[str(signature)] = [
                            abstract_pair(x, y, env)
                            for x, y in zip(pairs[signature], terms)
                        ]
                    pairs[signature] = terms
            if items:
                linked.add(j)
            features = state(rec, graph, items)
            data[j] = dict(features=features, items=items)
            # Measured local burden counts distinct source spans required to reconstruct a proposal.
            # Each episode is a static choice. No claims of mathematical success.
            costs = {}
            for x in items:
                evidence = (
                    x["source"] if isinstance(x["source"], list) else [x["source"]]
                )
                cost = len(set(evidence)) + len(x["open"])
                costs[x["kind"]] = min(costs.get(x["kind"], cost), cost)
            if costs:
                situations.append((j, features, costs))
            if j in priority:
                reason = (
                    "scope"
                    if rec["quantifiers"]
                    else "assumption"
                    if rec["context"]
                    else "relation"
                    if rec["relations"]
                    else "unparsed"
                )
                offsets = [
                    x[0] for x in rec["context"] + rec["relations"] + rec["quantifiers"]
                ]
                if not offsets:
                    offsets = [n["offset"] for n in graph_nodes]
                offset = min(offsets, default=0)
                pending[reason].append(
                    dict(
                        index=j,
                        cluster=priority[j],
                        span=[max(0, offset - 80), offset + 240],
                        candidates=len(items),
                    )
                )
        if data:
            store(path.name.replace("graph", "ideas"), data)
    store("grammar.json.gz", dict(binders=grammar, bridges=abstractions))
    store(
        "queue.json.gz",
        dict(groups=pending, unmapped=sorted(set(records) - linked), budget=0),
    )
    store("decisions.json.gz", situations)
    weights = {}
    updates = 0
    for epoch in range(2):
        for j, features, costs in sorted(situations, key=lambda x: len(x[2])):
            if len(set(costs.values())) < 2:
                continue
            best = min(costs.values())
            choices = sorted(costs)
            winners = [a for a in choices if costs[a] == best]
            for a in winners:
                update(
                    weights, features, choices, a, 1 / len(winners), 0.04 / (epoch + 1)
                )
            updates += 1
        assert all(math.isfinite(v) for v in weights.values())
        store("policy.json.gz", dict(weights=weights, epoch=epoch + 1, updates=updates))
    store("catalog.json.gz", dict(rules=rules, sources=catalog))
    summary = dict(
        pending_processed=len(records),
        priority=len(priority),
        proposed=len(linked),
        categories={a: len(b) for a, b in catalog.items()},
        binder_shapes=len(grammar),
        patterns=len(abstractions),
        weights=len(weights),
        decisions=updates // 2,
    )
    store("summary.json", summary)
    print(summary)


if __name__ == "__main__":
    train()

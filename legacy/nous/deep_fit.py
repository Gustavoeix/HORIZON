"""Mine source-linked typed hypergraphs and train local frontier scheduling."""

from collections import Counter, defaultdict
from itertools import combinations
import json, math, gzip
from pathlib import Path
from .deep_graph import OUT, load, save
from .semantic_evolution import read
from .core import digest, update
from .logic import freeze
from .semantic import abstract_pair

families = {
    "structure": {
        "extensional": "fun_ext set_ext antisymmetry injective",
        "transport": "congruence indicator",
        "sets": "member_union member_intersection union_subset subset_intersection",
    },
    "construction": {
        "cut": "lemma reduce hypothesis",
        "auxiliary": "define exists",
        "extreme": "maximum minimum least",
    },
    "inductive": {
        "generalization": "strengthen forall",
        "termination": "descent finite_induction",
    },
    "logical": {"branching": "split branch contradict", "reverse": "iff implies"},
}
paths = {
    a: [f, m, a]
    for f, children in families.items()
    for m, items in children.items()
    for a in items.split()
}


def features(graph, front):
    nodes = graph["nodes"]
    roots = Counter(n["tree"][0] for n in nodes)
    types = sorted({n["sort"] for n in nodes})
    roles = Counter(n["role"] for n in nodes)
    return sorted(
        ["type=" + x for x in types]
        + ["root=" + x for x in roots]
        + [
            "hypotheses=" + str(min(3, roles["hypothesis"])),
            "blocked=" + str(bool(roles["contradict"])),
            "dependencies=" + str(min(4, len(graph["dependencies"]))),
            "goals=" + str(min(3, roles["goal"] + roles["reduce"])),
            "quantified=" + str(bool(roots["exists"] + roots["forall"])),
            "frontier=" + str(min(5, len(front))),
            "nesting=" + str(any(nodes[i]["scope"] is not None for i in front)),
            "objects=" + str(min(4, roles["define"] + roles["construct"])),
        ]
    )


def schedule(graph):
    nodes = graph["nodes"]
    hits = {i: a for a, i in graph["hits"]}
    # Only explicit local binder links enter the cost. References remain candidates.
    parents = {i: set(n["inputs"]) for i, n in enumerate(nodes)}
    outgoing = defaultdict(list)
    for i, inputs in parents.items():
        for src in inputs:
            outgoing[src].append(i)
    active = set(hits)
    for i in reversed(range(len(nodes))):
        if i in active:
            active.update(parents[i])
    frontier = {i for i in active if not any(c in active for c in outgoing[i])}
    visited = set()
    steps = []
    while frontier:
        options = {}
        for i in frontier:
            if i in hits:
                delta = len(parents[i] - visited - frontier) - 1
                options[hits[i]] = min(options.get(hits[i], (math.inf, i)), (delta, i))
        if options:
            a = min(options, key=lambda x: options[x])
            cost, index = options[a]
            steps.append(
                [
                    features(graph, frontier),
                    sorted(options),
                    a,
                    index,
                    {x: v[0] for x, v in options.items()},
                ]
            )
        else:
            index = min(frontier)
        visited.add(index)
        frontier.remove(index)
        frontier.update(parents[index] - visited)
    return steps


def fit():
    pending = set(read("pending.json.gz")["unmapped"])
    rows = json.loads(gzip.decompress(Path("checkpoints/756.json.gz").read_bytes()))[
        "structural_traces"
    ]
    assert len(pending) == 20698 and read("groups.json.gz")["source"] == digest(rows)
    clusters = defaultdict(list)
    sources = defaultdict(list)
    motifs = defaultdict(list)
    signatures = {}
    counts = Counter()
    experiences = []
    reps = {}
    support = defaultdict(set)
    partial = set()
    indications = set()
    templates = {}
    pairs = {}
    for file in sorted(OUT.glob("graph-*.json.gz")):
        for graph in load(file.name):
            j = graph["index"]
            p, h, k, seq = rows[j]
            assert j == len(experiences)
            nodes = graph["nodes"]
            hits = {i: a for a, i in graph["hits"]}
            local = Counter()
            for i, n in enumerate(nodes):
                tree = n["tree"]
                head = tree[0]
                key = (
                    n["role"],
                    head,
                    n["sort"],
                    tuple(sorted(nodes[x]["role"] for x in n["inputs"])),
                    n["scope"] is not None,
                )
                local[key] += 1
                if i not in hits:
                    continue
                a = hits[i]
                sources[a].append([j, i])
                if n["role"] == "reference":
                    indications.add(j)
                elif (
                    a
                    in (
                        "lemma",
                        "define",
                        "hypothesis",
                        "reduce",
                        "split",
                        "contradict",
                    )
                    and n["binder"]
                    and any(i in q["inputs"] for q in nodes[i + 1 :])
                ):
                    partial.add(j)
                elif (
                    a == "strengthen"
                    or a == "branch"
                    or (head not in ("opaque", "unknown", "symbol") and tree[-1])
                ):
                    partial.add(j)
                if head in (
                    "subset",
                    "member",
                    "iff",
                    "implies",
                    "union",
                    "intersection",
                ):
                    # Treat opaque subterms as indivisible atoms for anti-unification.
                    def term(t):
                        if t[0] in (
                            "subset",
                            "member",
                            "iff",
                            "implies",
                            "union",
                            "intersection",
                        ):
                            return (t[0], term(t[1]), term(t[2]))
                        return ("var", digest(t))

                    t = term(tree)
                    if a not in pairs:
                        pairs[a] = t
                    elif pairs[a] != t and a not in templates:
                        templates[a] = abstract_pair(pairs[a], t, {})
                for dep in n["inputs"]:
                    if dep in hits:
                        motifs[hits[dep] + ">" + a].append([j, dep, i])
            # Weighted role/constructor signatures group similar graphs, never merge assumptions.
            shape = [(x, min(2, num)) for x, num in local.most_common(4)]
            signature = digest([shape, sorted(set(hits.values()))])[:20]
            clusters[signature].append(j)
            support[signature].add(p)
            signatures.setdefault(signature, shape)
            if j in pending and j not in partial:
                priority = (
                    len({n["tree"][0] for n in nodes}) + len(graph["dependencies"]),
                    -len(nodes),
                    j,
                )
                reps[signature] = max(reps.get(signature, priority), priority)
            counts.update(hits.values())
            experiences.append(schedule(graph))
    assert len(experiences) == len(rows)
    save("states.json.gz", experiences)
    save(
        "clusters.json.gz",
        dict(members=clusters, shapes=signatures, templates=templates),
    )
    queue = sorted(
        [
            dict(
                group=s,
                index=r[-1],
                sources=len(support[s]),
                novelty=1 / len(clusters[s]),
                priority=(1 + r[0])
                * (1 + math.log(len(support[s])))
                / len(clusters[s]) ** 0.5,
            )
            for s, r in reps.items()
        ],
        key=lambda x: -x["priority"],
    )
    save(
        "queue.json.gz",
        dict(
            representatives=queue,
            unresolved=sorted(pending - partial),
            references_only=sorted(indications - partial),
            partial=sorted(partial),
            budget=0,
        ),
    )
    save("motifs.json.gz", dict(links=motifs, origins=sources))
    # Hierarchical expert distillation. Replay only decisions with distinct frontier costs.
    samples = [
        step
        for steps in sorted(experiences, key=len)
        for step in steps
        if len(set(step[4].values())) > 1
    ]
    weights = {}
    start = 0
    fingerprint = digest(samples)
    if (OUT / "cursor.json.gz").exists():
        cursor = load("cursor.json.gz")
        if cursor["fingerprint"] == fingerprint:
            weights = cursor["weights"]
            start = cursor["cursor"]
    for offset in range(start, len(samples) * 2, 512):
        end = min(offset + 512, len(samples) * 2)
        for idx in range(offset, end):
            state, options, label, index, costs = samples[idx % len(samples)]
            for depth, item in enumerate(paths[label]):
                parent = paths[label][:depth]
                actions = sorted(
                    {paths[x][depth] for x in options if paths[x][:depth] == parent}
                )
                if len(actions) > 1:
                    update(
                        weights,
                        state + ["parent=" + str(parent)],
                        actions,
                        item,
                        1,
                        0.06 if idx < len(samples) else 0.02,
                    )
        if not all(math.isfinite(x) for x in weights.values()):
            raise ArithmeticError("unstable weights")
        save(
            "cursor.json.gz", dict(weights=weights, cursor=end, fingerprint=fingerprint)
        )
    catalog = {
        k: dict(path=paths[k], occurrences=len(v), stage="experimental", origin=v[0])
        for k, v in sources.items()
    }
    save("model.json.gz", dict(catalog=catalog, weights=weights))
    summary = dict(
        rows=len(rows),
        additional=len(partial & pending),
        pending=len(pending - partial),
        projected=len(rows) - len(pending - partial),
        groups=len(clusters),
        representatives=len(queue),
        catalog=counts,
        distinct_costs=len(samples),
        weights=len(weights),
        motifs=len(motifs),
        templates=len(templates),
    )
    save("summary.json", summary)
    print(summary)


if __name__ == "__main__":
    fit()

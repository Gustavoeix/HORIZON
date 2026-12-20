"""Induce parameterized cut DAGs and structural embeddings from cached graphs."""

from collections import Counter, defaultdict
import math
from .deep_graph import load, save, OUT
from .core import digest


def skeleton(nodes, root):
    # Generalize names only. Scopes, repeated arguments and dependency sharing survive.
    mapping = {}
    program = []

    def visit(i):
        if i in mapping:
            return mapping[i]
        n = nodes[i]
        inputs = [visit(x) for x in n["inputs"]]
        mapping[i] = len(program)
        program.append(
            dict(
                role=n["role"],
                sort=n["sort"],
                form=n["tree"][0],
                inputs=inputs,
                scope=n["scope"] is not None,
            )
        )
        return mapping[i]

    visit(root)
    return program


def induce():
    import numpy as np

    vectors = []
    origins = defaultdict(list)
    specs = {}
    coverage = Counter()
    exact = defaultdict(list)
    for file in sorted(OUT.glob("graph-*.json.gz")):
        for graph in load(file.name):
            j = graph["index"]
            nodes = graph["nodes"]
            ops = dict((i, a) for a, i in graph["hits"])
            uses = Counter(i for n in nodes for i in n["inputs"])
            features = set()
            for i, n in enumerate(nodes):
                descriptor = n["role"] + "/" + n["tree"][0]
                features.add("node/" + descriptor)
                if i in ops:
                    features.add("action/" + ops[i])
                if n["scope"] is not None:
                    features.add(
                        "scope/" + nodes[n["scope"]]["role"] + "/" + descriptor
                    )
                if n["inputs"]:
                    features.add(
                        "join/"
                        + ",".join(sorted({nodes[x]["role"] for x in n["inputs"]}))
                        + "/"
                        + descriptor
                    )
                    for x in n["inputs"]:
                        if uses[x] > 1:
                            features.add("reuse/" + nodes[x]["role"])
                        if nodes[x]["inputs"]:
                            features.add(
                                "path/"
                                + nodes[nodes[x]["inputs"][0]]["role"]
                                + "/"
                                + nodes[x]["role"]
                                + "/"
                                + n["role"]
                            )
                    if uses[i] == 0 and (
                        len(n["inputs"]) > 1
                        or any(nodes[x]["inputs"] for x in n["inputs"])
                    ):
                        program = skeleton(nodes, i)
                        key = digest(program)[:20]
                        specs[key] = program
                        origins[key].append([j, i])
            if graph["dependencies"]:
                features.add("external/" + str(min(4, len(graph["dependencies"]))))
            if not features:
                features.add("unresolved")
            # Exact cache never treats different opaque terms as interchangeable.
            exact[digest([nodes, graph["dependencies"]])].append(j)
            vectors.append(sorted(features))
            coverage.update(features)
    vocabulary = sorted(x for x, num in coverage.items() if num >= 3)
    ids = {x: i for i, x in enumerate(vocabulary)}
    count = np.zeros((len(ids), len(ids)), dtype=float)
    for v in vectors:
        ix = [ids[x] for x in v if x in ids]
        count[np.ix_(ix, ix)] += 1
    marg = np.diag(count)
    ppmi = np.maximum(
        0, np.log(np.maximum(count, 1e-12) * len(vectors) / np.outer(marg, marg))
    )
    eigen, base = np.linalg.eigh(ppmi)
    axes = np.argsort(eigen)[::-1][:24]
    embedding = base[:, axes] * np.sqrt(np.maximum(eigen[axes], 0))
    if not np.isfinite(embedding).all():
        raise ArithmeticError("embedding")
    # Quantized signatures are retrieval keys only.
    buckets = defaultdict(list)
    for j, v in enumerate(vectors):
        ix = [ids[x] for x in v if x in ids]
        if not ix:
            buckets["unknown"].append(j)
            continue
        z = embedding[ix].mean(axis=0)
        buckets["".join("1" if x >= 0 else "0" for x in z[:14])].append(j)
    recurrent = {
        k: dict(steps=specs[k], origins=v)
        for k, v in origins.items()
        if len({j for j, i in v}) >= 2
    }
    save("programs.json.gz", recurrent)
    save(
        "singletons.json.gz",
        {
            k: dict(steps=specs[k], origins=v)
            for k, v in origins.items()
            if k not in recurrent
        },
    )
    save(
        "representation.json.gz",
        dict(
            embedding={k: embedding[i].round(7).tolist() for k, i in ids.items()},
            neighborhoods=buckets,
            duplicates=[v for v in exact.values() if len(v) > 1],
        ),
    )
    summary = __import__("json").loads((OUT / "summary.json").read_bytes())
    summary.update(
        recurrent=len(recurrent),
        singleton=len(specs) - len(recurrent),
        dimensions=len(axes),
        features=len(ids),
        neighborhoods=len(buckets),
    )
    save("summary.json", summary)
    print(len(recurrent), len(specs), len(ids), len(buckets))


def instantiate(program, params):
    # Natural deduction cut with explicit proof obligations for each premise.
    steps = program["steps"]
    claims = params["claims"]
    if len(steps) != len(claims) or any(not x for x in claims):
        raise ValueError("instantiate every slot")
    obligations = []
    for i, step in enumerate(steps):
        assumptions = [claims[x] for x in step["inputs"]]
        obligations.append(
            dict(
                id=i,
                under=assumptions,
                prove=claims[i],
                dependencies=step["inputs"],
                source_role=step["role"],
            )
        )
    return dict(
        status="open",
        goal=claims[-1],
        obligations=obligations,
        side_conditions=[
            "check types, scope and freshness of all slots",
            "prove every obligation in the common ambient context",
        ],
    )


if __name__ == "__main__":
    induce()

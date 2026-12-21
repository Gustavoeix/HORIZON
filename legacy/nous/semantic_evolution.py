"""Mine shared prerequisite graphs and propose unvalidated macro fusions."""

import gzip, json
from collections import defaultdict
from .grouping import out, save
from .semantic import compile_rule
from .core import digest


def read(name):
    return json.loads(gzip.decompress((out / name).read_bytes()))


def propose():
    groups = read("groups.json.gz")
    rows = json.loads(gzip.decompress(open("checkpoints/756.json.gz", "rb").read()))[
        "structural_traces"
    ]
    assert digest(rows) == groups["source"]
    deps = groups["dependencies"]
    by_node = {(p, h): j for j, (p, h, _, _) in enumerate(rows)}
    graphs = defaultdict(list)
    for j, (p, h, k, s) in enumerate(rows):
        for mid in deps[j]:
            if (p, mid) not in by_node:
                continue
            index = by_node[p, mid]
            for leaf in deps[index]:
                if leaf in (h, mid):
                    continue
                shape = [
                    k,
                    groups["types"][mid],
                    groups["types"][leaf],
                    leaf in deps[j],
                ]
                graphs[json.dumps(shape)].append([j, index, leaf])
    save("subgraphs.json.gz", graphs)
    # Fuse only adjacent spans actually selected on an observed derivation.
    catalog = read("experimental.json.gz")["catalog"]
    proposed = defaultdict(list)
    for j, rel, actions, key, pos, cost in read("expert.json.gz"):
        if len(rel) <= 4:
            continue
        name = " ".join(rel)
        if name not in catalog:
            proposed[name].append(j)
    save(
        "proposals.json.gz",
        {
            key: dict(
                schema=compile_rule(key.split()),
                stage="proposed",
                sources=sorted(set(ids)),
            )
            for key, ids in proposed.items()
        },
    )
    print(len(graphs), sum(map(len, graphs.values())), len(proposed))


if __name__ == "__main__":
    propose()

"""Learn guarded binder suggestions and aggregate provenance without reopening manuscripts."""

from pathlib import Path
from collections import defaultdict
import math, re
from .core import update
from .ground_mining import OUT, read, store, properties, IDENT
from .deep_graph import load


def features(types, roles, quantifiers, obstacles):
    return sorted(
        {
            "context",
            "quantifier_depth=" + str(min(len(quantifiers), 3)),
            "blocked=" + str(bool(obstacles)),
        }
        | {"sort=" + t for t in types}
        | {"role=" + r for r in roles}
    )


def fit():
    records = {
        int(j): v
        for file in sorted(OUT.glob("constraints-*.json.gz"))
        for j, v in read(file.name).items()
    }
    samples = []
    declarations = defaultdict(list)
    for file in sorted(Path("deep").glob("graph-*.json.gz")):
        for graph in load(file.name):
            j = graph["index"]
            if j not in records:
                continue
            r = records[j]
            binders = r["binders"]
            for pos, kind, typ, deps in r["context"]:
                if kind != "declared_binder" or not deps:
                    continue
                parts = re.findall(IDENT, typ)
                if not parts:
                    continue
                prop = next((x for x in parts if x in properties), None)
                if not prop:
                    if (
                        not parts[0][0].isupper()
                        or len(parts[0]) < 3
                        or not set(deps) & set(parts)
                    ):
                        continue
                    prop = "local." + parts[0]
                domain = []
                for off, ids, t, _ in binders:
                    if off < pos and set(ids.split()) & set(deps):
                        domain.append(
                            "function"
                            if "→" in t
                            else " ".join(re.findall(IDENT, t)[:1])
                        )
                roles = {n["role"] for n in graph["nodes"]}
                ctx = features(domain, roles, r["quantifiers"], "contradict" in roles)
                samples.append([j, pos, ctx, prop, deps])
                declarations[prop].append([j, pos])
    choices = sorted(k for k, v in declarations.items() if len(v) >= 2)
    w = {}
    for rate in (0.04, 0.012):
        for j, pos, ctx, label, deps in sorted(samples, key=lambda x: len(x[2])):
            if label in choices:
                update(w, ctx, choices, label, 1, rate)
        assert all(math.isfinite(x) for x in w.values())
        store(
            "binder-model.json.gz",
            dict(weights=w, vocabulary=choices, examples=samples, origins=declarations),
        )
    # A projection is counted only when an observed relational fragment supports
    # a candidate with source offsets. Generated symmetries stay outside this count.
    coverage = __import__("json").loads((OUT / "summary.json").read_bytes())
    pending = read("queue.json.gz")
    linked = {
        int(j)
        for file in OUT.glob("ideas-*.json.gz")
        for j, v in read(file.name).items()
        if v["items"]
    }
    assert len(linked) == coverage["proposed"] and not linked.intersection(
        pending["unmapped"]
    )
    coverage.update(
        binder_samples=len(samples),
        binder_parameters=len(w),
        distinct_predicates=len(declarations),
        previous=7044,
        partial=7044 + len(linked),
        remaining=len(pending["unmapped"]),
        algebra=read("symmetries.json.gz")["counts"],
    )
    store("report.json", coverage)
    print(len(samples), len(w), len(declarations))


if __name__ == "__main__":
    fit()

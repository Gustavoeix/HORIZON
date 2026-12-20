"""Blinded external studies for problems outside the equational checker."""

from .core import digest


def report(tasks, results, training_families):
    if not tasks or len({t["id"] for t in tasks}) != len(tasks):
        raise ValueError("unique tasks required")
    if any(
        t["family"] in training_families
        or not t["family"]
        or t["level"] not in ("intermediate", "advanced")
        for t in tasks
    ):
        raise ValueError("invalid split or level")
    rows = []
    for t in tasks:
        for arm in ["A", "B", "C", "D"]:
            entry = results.get(t["id"], {}).get(arm)
            row = dict(id=t["id"], arm=arm, status="missing")
            if entry is not None:
                if entry["problem"] != digest(t):
                    raise ValueError("scope changed")
                proof = entry["proof"]
                reviews = entry["reviews"]
                if (
                    not proof
                    or len({r["reviewer"] for r in reviews}) < 2
                    or any(
                        r["proof"] != digest(proof)
                        or not r["evidence"]
                        or r["verdict"] not in ("valid", "invalid", "open")
                        for r in reviews
                    )
                ):
                    raise ValueError("two documented reviews required")
                agreed = {r["verdict"] for r in reviews}
                row.update(
                    status=next(iter(agreed)) if len(agreed) == 1 else "disputed",
                    tokens=entry.get("tokens"),
                    expanded=entry.get("expanded"),
                )
                for key in [
                    "useful_lemmas",
                    "invariants",
                    "new_strategies",
                    "transfers",
                ]:
                    row[key] = sorted(set.intersection(*(set(r[key]) for r in reviews)))
            rows.append(row)
    return dict(rows=rows, kind="external review only", tasks=digest(tasks))


def paired(before, after):
    if before["budget"] != after["budget"]:
        raise ValueError("unequal budgets")

    def index(r):
        return {x["case"]: x for x in r["rows"] if x["arm"] == "D"}

    a, b = index(before), index(after)
    if not a or a.keys() != b.keys():
        raise ValueError("different tasks")
    return dict(
        gained=[k for k in a if b[k]["solved"] and not a[k]["solved"]],
        lost=[k for k in a if a[k]["solved"] and not b[k]["solved"]],
        expansion_delta={
            k: b[k]["expanded"] - a[k]["expanded"]
            for k in a
            if a[k]["solved"] and b[k]["solved"]
        },
    )

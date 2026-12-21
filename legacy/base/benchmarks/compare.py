import tempfile, time, json, statistics
from pathlib import Path
from harness import engines, runtime


def case(k):
    return dict(
        kind="box",
        task=dict(
            variables=["x"],
            poly=[[64, [2]], [-16 * k, [1]], [k * k + (-1) ** k, [0]]],
            box=[[0, 1]],
        ),
    )


def compare():
    import analysis49

    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        db = tmp + "/bench"
        for mode in ["5.2", "6-cold", "6-cache"]:
            if mode == "6-cold":
                runtime.execute(db, "b", "init", dict(target="quadratics"))
            for k in range(1, 13):
                d = case(k)
                t = time.perf_counter_ns()
                r = (
                    analysis49.box_search(d["task"])
                    if mode == "5.2"
                    else runtime.execute(db, "b", "exact", d)["result"]
                )
                ns = time.perf_counter_ns() - t
                v = analysis49.box_verify(d["task"], r["certificate"])
                assert v["valid"] and v["claim"] == (
                    "refuted" if k in (1, 3, 5, 7) else "proved"
                )
                rows.append(
                    dict(mode=mode, k=k, ns=ns, claim=v["claim"], nodes=r["nodes"])
                )
    return rows

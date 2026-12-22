"""Run with python -B -m benchmarks.path_sum from a checkout."""
import json
from math import comb
from frontier.forge.accelerate55 import compute
from frontier.forge.engine import verify


def cases():
    # Two distinct shifts, one shared potential x**degree.
    for degree in range(1, 6):
        for step in (1, 2, 5, 9):
            branches = [{"next": [[[1, 1], [s, 0]]],
                         "cost": [[comb(degree, k)*s**(degree-k), k] for k in range(degree)]}
                        for s in (step, -step-1)]
            yield True, dict(kind="polynomial_path_sum", degree=degree, branches=branches)
            # Same transition with two costs differing everywhere.
            conflict = dict(next=branches[0]["next"], cost=branches[0]["cost"] + [[1, 0]])
            yield False, dict(kind="polynomial_path_sum", degree=degree, branches=branches+[conflict])
    for a in (-3, -1, 1, 3):
        for b in (-2, -1, 1, 2):
            # P = xy. Each shear adds a multiple of the other variable squared.
            yield True, dict(kind="polynomial_path_sum", degree=2, branches=[
                {"next": [[[1,1,0],[a,0,1]], [[1,0,1]]], "cost": [[a,0,2]]},
                {"next": [[[1,1,0]], [[1,0,1],[b,1,0]]], "cost": [[b,2,0]]}])


def run():
    counts = dict(positive=0, verified=0, inconsistent=0, incorrect=0, refuted=0, open=0)
    for positive, p in cases():
        result = compute(p, budget=10000)
        counts["positive" if positive else "inconsistent"] += 1
        if result["certificate"] is None:
            counts["open"] += 1
            continue
        if verify(p, result["certificate"]).get("accepted") is not True:
            raise AssertionError("certificate failed external replay")
        expected = "verified" if positive else "refuted"
        counts[expected if result["status"] == expected else "incorrect"] += 1
    return counts


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))

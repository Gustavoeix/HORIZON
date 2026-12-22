"""Compare two independently replayed proofs of the same variance inequality."""
import json
from itertools import combinations
from statistics import median
from time import perf_counter_ns

from frontier.forge import engine
from frontier.forge.ir import digest, wire


def problem(n):
    return dict(kind="quadratic_nonnegative",
                matrix=[[n*int(i==j)-1 for j in range(n)] for i in range(n)])


def pairwise(p):
    # Classical identity n sum x_i² - (sum x_i)² = sum_{i<j} (x_i-x_j)².
    n = len(p["matrix"])
    terms = [[1,1,[int(k==i)-int(k==j) for k in range(n)]]
             for i,j in combinations(range(n),2)]
    return dict(kind=engine.EXPLORE_TAG,problem=digest(p),
                receipt=dict(contract=digest(p),squares=terms,pivots=[]))


def compare(n, repeats=11):
    p = problem(n)
    rows = []
    for name,build in (("classical",pairwise),
                       ("prism",lambda p:engine.research(p,budget=64)["certificate"])):
        times = []
        for trial in range(repeats+1):
            start = perf_counter_ns()
            cert = build(p)
            verdict = engine.verify(p,cert)
            if trial:
                times.append(perf_counter_ns()-start)
            if not verdict["accepted"] or verdict["polarity"]!="proof":
                raise AssertionError("replay failed")
        squares = cert["receipt"]["squares"]
        # A dense square can be costlier than a two-variable square.
        rows.append(dict(method=name,steps=len(squares),bytes=len(wire(cert)),
                         nonzero_coefficients=sum(sum(map(bool,v)) for _,_,v in squares),
                         minimum=verdict["minimum"],median_microseconds=median(times)/1000))
    return rows


if __name__ == "__main__":
    print(json.dumps({n:compare(n) for n in (3,4,8,12,16,24,32)},indent=2))

"""Focused finite control, not a model comparison or scientific score."""
from fractions import Fraction
from itertools import product
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frontier.harness import invoke
from frontier.forge.invent52 import execute_word


def main():
    n = 10
    def action(top, edge):
        a = [[0] * n for _ in range(n)]
        a[0][:2], a[1][:2] = top
        for j in range(2, n):
            a[j][j] = 1
            a[j][j - 1] = 1
        a[2][0] = edge
        return a
    actions = {"a": action([[1,1],[0,1]], 1), "b": action([[1,0],[1,1]], 2)}
    seed = [1] + [0] * (n - 1)
    observation = [1] + [0] * (n - 1)
    p = dict(kind="action_recurrence", actions=actions, seed=seed, observation=observation)
    t = perf_counter_ns()
    r = invoke("FRONTIER RESEARCH", dict(forge=p, budget=100000, evaluation=True))
    setup = perf_counter_ns() - t
    assert r["status"] == "verified"
    assert invoke("FRONTIER VERIFY", dict(forge=p, certificate=r["certificate"]))["accepted"]
    prog = r["program"]
    words = [list(w) for k in range(10) for w in product(actions, repeat=k)]
    def compiled(model, x, y):
        xs = {k:[[ (j,Fraction(c)) for j,c in enumerate(row) if Fraction(c) ]
                 for row in m] for k,m in model.items()}
        xv = list(map(Fraction,x))
        ys = [(i,Fraction(c)) for i,c in enumerate(y) if Fraction(c)]
        edges = {k:sum(map(len,m)) for k,m in xs.items()}
        def run(w):
            state = xv
            for sym in w:
                state = [sum(c * state[j] for j,c in row) for row in xs[sym]]
            return sum(c * state[j] for j,c in ys)
        return run, sum(sum(edges[c] for c in w) + len(ys) for w in words)
    ref, mr = compiled(actions, seed, observation)
    new, mn = compiled(prog["actions"], prog["initial"], prog["observe"])
    source = [ref(w) for w in words]
    assert [new(w) for w in words] == source
    for w in ([], ["a","b"], ["b","a"], ["a"]*16):
        assert Fraction(execute_word(prog,w)) == ref(w)
    rt, nt = [], []
    for k in range(5):
        for f,v in ((ref,rt),(new,nt)) if k%2 else ((new,nt),(ref,rt)):
            t=perf_counter_ns()
            assert [f(w) for w in words] == source
            v.append(perf_counter_ns()-t)
    print(json.dumps(dict(scope="one block-structured family; exact sparse kernels, not Astra inference",
          source_dimension=n,reachable_dimension=r["reachable_dimension"], quotient_dimension=r["minimal_dimension"],
          test_words=len(words), setup_wall_ns=setup, source_nonzero_products=mr, quotient_nonzero_products=mn,
          source_median_eval_ns=int(median(rt)), quotient_median_eval_ns=int(median(nt)),
          setup_logical_work=r["work"], host_tokens=None, host_comparison=None),indent=2))


if __name__ == "__main__":
    main()

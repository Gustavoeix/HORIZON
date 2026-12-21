"""Headless exact controls for residual-language invention (no model provider)."""
from itertools import product
from random import Random
import json

from logos.automata_invention import compile_recognizer, invent_recognizer


def run():
    rng,long_rng=Random(587673),Random(97511)
    short=long=maximum=refinements=0
    for fixture in range(160):
        components=[]
        for n in (rng.randrange(2,6),rng.randrange(2,6)):
            components.append({
                "initial":rng.randrange(n),
                "transitions":[[rng.randrange(n) for _ in range(2)] for _ in range(n)],
                "accepting":[i for i in range(n) if rng.randrange(2)],
            })
        op=("or","and","xor")[fixture%3]
        s={"alphabet":["a","b"],"components":components,"accept":[op,0,1]}

        def nxt(q,z):
            return tuple(m["transitions"][i][z] for i,m in zip(q,components))

        def out(q):
            x,y=(i in m["accepting"] for i,m in zip(q,components))
            if op=="or":
                return x or y
            if op=="and":
                return x and y
            return x!=y

        q0=tuple(m["initial"] for m in components)
        reachable={q0}; pending=[q0]
        while pending:
            q=pending.pop()
            for z in range(2):
                t=nxt(q,z)
                if t not in reachable:
                    reachable.add(t); pending.append(t)

        # Independent minimization with partition refinement on the exact product.
        colors={q:int(out(q)) for q in reachable}
        while True:
            ids={}
            new={q:ids.setdefault((colors[q],colors[nxt(q,0)],colors[nxt(q,1)]),len(ids))
                 for q in sorted(reachable)}
            if len(ids)==len(set(colors.values())):
                break
            colors=new

        r=invent_recognizer(s,budget=200000)
        assert r["status"]=="proved" and r["audit"]["minimality"]=="proved", r
        assert r["concepts"]==len(ids), (s,r,len(ids))
        recognize=compile_recognizer(s,r["certificate"],budget=200000)

        def decide(w):
            q=q0
            for a in w:
                q=nxt(q,a)
            return out(q)

        for n in range(7):
            for w in product(range(2),repeat=n):
                assert recognize("ab"[i] for i in w)==decide(w)
                short+=1
        for trial in range(5):
            w=[long_rng.randrange(2) for _ in range(513+trial*137)]
            assert recognize("ab"[i] for i in w)==decide(w)
            long+=1
        maximum=max(maximum,r["concepts"])
        refinements+=len(r["counterexamples"])
    return dict(
        exact_product_minimization_controls=160,
        short_word_cross_checks=short,
        words_longer_than_search_horizon=long,
        largest_verified_minimum=maximum,
        counterexample_refinements=refinements,
        scope="deterministic compositional regular descriptions; no host model used",
    )


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True))

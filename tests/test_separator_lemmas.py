"""Independent finite oracles, corruption, side conditions and budget controls."""
import copy
from fractions import Fraction as Q
from itertools import product, combinations
import random
import unittest

from frontier.forge.separator_lemmas import solve,verify


def ring(n):
    names=["s"+str(i) for i in range(n)]
    return {"kind":"partition_leading_term","domains":dict.fromkeys(names,2),"retain":[],
            "factors":[{"scope":[v,names[(i+1)%n]],"costs":[1,0,0,1],"weights":[1,1,1,1]}
                       for i,v in enumerate(names)]}


def brute(p):
    """Enumerate original global assignments, constructing the whole polynomial when needed."""
    vs=list(p["domains"]); keep=p["retain"]; ans={}
    for z in product(*(range(p["domains"][v]) for v in vs)):
        env=dict(zip(vs,z)); k=tuple(env[v] for v in keep)
        e,w=Q(0),Q(1)
        for f in p["factors"]:
            i=0
            for v in f["scope"]:
                i=i*p["domains"][v]+env[v]
            if p["kind"]=="partition_leading_term":
                e+=f["costs"][i]; w*=Q(f["weights"][i])
            elif p["mode"]=="sum_product":
                w*=Q(f["values"][i])
            else:
                u=f["values"][i]
                e=None if u is None or e is None else e+Q(u)
        if p["kind"]=="partition_leading_term":
            h=ans.setdefault(k,{})
            if w:
                h[e]=h.get(e,0)+w
        elif p["mode"]=="sum_product":
            ans[k]=ans.get(k,0)+w
        elif k not in ans or (e is not None and (ans[k] is None or e<ans[k])):
            ans[k]=e
    vals=[ans[k] for k in sorted(ans)]
    if p["kind"]=="partition_leading_term":
        return ([min(h) if h else None for h in vals],[h[min(h)] if h else Q(0) for h in vals])
    return vals


def decode(a):
    return [None if v is None else Q(v) for v in a]


class BoundaryLemmas(unittest.TestCase):
    def test_hidden_independence_and_replay(self):
        p={"kind":"separator_marginal","mode":"sum_product","domains":{"x":2,"u":2,"v":2},
           "retain":["u","v"],"factors":[{"scope":["x","u","v"],"values":[0,1,5,0,2,2,1,9]}]}
        r=solve(p); c=r["certificate"]; self.assertTrue(verify(p,c))
        self.assertEqual(r["result"]["values"],[2,3,6,9])
        self.assertEqual([t["scope"] for t in c["steps"][0]["lemmas"]],[["u"],["v"]])
        self.assertEqual(len(solve(p,factorize=False)["certificate"]["steps"][0]["lemmas"]),1)
        bad=copy.deepcopy(c); bad["steps"][0]["lemmas"][1]["values"][1]=2
        self.assertFalse(verify(p,bad))
        self.assertFalse(verify(p,c,budget=0))
        q=copy.deepcopy(p); q["factors"][0]["values"][-1]=10
        self.assertFalse(verify(q,c))
        self.assertEqual(len(solve(q)["certificate"]["steps"][0]["lemmas"]),1)
        self.assertEqual(solve(p,budget=1)["status"],"open")
        self.assertTrue(verify(p,c,r["work"]))

    def test_invented_lemma_changes_permitted_search(self):
        p={"kind":"separator_marginal","mode":"sum_product","domains":dict.fromkeys("abcdex",2),
           "retain":[],"factors":[{"scope":["x","a","b"],"values":[0,1,5,0,2,2,1,9]}]+
           [{"scope":[a,b],"values":[1,2,3,1]} for a,b in combinations("abcde",2) if (a,b)!=("a","b")]}
        full=solve(p); bare=solve(p,factorize=False)
        self.assertTrue(verify(p,full["certificate"]))
        self.assertEqual(full["result"]["values"],brute(p))
        self.assertEqual(full["result"]["values"],[28295])
        self.assertEqual(bare["status"],"open")
        self.assertEqual(bare["reason"],"no permitted width-four step in this order")

    def test_different_decomposition_checked_semantically(self):
        p={"kind":"separator_marginal","mode":"min_sum","domains":{"a":2,"b":3,"x":2},"retain":["b","a"],
           "factors":[{"scope":["a","b","x"],"values":[0,4,1,4,None,None,4,2,5,3,None,None]}]}
        r=solve(p); c=r["certificate"]; self.assertEqual(decode(r["result"]["values"]),brute(p))
        self.assertEqual(len(c["steps"][0]["lemmas"]),2)
        alternate=copy.deepcopy(c)
        alternate["steps"][0]["lemmas"]=[{"scope":["a","b"],"values":[0,1,None,2,3,None]}]
        self.assertTrue(verify(p,alternate))  # not replay-by-regenerating
        alternate["steps"][0]["lemmas"][0]["scope"]=["b","a"]
        self.assertFalse(verify(p,alternate))

    def test_random_irregular_local_factors_and_free_dimensions(self):
        rng=random.Random(909)
        for mode in ("sum_product","min_sum"):
            for _ in range(45):
                d={"x":2,"u":2,"v":3,"free":2}
                q={"kind":"separator_marginal","mode":mode,"domains":d,"retain":["v","x"],
                   "factors":[{"scope":["u","x"],"values":[rng.choice([0,2,"2/3"] if mode=="sum_product"
                             else [None,-2,"-3/7",1]) for i in range(4)]},
                              {"scope":["v","u"],"values":[rng.randrange(3) for i in range(6)]}]}
                r=solve(q)
                self.assertTrue(verify(q,r["certificate"]))
                self.assertEqual(decode(r["result"]["values"]),brute(q))

    def test_thermal_transfer_odd_even_and_marginal(self):
        for n in range(3,11):
            p=ring(n)
            r=solve(p); self.assertTrue(verify(p,r["certificate"]))
            self.assertEqual(r["result"]["exponents"],[n%2])
            self.assertEqual(r["result"]["coefficients"],[2*n if n%2 else 2])
            p["retain"]=["s2","s0"]; r=solve(p)
            self.assertEqual((decode(r["result"]["exponents"]),decode(r["result"]["coefficients"])),brute(p))

    def test_zero_weights_gauge_and_tightness_replay(self):
        rng=random.Random(809)
        for _ in range(20):
            p=ring(5); p["retain"]=["s0"]
            for f in p["factors"]:
                f["weights"]=[rng.choice([0,"2/3",2,1]) for j in range(4)]
                f["costs"]=[rng.randrange(5) for j in range(4)]
            r=solve(p); c=r["certificate"]; self.assertTrue(verify(p,c))
            self.assertEqual((decode(r["result"]["exponents"]),decode(r["result"]["coefficients"])),brute(p))
            c=copy.deepcopy(c); c["result"]["coefficients"][0]=99
            self.assertFalse(verify(p,c))
        p=ring(5); c=solve(p)["certificate"]
        c["energy"]["steps"][0]["lemmas"][0]["values"][0]=999
        self.assertFalse(verify(p,c))
        p["factors"][0]["weights"]=[0]*4
        self.assertEqual(solve(p)["result"],{"scope":[],"exponents":[None],"coefficients":[0]})
        p["factors"][0]["weights"][1]=-1; self.assertEqual(solve(p)["status"],"invalid")

    def test_bounds_and_empty_problem(self):
        p={"kind":"separator_marginal","domains":dict.fromkeys("xyuvw",2),"retain":[],"mode":"sum_product",
           "factors":[{"scope":[a,b],"values":[1]*4} for i,a in enumerate("xyuvw") for b in "xyuvw"[i+1:]]}
        self.assertEqual(solve(p)["status"],"open")
        self.assertEqual(solve(p,order=["x"]*5)["status"],"invalid")
        p.update(domains={},factors=[])
        self.assertEqual(solve(p)["result"]["values"],[1])
        self.assertEqual(solve(dict(p,mode="min_sum"))["result"]["values"],[0])
        self.assertEqual(solve(dict(p,kind="partition_leading_term"))["status"],"invalid")

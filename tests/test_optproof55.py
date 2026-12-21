import copy
import itertools
import random
import unittest

from frontier.forge import optproof55 as op


def rule(i,p,h,c):
    return {"id":i,"premises":p,"conclusion":h,"cost":c}


def pkt(r,h=("h",),goal="g"):
    return {"kind":op.KIND,"hypotheses":list(h),"goal":goal,"rules":r}


def oracle(p):
    # Exhaust all subsets of PRIMITIVES, not proof orders or knowledge states.
    best = None
    for flags in itertools.product((False,True), repeat=len(p["rules"])):
        chosen = [r for r,f in zip(p["rules"],flags) if f]
        cost = sum(r["cost"] for r in chosen)
        if best is not None and cost >= best:
            continue
        facts = set(p["hypotheses"])
        while True:
            more = {r["conclusion"] for r in chosen if set(r["premises"]) <= facts} - facts
            if not more:
                break
            facts.update(more)
        if p["goal"] in facts:
            best = cost
    return best


def joint():
    return pkt([rule("d",["h"],"d",5),rule("x",["d"],"x",1),rule("y",["d"],"y",1),
                rule("g",["x","y"],"g",1),rule("direct",["h"],"g",10),
                rule("x0",["h"],"x",4),rule("y0",["h"],"y",4),
                rule("irrelevant",["h"],"noise",0)])


class MinimumHorn(unittest.TestCase):
    def test_shared_dag_vs_local_cheapest_branches(self):
        p = joint()
        r = op.discover(p)
        self.assertEqual(r["status"],"verified")
        self.assertEqual(r["cost"], 8)
        self.assertEqual(r["backward_pruned_rules"],1)
        self.assertEqual(set(r["certificate"]["steps"]), {"d","x","y","g"})
        self.assertTrue(op.verify(p,r["certificate"])["accepted"])
        self.assertGreater(r["expanded_states"],0)

    def test_budget_gap_and_no_promotion(self):
        p = joint()
        for b in range(0,140):
            r = op.discover(p,budget=b)
            self.assertLessEqual(r["work"],b)
            if r["certificate"]:
                self.assertTrue(op.verify(p,r["certificate"])["accepted"])
            elif r["incumbent"]:
                proof = r["incumbent"]
                self.assertTrue(op.verify_bounds(p,proof)["accepted"])
                self.assertFalse(op.verify(p,proof)["accepted"])
                self.assertLessEqual(proof["lower_bound"],8)
                self.assertGreaterEqual(proof["cost"],8)
        self.assertEqual(op.discover(p,budget=8)["status"],"open")

    def test_independent_potential_tampering(self):
        p = joint()
        c = op.discover(p)["certificate"]
        for change in [
            dict(cost=2),dict(steps=c["steps"][1:]),dict(lower_bound=9),
            dict(potential=[]),dict(potential=c["potential"][1:]),
            dict(atom_potential={"g":8},potential=[]),dict(problem="a"),
        ]:
            self.assertFalse(op.verify(p, {**c, **change})["accepted"])
        other = copy.deepcopy(p)
        other["rules"][-1]["cost"] += 1
        self.assertFalse(op.verify(other,c)["accepted"])

    def test_refutation_model_and_irrelevance(self):
        p = pkt([rule("a",["b"],"a",0),rule("b",["a"],"b",0),rule("g",["a"],"g",0),
                 rule("irrelevant",[],"out",1)])
        r = op.discover(p)
        self.assertEqual(op.verify(p,r["certificate"])["polarity"],"refutation")
        self.assertFalse(op.verify(p, {**r["certificate"],"model":["h"]})["accepted"])

    def test_base_cases_and_zero_ties(self):
        for p,cost in ((pkt([],h=["g"]),0), (pkt([rule("f",[],"g",0)],h=[]),0),
                       (pkt([rule("a",[],"a",0),rule("g",["a"],"g",0)],h=[]),0)):
            d = op.discover(p)
            self.assertTrue(op.verify(p,d["certificate"])["accepted"])
            self.assertEqual(d["cost"],cost)
        for c in (-1, True, 1.5, 10**14):
            with self.assertRaises(ValueError):
                op.discover(pkt([rule("bad",[],"g",c)]))

    def test_dual_closes_long_chain_without_enumerating_states(self):
        p = pkt([rule(str(i),[str(i)],str(i+1),2) for i in range(70)],
                h=["0"],goal="70")
        r = op.discover(p)
        self.assertEqual(r["cost"],140)
        self.assertEqual(r["expanded_states"],0)
        self.assertTrue(op.verify(p,r["certificate"])["accepted"])

    def test_unknown_routes_match_exhaustive_edge_subset_oracle(self):
        rng = random.Random(789312)
        for _ in range(400):
            atoms = list("abcde")
            rr = [rule(str(i),rng.sample(atoms,rng.randrange(3)),rng.choice(atoms),rng.randrange(5))
                  for i in range(rng.randrange(1,10))]
            p = pkt(rr,h=rng.sample(atoms,rng.randrange(3)),goal=rng.choice(atoms))
            opt = oracle(p)
            r = op.discover(p)
            self.assertEqual(r["cost"],opt)
            self.assertEqual(r["status"],"refuted" if opt is None else "verified")
            self.assertTrue(op.verify(p,r["certificate"])["accepted"])
            t = op.discover(p,budget=rng.randrange(2,55))
            if t["incumbent"]:
                b = t["incumbent"]
                self.assertTrue(op.verify_bounds(p,b)["accepted"])
                self.assertLessEqual(b["lower_bound"],opt)
                self.assertLessEqual(opt,b["cost"])


if __name__ == "__main__":
    unittest.main()

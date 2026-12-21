"""Universal recurrences are certified by identities; finite controls audit the code."""
import unittest
from copy import deepcopy
from itertools import product
from unittest.mock import patch
from frontier.forge import recurrence55 as R


def problem(c,a,terms):
    return {"kind":R.KIND,"coefficients":list(c),"initial":list(a),
            "target":[{"base":b,"polynomial":p} for b,p in terms]}


EXAMPLE = problem([-2,3],[1,3],[(2,[2]),(1,[-1])])


class RationalShiftTest(unittest.TestCase):
    def test_user_example_exact(self):
        v=R.discover(EXAMPLE)
        self.assertEqual(v["status"],"verified")
        h=v["certificate"]
        self.assertEqual((h["root"],h["filter"],h["b0"]),("2",["-1","1"],"2"))
        self.assertEqual(v["insight"]["substitution"],"b[n] = a[n+1] - a[n]")
        self.assertIn("all integer n",v["insight"]["valid_for"])
        # Disable search polynomial expansion and division: replay stays independent.
        with patch.object(R,"transformed",side_effect=AssertionError),patch.object(R,"quotient",side_effect=AssertionError):
            self.assertEqual(R.verify(EXAMPLE,h)["polarity"],"proof")

    def test_work_limit_includes_replay(self):
        for mode in ("auto","direct"):
            a=R.discover(EXAMPLE,strategy=mode)
            W=a["work"]
            self.assertEqual(a["search_work"]+a["replay_work"],W)
            for i in range(W):
                v=R.discover(EXAMPLE,i,strategy=mode)
                self.assertEqual(v["status"],"open")
                self.assertLessEqual(v["work"],i)
                self.assertIsNone(v["certificate"])
            self.assertEqual(R.discover(EXAMPLE,W,strategy=mode)["status"],"verified")
            self.assertFalse(R.verify(EXAMPLE,a["certificate"],budget=a["replay_work"]-1)["accepted"])

    def test_tamper_derived_fields(self):
        v=R.discover(EXAMPLE)["certificate"]
        for field,bad in (("b0","27"),("root","3"),("filter",["1","1"]),("filter",["-1","2"]),
                          ("contract","other"),("filter",[]),("mode","direct"),("b0",True)):
            x={**v,field:bad}
            self.assertFalse(R.verify(EXAMPLE,x)["accepted"])
        p=deepcopy(EXAMPLE); p["initial"]=[1,2]
        self.assertFalse(R.verify(p,v)["accepted"])
        # Rebind the digest: still cannot launder an invalid formula.
        self.assertFalse(R.verify(p,{**v,"contract":R.digest(p)})["accepted"])
        forged=deepcopy(EXAMPLE)
        forged["target"][0]["polynomial"]=[1,1]
        self.assertFalse(R.verify(forged,{**v,"contract":R.digest(forged)})["accepted"])

    def test_repeated_root_projection(self):
        # a_n=(2+3n)(1/2)^n, C=(E-1/2)^2. Works without numerical rounding.
        p=problem(["-1/4",1],[2,"5/2"],[("1/2",[2,3])])
        for mode in ("auto","direct"):
            v=R.discover(p,strategy=mode)
            self.assertEqual(v["polarity"],"proof")
            self.assertTrue(R.verify(p,v["certificate"])["accepted"])

    def test_projection_in_higher_order_spaces(self):
        # C=(E+2)(E-3)(E-5)=E^3-6E^2-E+30. No hand-coded first difference.
        p=problem([-30,1,6],[3,6,38],[(-2,[1]),(3,[1]),(5,[1])])
        v=R.discover(p)
        self.assertEqual(v["polarity"],"proof")
        self.assertEqual(len(v["certificate"]["filter"]),3)
        self.assertEqual(v["certificate"]["mode"],"projection")

    def test_target_not_invariant_false_after_matching_all_seeds(self):
        p=problem([0,0,0],[0,0,0],[(1,[0,2,-3,1])]) # n(n-1)(n-2)
        v=R.discover(p)
        self.assertEqual(v["polarity"],"refutation")
        h=v["certificate"]
        self.assertEqual((h["index"],h["actual"],h["claimed"]),(3,"0","6"))
        self.assertFalse(R.verify(p,{**h,"index":1})["accepted"])
        self.assertFalse(R.verify(p,{**h,"index":True})["accepted"])
        self.assertFalse(R.verify(p,{**h,"actual":"6"})["accepted"])
        self.assertFalse(R.verify(p,{**h,"index":10**300})["accepted"])

    def test_zero_target_and_first_order(self):
        p=problem([1,1],[0,0],[])
        v=R.discover(p)
        self.assertEqual(v["certificate"]["mode"],"direct")
        p=problem([-1],[-2],[(-1,[-2])])
        self.assertEqual(R.discover(p)["polarity"],"proof")

    def test_input_boundaries(self):
        cases=[problem([1],[1],[(0,[1])]),problem([1.0],[1],[(1,[1])]),
               problem([1],[1],[(2,[1]),("2/1",[1])]),problem([True],[1],[]),
               problem([1],[1],[(1,[1,0])]),problem(["99/0"],[1],[]),
               {**EXAMPLE,"extra":"ignored?"},problem([1],[1],[(1,[1]*6)]),
               problem(["9"*10000],[1],[])]
        for p in cases:
            self.assertEqual(R.discover(p)["status"],"open")
        for budget in (-1,True,"100",2000001):
            self.assertEqual(R.discover(EXAMPLE,budget)["work"],0)

    def test_distinct_binary_root_families_and_false_seeds(self):
        for x,y in product([-3,-1,1,2,4],repeat=2):
            if x>=y: continue
            for u,v in [(1,1),(1,-2),(-2,3)]:
                p=problem([-x*y,x+y],[u+v,u*x+v*y],[(x,[u]),(y,[v])])
                a=R.discover(p)
                self.assertEqual(a["polarity"],"proof")
                seq=list(p["initial"])
                for n in range(2,12): seq.append((x+y)*seq[-1]-x*y*seq[-2])
                self.assertEqual(seq,[u*x**n+v*y**n for n in range(12)])
                p["initial"][1]+=1
                a=R.discover(p)
                self.assertEqual(a["polarity"],"refutation")
                self.assertEqual(a["certificate"]["index"],1)

    def test_match_residual_only_is_insufficient(self):
        p=deepcopy(EXAMPLE); p["target"]=[{"base":2,"polynomial":[2]}]
        v=R.discover(p)
        self.assertEqual(v["polarity"],"refutation")
        direct={"kind":R.TAG,"contract":R.digest(p),"mode":"direct"}
        self.assertFalse(R.verify(p,direct)["accepted"])

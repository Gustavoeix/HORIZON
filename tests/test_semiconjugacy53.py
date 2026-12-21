import copy
from fractions import Fraction
from itertools import product
import unittest
from unittest.mock import patch

from frontier.forge import semiconjugacy53 as sc


def raw(*terms):
    return [[c,list(e)] for c,e in terms]


def example():
    # Observable s=x+y, hidden v=z; state dynamics s'=s^2+v; v'=v+1.
    # The observer gets s only. A polynomial in s alone cannot predict s'.
    xpy=raw((1,(1,0,0)),(1,(0,1,0)))
    return {"kind":sc.KIND,"variables":["x","y","z"],
            "maps":{"advance":[raw((1,(2,0,0)),(2,(1,1,0)),(1,(0,2,0)),(1,(0,0,1))),
                               [],raw((1,(0,0,1)),(1,(0,0,0)))],
                    "reflect":[raw((-1,(1,0,0))),raw((-1,(0,1,0))),raw((1,(0,0,1)))]},
            "observables":[xpy],"degree":2,"max_features":2}


def evaluate(fs,x):
    from math import prod
    return tuple(sum(Fraction(c)*prod(a**k for k,a in zip(e,x,strict=True)) for c,e in f) for f in fs)


class ObservableActions(unittest.TestCase):
    def test_nonlinear_lift_is_synthesized_not_interpolated(self):
        p=example();r=sc.discover(p);self.assertEqual("verified",r["status"],r)
        c=r["certificate"];self.assertEqual(2,r["feature_count"]);self.assertEqual([["observable",0],["pullback",0,"advance"]],c["origins"])
        # Independent expected recurrence in (s,q): (q,q²+q-s²+1).
        self.assertEqual(evaluate(c["updates"]["advance"],[3,4]), (4,12))
        self.assertEqual(evaluate(c["updates"]["reflect"],[3,4]),(-3,4))
        self.assertTrue(any(sum(e)==2 for g in c["updates"]["advance"] for _,e in g))
        with patch.object(sc,"solve_basis",side_effect=AssertionError("replay invoked synthesis")):
            self.assertTrue(sc.verify(p,c))

    def test_arbitrary_word_controls_independent_reference(self):
        p=example();c=sc.discover(p)["certificate"]
        for x,y,z in [(2,-4,3), (Fraction(2,3), 0, Fraction(-1,2)),(0,0,0)]:
            for word in product(("advance","reflect"),repeat=4):
                s,v=x+y,z
                vec=evaluate(c["features"],[x,y,z])
                for a in word:
                    if a=="advance":s,v=s*s+v,v+1
                    else:s=-s
                    vec=evaluate(c["updates"][a],vec)
                self.assertEqual((s,s*s+v),vec)

    def test_same_induced_program_on_a_different_state_representation(self):
        # Four coordinates instead of three; signed rational observation a-b.
        # No common reduced action is supplied to either independent synthesis.
        q={"kind":sc.KIND,"variables":["a","b","v","unused"],
           "maps":{"advance":[raw((1,(2,0,0,0)),(-2,(1,1,0,0)),(1,(0,2,0,0)),(1,(0,0,1,0))),[],
                              raw((1,(0,0,1,0)),(1,(0,0,0,0))),raw((3,(0,0,0,2)))],
                   "reflect":[raw((-1,(1,0,0,0))),raw((-1,(0,1,0,0))),
                              raw((1,(0,0,1,0))),raw((1,(0,0,0,1)))]},
           "observables":[raw((1,(1,0,0,0)),(-1,(0,1,0,0)))],"degree":2,"max_features":2}
        a,b=example(),q
        ca,cb=[sc.discover(p)["certificate"] for p in (a,b)]
        self.assertTrue(sc.verify(a,ca) and sc.verify(b,cb))
        self.assertEqual(ca["updates"],cb["updates"])
        self.assertEqual(evaluate(ca["features"],[2,-1,5]),evaluate(cb["features"],[4,3,5,7]))

    def test_unknown_if_missing_feature_or_work(self):
        p=example()
        for key,x in [("max_features",1),("degree",1)]:
            q=dict(p,**{key:x});r=sc.discover(q)
            self.assertEqual("open",r["status"]);self.assertIsNone(r["certificate"])
        r=sc.discover(p,0);self.assertEqual((r["status"],r["work"]),("open",0))
        cost=sc.discover(p)["work"]
        for budget in (1,11,cost-1,cost):
            r=sc.discover(p,budget);self.assertLessEqual(r["work"],budget)
            self.assertEqual("verified" if budget==cost else "open",r["status"])

    def test_forged_certificates_fail(self):
        p=example();c=sc.discover(p)["certificate"]
        for mutate in [lambda x:x["features"][0].clear(),
                       lambda x:x["origins"][1].__setitem__(1,1),
                       lambda x:x["updates"].pop("reflect"),
                       lambda x:x["updates"]["advance"][1].clear(),
                       lambda x:x.__setitem__("contract","other"),
                       lambda x:x["updates"]["reflect"][0].append([1,[2,2]]),
                       lambda x:x.__setitem__("verified",True)]:
            t=copy.deepcopy(c);mutate(t);self.assertFalse(sc.verify(p,t))
        q=copy.deepcopy(p);q["maps"]["advance"][2]=[];self.assertFalse(sc.verify(q,c))

    def test_fractional_and_zero_polynomials(self):
        p={"kind":sc.KIND,"variables":["u"],"maps":{"f":[raw(("1/2",(1,)))]},
           "observables":[raw((1,(2,))),[]],"degree":1,"max_features":2}
        r=sc.discover(p);self.assertEqual("verified",r["status"],r)
        self.assertEqual((Fraction(1,4),0), evaluate(r["certificate"]["updates"]["f"],[1,29]))
        self.assertTrue(sc.verify(p,r["certificate"]))

    def test_untyped_or_noncanonical_input(self):
        p=example()
        for q in [dict(p,degree=True),dict(p,max_features=100),dict(p,variables=["x","y","y"]),
                  dict(p,observables=[[[True,[1,0,0]]]]),
                  dict(p,maps={"f":[[],[],[[1,[-1,0,0]]]]}),
                  dict(p,observables=[[[2,[1,0,0]],[1,[1,0,0]]]])]:
            r=sc.discover(q);self.assertEqual("open",r["status"]);self.assertFalse(sc.verify(q,{}))

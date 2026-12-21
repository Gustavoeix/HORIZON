import copy
import json
import unittest
from fractions import Fraction
from itertools import product

from frontier.forge.invariants53 import KIND, discover, verify


def p(*terms):
    return [[c,list(e)] for c,e in terms]


def two_shears():
    x, y, z = p((1,(1,0,0))), p((1,(0,1,0))), p((1,(0,0,1)))
    return dict(kind=KIND, variables=["x","y","balance"], degree=2, maps={
       "move_a":[x, y+x, z+p((1,(2,0,0)))],
       "move_b":[x+y, y, z+p((1,(0,2,0)))]})


class InvariantDiscovery(unittest.TestCase):
    def test_nonlinear_common_conservation(self):
        req=two_shears()
        lo=dict(req,degree=1)
        self.assertEqual(discover(lo)["status"], "open")
        r=discover(req)
        self.assertTrue(verify(req,r["certificate"]))
        raw=r["certificate"]["invariants"][0]
        got={tuple(e):Fraction(c) for c,e in raw}
        self.assertEqual(set(got), {(1,1,0),(0,0,1)})
        self.assertEqual(got[(1,1,0)], -got[(0,0,1)])
        # Independently check against actual trajectories for sign/mapping mistakes.
        for x,y,z in product(range(-3,4),repeat=3):
            self.assertEqual(x*y-z, x*(y+x)-(z+x*x))
            self.assertEqual(x*y-z, (x+y)*y-(z+y*y))

    def test_separation_is_one_sided(self):
        req=two_shears()
        req["separate"]={"initial":[0,0,0],"target":[1,1,0]}
        r=discover(req)
        self.assertTrue(verify(req,r["certificate"]))
        self.assertEqual(r["certificate"]["claim"],"unreachable")
        req["separate"]["target"]=[1,1,1]
        self.assertFalse(verify(req,r["certificate"]))
        self.assertEqual(discover(req)["status"],"open")
        # The initial point is actually fixed, but this invariant cannot see that.

    def test_telescope_past_quadratics(self):
        x,y=p((1,(1,0))),p((1,(0,1)))
        req=dict(kind=KIND, variables=["t","s"],degree=2,maps={
                    "tick":[x+p((1,(0,0))), y+p((1,(2,0)))]})
        self.assertEqual(discover(req)["status"],"open")
        req["degree"]=3
        r=discover(req)
        cert=r["certificate"]
        self.assertTrue(verify(req,cert))
        got={tuple(e):Fraction(c) for c,e in cert["invariants"][0]}
        expect={(0,1):6,(3,0):-2,(2,0):3,(1,0):-1}
        self.assertEqual(set(got),set(expect))
        self.assertTrue(all(got[e]*6 == k*got[(0,1)] for e,k in expect.items()))

    def test_three_quadratic_vieta_involutions_recover_a_cubic(self):
        x=p((1,(1,0,0))); y=p((1,(0,1,0))); z=p((1,(0,0,1)))
        req=dict(kind=KIND,variables=["a","b","c"],degree=3,maps={
            "flip_a":[p((3,(0,1,1)),(-1,(1,0,0))),y,z],
            "flip_b":[x,p((3,(1,0,1)),(-1,(0,1,0))),z],
            "flip_c":[x,y,p((3,(1,1,0)),(-1,(0,0,1)))]})
        self.assertEqual(discover(dict(req,degree=2))["status"],"open")
        r=discover(req)
        self.assertTrue(verify(req,r["certificate"]))
        terms={tuple(e):Fraction(c) for c,e in r["certificate"]["invariants"][0]}
        self.assertEqual(terms,{(2,0,0):terms[(2,0,0)],(0,2,0):terms[(2,0,0)],
                                (0,0,2):terms[(2,0,0)],(1,1,1):-3*terms[(2,0,0)]})
        req["separate"]={"initial":[1,1,1],"target":[1,1,3]}
        self.assertTrue(verify(req,discover(req)["certificate"]))
        req["separate"]["target"]=[0,0,0]
        self.assertEqual(discover(req)["status"],"open")

    def test_quartic_not_only_quadratic_and_cubic(self):
        # Unit time finite difference for the model s(t)=t^4+constant.
        x=p((1,(1,0))); y=p((1,(0,1)))
        req=dict(kind=KIND,variables=["time","height"],degree=4,maps={
            "step":[x+p((1,(0,0))),y+p((4,(3,0)),(6,(2,0)),(4,(1,0)),(1,(0,0)))]})
        self.assertEqual(discover(dict(req,degree=3))["status"],"open")
        r=discover(req)
        self.assertTrue(verify(req,r["certificate"]))
        terms={tuple(e):Fraction(c) for c,e in r["certificate"]["invariants"][0]}
        self.assertEqual(terms,{(4,0):terms[(4,0)],(0,1):-terms[(4,0)]})

    def test_distributive_checker_matches_grid_for_univariate_candidates(self):
        # For degree <=2 and coordinate maps of degree <=2, five distinct
        # points decide the candidate identity (maximum pullback degree 4).
        from frontier.forge.ir import digest
        for f in ([1,-1,1],[0,1,0],[0,-1,0],[1,0,0]):
            req=dict(kind=KIND,variables=["v"],degree=2,maps={
                     "f":[p(*[(c,(e,)) for e,c in enumerate(f) if c])]})
            for a,b in product([-1,0,1],repeat=2):
                if not (a or b): continue
                q=lambda t:a*t+b*t*t
                expected=all(q(sum(c*t**e for e,c in enumerate(f)))==q(t)
                             for t in range(-2,3))
                c=dict(kind=KIND,source=digest(req),claim="common_first_integral",
                       invariants=[p(*[(v,(e,)) for e,v in [(1,a),(2,b)] if v])])
                self.assertEqual(verify(req,c),expected)

    def test_nonconstant_rational_renamed_variables_and_mixed_degrees(self):
        req=dict(kind=KIND,variables=["left","right"],degree=2,maps={
            "a":[p((1,(1,0)),("1/2",(0,0))),p((1,(0,1)),(1,(1,0)),("1/4",(0,0)))]})
        r=discover(req)
        self.assertTrue(verify(req,r["certificate"]))
        self.assertEqual(discover(req),r)

    def test_registry_integrity_and_tamper(self):
        req=two_shears()
        c=discover(req)["certificate"]
        for mut in [
            lambda d:d.update(invariants=[p((1,(0,0,0)))]),
            lambda d:d.update(invariants=[p((1,(1,0,0)))]),
            lambda d:d.update(invariants=[]),
            lambda d:d.update(claim="unreachable"),
            lambda d:d.update(invariants=[p((1,(3,0,0)))]),
            lambda d:d.update(invariants=[p((True,(1,1,0)))]),
            lambda d:d.update(invariants=[p((0,(0,0,1)))]),
            lambda d:d.update(invariants=[p((1,(1,1,0)),(2,(1,1,0)),(-1,(0,0,1)))]),
            lambda d:d.update(invariants=[p((1,(1,1,0)),(-1,(1,0,1)))]),
        ]:
            bad=copy.deepcopy(c); mut(bad)
            self.assertFalse(verify(req,bad))
        changed=copy.deepcopy(req); changed["maps"]["move_a"][2]=[]
        self.assertFalse(verify(changed,c))
        # Not only a digest check: rebind the incorrect invariant to the new target.
        from frontier.forge.ir import digest
        c["source"]=digest(changed)
        self.assertFalse(verify(changed,c))

    def test_budget_exact_replay_and_no_hidden_overspend(self):
        req=two_shears(); successful=discover(req)
        for budget in [0,1,2,30,successful["work"]-1,successful["work"]]:
            result=discover(req,budget)
            self.assertLessEqual(result["work"],budget)
            self.assertEqual(result["status"]=="verified",budget>=successful["work"])
        self.assertEqual(json.loads(json.dumps(successful)),successful)

    def test_fail_closed_on_invalid_packets(self):
        req=two_shears()
        for bad in [dict(req,degree=True),dict(req,variables=["x","x","z"]),
                    dict(req,maps={"bad":[[]]}),dict(req,unexpected=1),
                    dict(req,separate={"initial":[0,0,0],"target":[0,0,"1/0"]}),
                    dict(req,maps={"bad":[p((1,(0,0,-1))),[],[]]})]:
            self.assertEqual(discover(bad)["status"],"open")
            self.assertFalse(verify(bad,{}))


if __name__=="__main__":
    unittest.main()

"""Exactness, portability and resource regressions for denominator-one specialization."""
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import unittest

from frontier.forge.invariants53 import _exact_quotient, discover, verify_bounded
from frontier.forge.ir import digest


def req():
    path=Path(__file__).resolve().parents[1]/"examples/forge53_vieta_invariant.json"
    return json.loads(path.read_text())["forge"]


class IntegralSpecialization(unittest.TestCase):
    def test_divisions_promote_to_fraction_not_float(self):
        ks=[-(2**103+9),-37,-6,-2,-1,0,1,2,6,37,2**107+5,Fraction(7,31),Fraction(-2,5)]
        for a,b in product(ks,repeat=2):
            if not b:continue
            q=_exact_quotient(a,b)
            self.assertIn(type(q),(int,Fraction))
            self.assertEqual(q,Fraction(a)/Fraction(b))

    def test_published_budget_boundary_and_nonseparation(self):
        p=req()
        low=discover(p,543)
        self.assertEqual((low["status"],low["work"]),("open",543))
        got=discover(p,544)
        self.assertEqual((got["status"],got["work"]),("verified",544))
        cert=got["certificate"]
        work=verify_bounded(p,cert)["work"]
        self.assertFalse(verify_bounded(p,cert,work-1)["accepted"])
        self.assertEqual(verify_bounded(p,cert,work),{"accepted":True,"work":work})
        p["separate"]["target"]=[0,0,0]
        self.assertEqual(discover(p)["status"],"open")

    def test_rational_transfers_with_denominator_one_spellings(self):
        # Move (x,y) by (+u,-u), with u quadratic, possibly a noninteger constant.
        # f(x,y)=x+y is invariant identically; x alone fails by direct evaluation.
        for k,b in product([1,-5,2**101+3],["1/3","-2/7","13/1",4]):
            def coord(sign,axis):
                return [[1,axis],[sign*k,[1,1]],[str(sign*Fraction(b)),[0,0]]]
            p={"kind":"polynomial_first_integrals","variables":["x","y"],"degree":1,
                "maps":{"move":[coord(1,[1,0]),coord(-1,[0,1])]}}
            witness={"kind":p["kind"],"source":digest(p),"claim":"common_first_integral",
                     "invariants":[[["1/1",[1,0]],[1,[0,1]]]]}
            self.assertTrue(verify_bounded(p,witness)["accepted"])
            self.assertTrue(verify_bounded(p,discover(p)["certificate"])["accepted"])
            witness["invariants"][0][0][0]=2
            self.assertFalse(verify_bounded(p,witness)["accepted"])


if __name__=="__main__":
    unittest.main()

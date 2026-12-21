import copy
from fractions import Fraction
from random import Random
import unittest
from logos.duality36 import solve, verify

SPEC = {"objective":[4,3],"lower":[0,0],"upper":[6,6],
        "rows":[{"a":[1,1],"b":4},{"a":[2,1],"b":6}]}

class Duality36(unittest.TestCase):
    def test_rational_duality_and_bad_certificates(self):
        d=SPEC | {"rows":[{"a":[1,1],"b":4},{"a":[2,1],"b":[11,2]}]}
        r=solve(d)
        self.assertEqual(r["status"],"proved")
        c=r["certificate"]
        self.assertEqual(c["value"],[27,2])
        self.assertEqual(verify(d,c),"proved")
        for k,v in [("point",[[9,1],[9,1]]),("value",[25,2]),("multipliers",[[-1,1]]*6)]:
            bad=copy.deepcopy(c);bad[k]=v
            self.assertEqual(verify(d,bad),"rejected")
        self.assertEqual(verify(d|{"objective":[-1,-2]},c),"rejected")

    def test_boxes_against_analytic_optimum(self):
        rng=Random(316)
        for _ in range(20):
            c=[rng.randint(-20,20) for _ in range(3)]
            a=[Fraction(rng.randint(-10,0),rng.randint(1,8)) for _ in c]
            b=[Fraction(rng.randint(0,10),rng.randint(1,8)) for _ in c]
            encode=lambda vs:[[x.numerator,x.denominator] for x in vs]
            d={"objective":c,"lower":encode(a),"upper":encode(b),"rows":[]}
            r=solve(d)
            self.assertEqual(Fraction(*r["certificate"]["value"]),sum(w*(y if w>=0 else x) for w,x,y in zip(c,a,b)))
        self.assertEqual(solve(SPEC | {"upper":[1,1]},1)["status"],"open")

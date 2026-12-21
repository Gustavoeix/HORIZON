"""Exact finite radial diffusion controls."""
import copy
from fractions import Fraction
import json
import unittest

from frontier.harness import invoke
from logos.fourier37 import solve,verify


class Fourier37(unittest.TestCase):
    def test_sharp_degree_two_mode_and_public_interface(self):
        s=dict(dimension=4,profile=[9,3,1,3,9],steps=3)
        r=invoke("FRONTIER FOURIER HEAT",dict(fourier37_spec=s,budget=1000))
        self.assertEqual(r["status"],"proved")
        c=json.loads(json.dumps(r["certificate"]))
        self.assertEqual(c["first_nonconstant_mode"],2)
        self.assertEqual(c["eigenvalues"][2],[1,2])
        self.assertEqual(c["initial_variance"],[6,1])
        self.assertEqual(c["final_variance"],[3,32])
        self.assertEqual(c["variance_bound"],[3,32])
        self.assertEqual(c["heat"],[[15,4],[3,1],[11,4],[3,1],[15,4]])
        self.assertTrue(c["attains_bound"])
        self.assertEqual(invoke("FRONTIER VERIFY",dict(fourier37_spec=s,certificate=c)),
                         {"status":"proved"})

    def test_small_physical_graph_oracle(self):
        for d in range(1,6):
            f=[Fraction((j+1)*(j+2),j+3) for j in range(d+1)]
            s=dict(dimension=d,profile=[[x.numerator,x.denominator] for x in f],steps=4)
            cert=solve(s)["certificate"]
            # Direct heat on every vertex; contains no spectral computation.
            x=[f[u.bit_count()] for u in range(1<<d)]
            for _ in range(4):
                x=[v/2+sum(x[u^(1<<j)] for j in range(d))/(2*d)
                   for u,v in enumerate(x)]
            heat=[Fraction(*r) for r in cert["heat"]]
            self.assertEqual(x,[heat[u.bit_count()] for u in range(1<<d)])
            if d>=2:
                self.assertLess(Fraction(*cert["final_variance"]),
                                Fraction(*cert["variance_bound"]))

    def test_stationarity_zero_time_and_smallest_dimension(self):
        for t in (0,4):
            s=dict(dimension=3,profile=[[1,3]]*4,steps=t)
            c=solve(s)["certificate"]
            self.assertEqual(c["heat"],[[1,3]]*4)
            self.assertIsNone(c["first_nonconstant_mode"])
            self.assertEqual(c["final_variance"],[0,1])
        s=dict(dimension=1,profile=[1,0],steps=1)
        self.assertEqual(solve(s)["certificate"]["heat"],[[1,2],[1,2]])
        s["steps"]=0
        c=solve(s)["certificate"]
        self.assertEqual(c["heat"],[[1,1],[0,1]])
        self.assertEqual(c["final_variance"],[1,4])

    def test_tampering_and_allowance(self):
        s=dict(dimension=4,profile=[9,3,1,3,9],steps=3)
        c=solve(s)["certificate"]
        for f in (lambda b:b["basis"][2].__setitem__(2,2),
                  lambda b:b["coefficients"].__setitem__(2,[0,1]),
                  lambda b:b["heat"].__setitem__(0,[4,1]),
                  lambda b:b.__setitem__("variance_bound",[99,1]),
                  lambda b:b.__setitem__("attains_bound",False)):
            b=copy.deepcopy(c); f(b)
            self.assertEqual(verify(s,b),"rejected")
        self.assertEqual(verify(dict(s,steps=4),c),"rejected")
        self.assertEqual(verify(s,dict(c,unsupported_claim=True)),"rejected")
        self.assertEqual(solve(s,budget=1)["status"],"open")
        self.assertNotIn("certificate",solve(s,budget=1))
        with self.assertRaises(ValueError):
            solve(dict(s,profile=[1.,0,0,0,1]))
        with self.assertRaises(ValueError):
            solve(dict(s,profile=[-1,0,0,0,1]))

    def test_maximum_supported_dimension(self):
        s=dict(dimension=32,profile=[[1,3]]*33,steps=64)
        r=solve(s,100000)
        self.assertEqual(r["status"],"proved")
        self.assertLessEqual(r["spent"],100000)
        self.assertEqual(verify(s,r["certificate"]),"proved")

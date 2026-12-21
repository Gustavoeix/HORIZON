import copy
import unittest
from logos.difference_synthesis import synthesize, verify, run_program


class DifferenceSynthesis(unittest.TestCase):
    def check(self, initial, forcing):
        spec = {"initial":initial, "forcing":forcing}
        cert = synthesize(spec)
        self.assertTrue(verify(spec, cert))
        # Independent iterative oracle with arbitrary constant of integration.
        ds = initial.copy()
        for i in range(30):
            self.assertEqual(run_program(cert["procedure"], i), ds[0])
            dp = sum(c*i**j for j,c in enumerate(forcing))
            ds = [v+w for v,w in zip(ds, ds[1:]+[dp])]
        return spec, cert

    def test_square_sums(self):
        spec, c = self.check([0], [0,0,1])
        n = 10**12
        self.assertEqual(run_program(c["procedure"], n), n*(n-1)*(2*n-1)//6)

    def test_nested_and_negative(self):
        self.check([4,-3,2], [3,0,-2,1])
        self.check([5,2,-3,4], [0])
        self.check([0], [0,1,0,0])
        self.check([0,1,2,3], [2**63]*13)

    def test_tamper(self):
        s,c = self.check([1,2], [3,4,5])
        for i in range(len(c["procedure"]["coefficients"])):
            bad = copy.deepcopy(c)
            bad["procedure"]["coefficients"][i] += 1
            self.assertFalse(verify(s,bad))
        self.assertFalse(verify(dict(s, forcing=[3,4,6]),c))
        self.assertFalse(verify(dict(s, initial=[1,0]),c))
        self.assertFalse(verify(s, {"status":"proved", "program":c["procedure"]}))

    def test_boundary(self):
        s,c = self.check([2],[1,3])
        self.assertNotIn("procedure", synthesize(s,budget=c["spent"]-1))
        self.assertFalse(verify(s,c,budget=c["spent"]-1))
        self.assertTrue(verify(s,c,budget=c["spent"]))
        for s in (dict(initial=[True],forcing=[1]), dict(initial=[1]*5,forcing=[0]),
                  dict(initial=[],forcing=[2]),dict(examples=[[0,2]]),
                  dict(initial=[1],forcing=[2],domain="Z")):
            with self.assertRaises(ValueError):
                synthesize(s)
        with self.assertRaises(ValueError):
            run_program(c["procedure"], -1)
        with self.assertRaises(ValueError):
            run_program(c["procedure"], True)

class LinearRecurrenceSynthesis(unittest.TestCase):
    def rollout(self, initial, forcing, multiplier, max_degree, expected):
        s = dict(initial=[initial], forcing=forcing, multiplier=multiplier,
                 max_degree=max_degree)
        c = synthesize(s)
        self.assertTrue(verify(s,c), (s,c))
        value = initial
        for n in range(24):
            self.assertEqual(run_program(c["procedure"],n), value)
            self.assertEqual(run_program(c["procedure"],n), expected(n))
            value = (sum(a*n**i for i,a in enumerate(multiplier))*value
                     + sum(b*n**i for i,b in enumerate(forcing)))
        return s,c

    def test_variable_multiplier_with_rational_monomials(self):
        # C(n,2) has non-integer monomial coefficients, but is integer-valued.
        self.rollout(0,[0,1,1,-1],[1,2],2,lambda n:n*(n-1)//2)

    def test_two_distinct_diagonal_cases(self):
        self.rollout(0,[-1,2,4,-1],[2],3,lambda n:n**3-n**2-n)
        self.rollout(3,[1],[1],1,lambda n:n+3)
        self.rollout(7,[0],[1],0,lambda n:7)
        self.rollout(0,[0],[0,1,2],0,lambda n:0)
        self.rollout(2,[3,1],[0],1,lambda n:n+2)

    def test_open_not_refutation(self):
        # This is a perfectly consistent recurrence, but has exponential growth.
        s = dict(initial=[0],forcing=[1],multiplier=[2],max_degree=16)
        self.assertNotIn("procedure",synthesize(s))
        # This recurrence also exists but has no polynomial witness.
        self.assertNotIn("procedure",synthesize(dict(s, multiplier=[0,1])))
        # A witness exists at degree 2; a lower bound on permitted search is not a disproof.
        self.assertNotIn("procedure",synthesize(dict(s, multiplier=[1],
                                                     forcing=[0,1],max_degree=1)))
        # A degree-1 candidate solves the step but not the initial-condition contract.
        s, c = self.rollout(0,[1],[1],1,lambda n:n)
        self.assertFalse(verify(dict(s,initial=[1]),c))

    def test_cannot_change_domain_multiplier_or_bound(self):
        s,c = self.rollout(0,[0,1,1,-1],[1,2],2,lambda n:n*(n-1)//2)
        self.assertFalse(verify(dict(s,multiplier=[1,3]),c))
        self.assertFalse(verify(dict(s,max_degree=1),c))
        self.assertFalse(verify(dict(s,domain="Z"),c))
        self.assertFalse(verify(dict(s,initial=[0,0]),c))
        self.assertFalse(verify(dict(s,max_degree=True),c))
        # The forgery agrees for n=0,1; exact recurrence replay still rejects.
        bad=copy.deepcopy(c)
        bad["procedure"]["coefficients"][-1]+=1
        self.assertEqual([run_program(bad["procedure"],n) for n in (0,1)], [0,0])
        self.assertFalse(verify(s,bad))
        self.assertFalse(verify(s,c,budget=c["spent"]-1))
        self.assertNotIn("procedure",synthesize(s,budget=c["spent"]-1))

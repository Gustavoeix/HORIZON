"""Operational and adversarial checks for the rational program generator."""
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction as Q
from itertools import product
from math import comb
from random import Random
import unittest

from frontier.forge.synthesis import synthesize, specialize_sum, specialize_binomial_moment


def goal(terms,variables=("k","n"),index="k",size=None):
    g = dict(kind="binomial_moment" if size else "polynomial_antidifference",
             terms=terms,variables=list(variables),index=index)
    if size: g["size"]=size
    return g


def val(rows,values):
    acc=Q(0)
    for c,exps in rows:
        t=Q(c)
        for x,e in zip(values,exps):
            t*=x**e
        acc+=t
    return acc


class ProgramSynthesisTests(unittest.TestCase):
    def test_three_solvers_agree_on_complete_univariate_grammar_slice(self):
        for coeff in product(range(-1,2),repeat=4):
            g=goal([[c,[i]] for i,c in enumerate(coeff)],["k"])
            by=[synthesize(g,policy=x)["certificate"] for x in ("auto","cegis","elimination")]
            self.assertEqual(by[0],by[1])
            self.assertEqual(by[1],by[2])
            for a,b in ((-3,7),(0,0),(4,9)):
                out=specialize_sum(by[0],lower=a,upper=b,parameters={})
                self.assertEqual(Q(out),sum(val(g["terms"],[k]) for k in range(a,b)))

    def test_cegis_observations_need_not_start_at_zero(self):
        # P=(k)_3: points 0,1,2 agree with the initial zero candidate.
        g=goal([["1",[3]],["-3",[2]],["2",[1]]],["k"])
        r=synthesize(g,policy="cegis")
        self.assertEqual(r["trace"][0]["counterexamples"],[3])
        self.assertEqual(Q(specialize_sum(r["certificate"],lower=0,upper=15,parameters={})),
                         6*comb(15,4))

    def test_earned_shift_template_and_parameter_sharing(self):
        # Δ(k-1)^4 and its independent parameter multiple.
        cs=[-1,4,-6,4]
        g=goal([[v*b,[i,j]] for i,v in enumerate(cs) for j,b in [(0,1),(2,3)]])
        r=synthesize(g)
        self.assertEqual(r["trace"][0]["operator"],"typed_shifted_power")
        self.assertEqual(r["trace"][0]["shift"],-1)
        self.assertEqual(r["trace"][1]["operator"],"shared_subexpression")
        self.assertEqual(Q(specialize_sum(r["certificate"],lower=-2,upper=8,parameters={"n":"-7/3"})),
            sum(val(g["terms"],[k,Q(-7,3)]) for k in range(-2,8)))

    def test_random_independent_symmetric_lattice_slices(self):
        r=Random(990313)
        for ri in range(24):
            ts=[[str(Q(r.randrange(-5,6),r.randint(1,7))),[r.randrange(3),r.randrange(7),r.randrange(2)]]
                for _ in range(7)]
            g=goal(ts,("p","k","t"))
            for policy in ("cegis","elimination"):
                cert=synthesize(g,policy=policy)["certificate"]
                a,b=(r.randrange(-5,3),r.randrange(3,9))
                p,t=Q(r.randrange(6),3),Q(-2,5)
                wanted=sum(val(ts,[p,k,t]) for k in range(a,b))
                got=specialize_sum(cert,lower=a,upper=b,parameters={"p":str(p),"t":str(t)})
                self.assertEqual(Q(got),wanted)

    def test_unknown_and_guarded_input_not_impossibility(self):
        bad=[goal([[1,[False,1]]]),goal([[False,[1,0]]]),goal([["0/0",[0,0]]]),
             goal([[1,[17,0]]]),goal([[1,[2,-1]]]),goal([[1.0,[0,0]]]),
             goal([[1,[1,0]]],("x","x"),"x"),{"kind":"unrecognized"}]
        for inp in bad:
            self.assertEqual(synthesize(inp)["status"],"open")
        g=goal([[2,[3,0]],[-3,[1,2]]])
        full=synthesize(g)["work"]
        for cap in range(full):
            u=synthesize(g,budget=cap)
            self.assertEqual(u["status"],"open")
            self.assertLessEqual(u["work"],cap)
        self.assertEqual(synthesize(g,budget=full)["status"],"candidate")

    def test_library_hints_rechecked_against_full_obligation(self):
        g=goal([[2,[1,0]],["1/3",[1,1]]])
        cert=synthesize(g)["certificate"]
        hints=[{"terms":[["1",[0,0]]]}, {"terms":[["1",[17,0]]]}, {"terms":cert["primitive"]}]
        r=synthesize(g,macros=hints)
        self.assertEqual(r["trace"],[{"operator":"checked_library_macro"}])
        self.assertEqual(r["certificate"],cert)
        g["terms"][0][0]=3
        # An old candidate must never count as applicable after changing P.
        self.assertNotIn({"operator":"checked_library_macro"},synthesize(g,macros=hints)["trace"])

    def test_binomial_central_moments_as_universal_closed_forms(self):
        # Independent classical closed forms of centered symmetric-walk moments.
        for d,want in [(3,{}),(4,{1:-2,2:3}),(5,{}),(6,{1:16,2:-30,3:15})]:
            terms=[[(-1)**(d-i)*2**i*comb(d,i),[i,d-i]] for i in range(d+1)]
            g=goal(terms,size="n")
            cert=synthesize(g)["certificate"]
            actual={e[1]:Q(c) for c,e in cert["remainder"]}
            self.assertEqual(actual,want)
            for n in range(13):
                result=specialize_binomial_moment(cert,size=n,parameters={})
                self.assertEqual(Q(result),sum(comb(n,k)*(2*k-n)**d for k in range(n+1)))

    def test_binomial_formula_random_rational_and_parameter_permutations(self):
        rng=Random(893)
        for _ in range(18):
            P=[[str(Q(rng.randrange(-15,16),rng.randrange(1,8))),[rng.randrange(4),rng.randrange(3),rng.randrange(5)]]
               for _ in range(9)]
            g=goal(P,("z","m","j"),index="j",size="m")
            cert=synthesize(g)["certificate"]
            for z,m in ((Q(-2,3),0),(Q(2,5),1),(Q(3,2),12)):
                got=specialize_binomial_moment(cert,size=m,parameters={"z":str(z)})
                self.assertEqual(Q(got),sum(comb(m,j)*val(P,[z,m,j]) for j in range(m+1)))

    def test_binomial_domain_and_budget_closures(self):
        g=goal([[1,[2,1]]],size="n")
        for bad in (dict(g,size="k"),dict(g,size="absent"),dict(g,terms=[[1,[16,16]]])):
            self.assertEqual(synthesize(bad)["status"],"open")
        cap=synthesize(g)["work"]
        for b in range(cap):
            got=synthesize(g,budget=b)
            self.assertEqual(got["status"],"open")
            self.assertLessEqual(got["work"],b)
        c=synthesize(g)["certificate"]
        for m in (-1, True, 5000):
            with self.assertRaises(ValueError):
                specialize_binomial_moment(c,size=m,parameters={})

    def test_interval_specialization_bounded_domains(self):
        g=goal([[1,[4,0]]])
        c=synthesize(g)["certificate"]
        for bounds in [(2,1),(False,1),(1,1.5)]:
            with self.assertRaises(ValueError):
                specialize_sum(c,lower=bounds[0],upper=bounds[1],parameters={"n":0})
        for params in ({},{"n":"0/0"},{"n":"1.5"}):
            with self.assertRaises(ValueError):
                specialize_sum(c,lower=0,upper=4,parameters=params)

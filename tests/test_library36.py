import copy
from fractions import Fraction
from itertools import product
from random import Random
import unittest

from logos.library36 import constructive_local_lemma, solve, verify, verify_local_lemma


def asymmetric_star():
    return {
        "biases":[[1,2]]*24,
        "forbidden":[[[i,1] for i in range(12)]]
        + [[[i,1],[12+i,1]] for i in range(12)],
    }


def satisfies(s,a):
    return all(any(a[v]!=b for v,b in t) for t in s["forbidden"])


class ExactLocalLemma(unittest.TestCase):
    def test_connected_star_requires_asymmetry(self):
        s=asymmetric_star(); r=solve(s)
        self.assertEqual(r["status"],"proved")
        self.assertTrue(satisfies(s,r["assignment"]))
        self.assertEqual(verify(s,r["certificate"]),"proved")
        self.assertGreater(r["resamples"],0)
        self.assertNotEqual(r["certificate"]["weights"][0],r["certificate"]["weights"][1])
        # Uniform x would require 1/4 <= x(1-x), forcing x=1/2.
        x=Fraction(1,2)
        self.assertEqual(x*(1-x),Fraction(1,4))
        self.assertLess(x*(1-x)**12,Fraction(1,2**12))
        forged=copy.deepcopy(r["certificate"])
        forged["weights"]=[[1,2]]*13
        forged["ideal_expected_resamples_bound"]=[13,1]
        self.assertFalse(verify_local_lemma(s,forged)["valid"])

    def test_forged_assignment_weights_expectation_and_scope(self):
        s=asymmetric_star();c=solve(s)["certificate"]
        self.assertFalse(verify_local_lemma(s,c|{"assignment":[1]*24})["valid"])
        self.assertFalse(verify_local_lemma(s,c|{"ideal_expected_resamples_bound":[0,1]})["valid"])
        bad=copy.deepcopy(c);bad["weights"][1]=[1,4096]
        self.assertFalse(verify_local_lemma(s,bad)["valid"])
        changed=copy.deepcopy(s);changed["biases"][0]=[3,4]
        self.assertFalse(verify_local_lemma(changed,c)["valid"])

    def test_finite_failure_is_open(self):
        s=asymmetric_star()
        r=constructive_local_lemma(s,max_resamples=0)
        self.assertEqual(r["status"],"open")
        self.assertNotIn("certificate",r)
        self.assertEqual(solve(s,budget=1)["status"],"open")
        c=solve(s)["certificate"]
        self.assertFalse(verify_local_lemma(s,c,budget=1)["valid"])
        # A satisfiable instance for which this set of LLL inequalities fails.
        t={"biases":[[1,2],[1,2]],"forbidden":[[[0,0]],[[0,0],[1,1]]]}
        self.assertTrue(satisfies(t,[1,0]))
        self.assertEqual(solve(t)["status"],"open")

    def test_two_color_overlap_family(self):
        n=18
        edges=[[(j+t)%n for t in range(6)] for j in range(n)]
        s={"biases":[[1,2]]*n,
           "forbidden":[[[i,v] for i in e] for e in edges for v in (0,1)]}
        r=solve(s)
        self.assertEqual(r["status"],"proved")
        self.assertTrue(all(len({r["assignment"][i] for i in e})==2 for e in edges))

    def test_seeded_finite_oracle_on_new_biased_instances(self):
        rng=Random(937271)
        checked=0
        for trial in range(48):
            patterns=set()
            while len(patterns)<5:
                patterns.add(tuple(sorted((i,rng.randrange(2)) for i in rng.sample(range(10),6))))
            s={"biases":[[rng.choice((3,4,5)),8] for _ in range(10)],
               "forbidden":[[list(x) for x in e] for e in sorted(patterns)]}
            r=solve(s)
            self.assertEqual(r["status"],"proved")
            good={a for a in product((0,1),repeat=10) if satisfies(s,a)}
            self.assertIn(tuple(r["assignment"]),good)
            checked+=1
        self.assertEqual(checked,48)

    def test_unsupported_domains_and_duplicate_variables(self):
        s=asymmetric_star()
        for bad in (
            s|{"biases":[[1,3]]*24},
            s|{"biases":[[0,2]]*24},
            s|{"forbidden":[[[0,0],[0,1]]]},
            s|{"forbidden":[[[0,0]],[[0,0]]]},
            s|{"forbidden":[[[True,0]]]},
        ):
            with self.assertRaises(ValueError):
                solve(bad)

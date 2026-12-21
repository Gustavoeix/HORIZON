import copy
from itertools import product
import unittest

from logos.additive37 import solve, verify, verify_additive_certificate


def defect_two():
    return {"A":[0,1,3,4,6],"B":[0,1,2,3,4]}


class AdditiveCertificate(unittest.TestCase):
    def test_constructive_path_stronger_than_energy_here(self):
        s=defect_two();r=solve(s)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(verify(s,r["certificate"]),"proved")
        self.assertEqual((r["sumset_size"],r["energy"],r["defect"]),(11,67,2))
        self.assertEqual(r["audit"]["cs_lower"],10)
        self.assertEqual(r["audit"]["path_lower"],11)
        self.assertEqual(r["certificate"]["extra_sums"],[2,6])
        self.assertEqual(r["inverse"]["A_runs"]["upper_bound"],3)
        runs=r["inverse"]["A_runs"]["runs"]
        self.assertEqual([z["start"] for z in runs],[0,3,6])
        self.assertEqual([z["length"] for z in runs],[2,2,1])

    def test_minimum_and_cs_equality_are_distinct(self):
        s={"A":[0,-9,-6,-3],"B":[8,2,5]}
        r=solve(s)
        self.assertEqual(r["defect"],0)
        self.assertEqual(r["inverse"]["minimum_case"]["A"]["step"],3)
        self.assertEqual(r["inverse"]["minimum_case"]["B"]["step"],3)
        r=solve({"A":[0,1,2],"B":[0,10,20]})
        self.assertTrue(r["audit"]["cs_equality"])
        self.assertEqual(r["audit"]["cs_lower"],9)
        self.assertLess(r["audit"]["path_lower"],9)
        self.assertNotIn("minimum_case",r["inverse"])

    def test_forged_evidence_and_scope(self):
        s=defect_two(); c=solve(s)["certificate"]
        for patch in (
            {"energy":c["energy"]+1},
            {"extra_sums":[2,2]},
            {"path":"DDD"},
            {"representations":c["representations"][:-1]},
        ):
            with self.subTest(patch=patch):
                self.assertFalse(verify_additive_certificate(s,c|patch)["valid"])
        forged=copy.deepcopy(c)
        forged["representations"][0][1]=2
        self.assertFalse(verify_additive_certificate(s,forged)["valid"])
        self.assertFalse(verify_additive_certificate(s|{"B":[0,1,2,3,8]},c)["valid"])

    def test_budget_invalid_set_and_conditional_inverse(self):
        s=defect_two()
        self.assertEqual(solve(s,budget=1)["status"],"open")
        self.assertNotIn("certificate",solve(s,budget=1))
        self.assertFalse(verify_additive_certificate(s,solve(s)["certificate"],budget=1)["valid"])
        for raw in ([0,0],[True,1],[],[0,1000001]):
            with self.assertRaises(ValueError):
                solve(s|{"A":raw})
        r=solve({"A":[0,20,40],"B":[0,1,2]})
        self.assertGreaterEqual(r["defect"],2)
        self.assertNotIn("A_runs",r["inverse"])

    def test_961_independent_support_and_quadruple_controls(self):
        sets=[[i-2 for i in range(5) if mask>>i&1] for mask in range(1,32)]
        tested=0
        for A,B in product(sets,repeat=2):
            s={"A":A,"B":B}
            r=solve(s)
            sums=[a+b for a,b in product(A,B)]
            self.assertEqual(r["status"],"proved")
            self.assertEqual(r["sumset_size"],len(set(sums)))
            self.assertEqual(r["energy"],sum(x==y for x,y in product(sums,repeat=2)))
            self.assertLessEqual(r["certified_lower"],len(set(sums)))
            tested+=1
        self.assertEqual(tested,961)

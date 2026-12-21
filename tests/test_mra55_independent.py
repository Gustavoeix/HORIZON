"""Independent tests for the frozen external-oracle fixtures."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"benchmarks"))
from mra55_independent import packets, horn_oracle, recurrence_oracle

class IndependentMRA(unittest.TestCase):
    def test_precommitted_oracles(self):
        cases={name:o for name,_,o in packets()}
        self.assertEqual(cases["share-once"]["min"],8)
        self.assertEqual(cases["share-once"]["subsets"],128)
        self.assertIsNone(cases["unsupported-cycle"]["min"])
        self.assertTrue(cases["repeated"]["true"])
        self.assertEqual((cases["delayed-error"]["actual"],cases["delayed-error"]["target"]),("7","5"))
    def test_no_shortcut_can_add_an_axiom(self):
        from frontier.forge.engine import research,verify
        rows=list(packets())
        _,p,_=rows[3]
        q=research(p,budget=10000)
        self.assertTrue(verify(p,q["certificate"])["accepted"])
        q["certificate"]["receipt"]["steps"]=["claim_target"]
        self.assertFalse(verify(p,q["certificate"])["accepted"])
    def test_basis_for_general_target_not_just_initial_pair(self):
        p={"initial":[0,1],"coefficients":[-1,2],"target":[{"base":1,"polynomial":[0,1]}]}
        self.assertTrue(recurrence_oracle(p)["true"])
        p["target"][0]["polynomial"]=[0,2,-1]
        self.assertEqual(recurrence_oracle(p)["witness_index"],2)

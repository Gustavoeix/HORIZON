from copy import deepcopy
from fractions import Fraction
from tempfile import TemporaryDirectory
import unittest
from frontier.harness import invoke

ADDITIVE={"A":[0,1,3,4,6],"B":[0,1,2,3,4]}
SERIES={"kind":"real_zeta","exponent":2,"cutoff":32}
FOURIER={"dimension":4,"profile":[9,3,1,3,9],"steps":3}
STABILITY={"kind":"mantel_stability","vertices":5,"edges":[[0,1],[1,2],[2,3],[3,4],[4,0]]}
SDP={"kind":"maxcut","vertices":3,"edges":[[0,1],[1,2],[0,2]]}
METHODS = [
    ("additive37","additive37_spec","ADDITIVE ENERGY", ADDITIVE),
    ("analytic37","analytic37_spec","ANALYTIC SERIES", SERIES),
    ("fourier37","fourier37_spec","FOURIER HEAT", FOURIER),
    ("stability37","stability37_spec","GRAPH STABILITY", STABILITY),
    ("sdp37","sdp37_spec","SEMIDEFINITE", SDP),
]


class Methods37Integration(unittest.TestCase):
    def test_public_output_with_concrete_checks(self):
        for _, field, command, spec in METHODS:
            with self.subTest(command=command):
                r=invoke(command,{field:spec})
                self.assertIn(r["status"],{"proved","optimal_sdp","certified_bounds"},r)
                c=r["certificate"]
                v=invoke("VERIFY",{field:spec,"certificate":c})
                self.assertIn(v["status"],{"proved","optimal_sdp","certified_bounds"},v)
                bad=deepcopy(c)
                bad["unexpected_evidence"]=None
                self.assertNotIn(invoke("VERIFY",{field:spec,"certificate":bad})["status"],
                                 {"proved","optimal_sdp","certified_bounds"})
                if field=="additive37_spec":
                    self.assertEqual((r["sumset_size"],r["energy"]),(11,67))
                elif field=="analytic37_spec":
                    lo,hi=(Fraction(*x) for x in c["interval"])
                    self.assertTrue(Fraction(1644,1000)<lo<=hi<Fraction(1646,1000))
                elif field=="fourier37_spec":
                    self.assertEqual(r["final_variance"],[3,32])
                    self.assertTrue(r["attains_bound"])
                elif field=="stability37_spec":
                    self.assertEqual(r["statistics"]["edit_count"],3)
                elif field=="sdp37_spec":
                    self.assertEqual(r["status"],"optimal_sdp")
                    self.assertEqual(r["dual_value"],[9,4])

    def test_one_mission_replays_all_five_and_keeps_open_question_open(self):
        with TemporaryDirectory() as root:
            tasks=[dict(kind=k,label=label,spec=spec,work=10000) for k,_,label,spec in METHODS]
            invoke("RESEARCH START",dict(mission="method-37",question="Open comparison, not proved by local tasks",
                                         tasks=tasks,budget=50000),root)
            for _ in tasks:
                r=invoke("RESEARCH STEP",dict(mission="method-37"),root)
                self.assertTrue(r["certified"],r)
                self.assertEqual(r["global_question"],"open/unassessed")
            r=invoke("RESEARCH REPLAY",dict(mission="method-37"),root)
            self.assertEqual(len(r["checks"]),5)
            self.assertEqual(r["global_question"],"open/unassessed")

    def test_mixed_and_missing_certificates_rejected(self):
        with self.assertRaises(ValueError):
            invoke("VERIFY",{"stability37_spec":STABILITY,"lp36_spec":{},"certificate":{}})
        with self.assertRaises(ValueError):
            invoke("VERIFY",{"additive37_spec":ADDITIVE})

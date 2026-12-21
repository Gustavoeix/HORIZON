import copy
from fractions import Fraction
import itertools
import os
from pathlib import Path
import unittest
from frontier.forge import learning51 as L


class HistoricalLearning51(unittest.TestCase):
    def setUp(self):
        self.d={"atoms":[["a",0,"3/2"],["a",1,1],["a",1,2],["b",0,0]]}
        self.g={"objects":{"X":{"type":"observation_space"}},"relations":[{"type":"weighted_labeled_observations","on":"X",**self.d}],"target":{"type":"unavoidable_error","on":"X"}}

    def test_source_links_and_status(self):
        d=L.audit_corpus51()
        self.assertEqual((d["source_linked_records"],d["manuscripts"]),(24749,756))
        self.assertEqual(len({r["trajectory"] for r in d["proof_fragments"]}),2)
        self.assertFalse(d["source_replayed_this_invocation"])
        self.assertEqual(d["full_historical_proofs_verified"],0)
        self.assertEqual(d["source_controls"][2]["proposed_lower_bound"],"6")

    def test_pinned_original_if_supplied(self):
        if os.getenv("FRONTIER_M336_TEX"):
            self.assertTrue(L.audit_corpus51(source_path=os.environ["FRONTIER_M336_TEX"])["source_replayed_this_invocation"])
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as td:
            p=Path(td)/"source.tex";p.write_text("unrelated source")
            with self.assertRaises(ValueError):L.audit_corpus51(source_path=p)

    def test_kernel_universal_local(self):
        self.assertTrue(L._recheck_kernel(L._kernel_proof()))
        bad=L._kernel_proof();bad[1][-1]=bad[1][-2]
        self.assertFalse(L._recheck_kernel(bad))
        self.assertFalse(L._recheck_kernel([[0,1,0,0,1]]*4))

    def test_antiunification_sorts_and_shared_references(self):
        a=L._ir("half");b=L._ir("sister")
        term=L.antiunify51(a,b)
        self.assertEqual(term[1][1][1],term[2][1][1])
        b[-1].pop()
        with self.assertRaises(ValueError):L.antiunify51(a,b)
        with self.assertRaises(ValueError):L._compile([L.ROWS[0],L.ROWS[0]])

    def test_81_integer_tables(self):
        for weights in itertools.product(range(3),repeat=4):
            inst={"atoms":[["AB"[i//2],i%2,w] for i,w in enumerate(weights)]}
            cert=L.ambiguity51(inst)
            self.assertTrue(L.verify_ambiguity51(inst,cert))
            self.assertEqual(Fraction(cert["lower_bound"]),L._brute51(inst["atoms"])[0])

    def test_certificate_attacks(self):
        good=L.ambiguity51(self.d)
        self.assertTrue(L.verify_ambiguity51(self.d,good))
        for k in range(7):
            c=copy.deepcopy(good)
            if k==0:c["lower_bound"]="-1"
            elif k==1:c["pairs"][0][0]=-1
            elif k==2:c["pairs"][0][2]="-1/2"
            elif k==3:c["pairs"][0][2]="29"
            elif k==4:c["pairs"][0][1]=0
            elif k==5:c["achieving_decoder"]["a"]=0
            else:c["achieving_decoder"]["a"]=True
            self.assertFalse(L.verify_ambiguity51(self.d,c))
        for bad in ([["a",False,1]],[["a",1,-1]],[["a",1,0.5]],[["a",3,1]],[["",1,1]]):
            with self.assertRaises(ValueError):L.ambiguity51({"atoms":bad})

    def test_source_guards(self):
        for args in (("height-gap",[0,1],[1],0,4,2),("height-gap",[-4,2],[],0,4,1),
                     ("paired-launch",[0,1],[1],0,2,[0,1]),("paired-launch",[0,1],[],0,1,[2,0])):
            with self.assertRaises(ValueError):L.replay_source51(*args)
        for s in L.source_controls51():self.assertGreaterEqual(Fraction(s["attained_error"]),Fraction(s["proposed_lower_bound"]))

    def test_design_rechecks_every_cheaper_mask(self):
        d={"worlds":[["00",0,1],["11",1,2]],"costs":[3,5],"max_error":0}
        c=L.select_sensor51(d)
        self.assertTrue(L.verify_sensor51(d,c));self.assertEqual(c["cost"],"3")
        for k in range(3):
            bad=copy.deepcopy(c)
            if k==0:bad["cheaper"]=[]
            elif k==1:bad["cost"]="1"
            else:bad["cheaper"][0][1]["pairs"]=[]
            self.assertFalse(L.verify_sensor51(d,bad))
        d["worlds"]=[["00",0,1],["00",1,1]]
        c=L.select_sensor51(d)
        self.assertIsNone(c["mask"]);self.assertTrue(L.verify_sensor51(d,c))
        c["cheaper"]=c["cheaper"][:-1];self.assertFalse(L.verify_sensor51(d,c))

    def test_structural_budget_and_focus(self):
        d=L.discover(self.g,budget=4)
        self.assertTrue(d["verified"]);self.assertEqual(d["work_used"],4)
        self.assertTrue(L.verify_candidate(self.g,d["certificate"]))
        self.assertFalse(L.discover(self.g,budget=3)["verified"])
        self.assertFalse(L.discover(self.g,budget=100,ablate=["historical_learning"])["verified"])
        self.g["target"]["min"]=2
        self.assertFalse(L.verify_candidate(self.g,d["certificate"]))
        self.assertFalse(L.discover(self.g,budget=100)["verified"])

    def test_library_controls_and_transfer(self):
        a=L.transfer_benchmark51();self.assertEqual(a["minimum_sensor_cost"],"5")
        q=L.library_controls51()["configurations"]
        self.assertEqual([q[k]["solved"] for k in ("empty","existing","new_specialized","generalized")],[1,1,2,4])


if __name__=="__main__":unittest.main()

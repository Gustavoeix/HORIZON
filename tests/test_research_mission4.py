from tempfile import TemporaryDirectory
from unittest import TestCase

from frontier.harness import invoke


GRAPH=dict(left=["a","b"],right=["u"],edges=[["a","u"],["b","u"]])
TILE=dict(board=[[0,0],[1,0],[0,1],[1,1]],tiles=[[[0,0],[1,0]]],motion="translations")


class PersistentResearch(TestCase):
    data=dict(mission="bounded-study",question="A general conjecture remains separate from these witnesses.",
              budget=9000,tasks=[dict(kind="hall",label="Hall obstruction",spec=GRAPH,work=2000),
                                 dict(kind="tiling",label="Constructive check",spec=TILE,work=5000)])

    def test_journal_and_scope_across_steps(self):
        with TemporaryDirectory() as root:
            h=invoke("RESEARCH START",self.data,root)
            stopped=invoke("RESEARCH STEP",dict(mission="bounded-study",max_work=100),root)
            self.assertEqual(stopped["checkpoint"],h["checkpoint"])
            first=invoke("RESEARCH STEP",dict(mission="bounded-study"),root)
            self.assertTrue(first["certified"],first)
            self.assertEqual(first["result"]["status"],"refuted")
            replica=invoke("RESEARCH BRANCH",dict(mission="bounded-study",name="copy"),root)
            self.assertEqual(replica["checkpoint"],first["checkpoint"])
            last=invoke("RESEARCH STEP",dict(mission="bounded-study"),root)
            self.assertTrue(last["certified"],last)
            a=invoke("RESEARCH STATUS",dict(mission="bounded-study"),root)
            self.assertEqual((a["status"],a["steps"],a["charged"]),("exhausted",2,7000))
            self.assertEqual(a["global_question"],"open/unassessed")
            self.assertEqual(invoke("RESEARCH STATUS",dict(mission="copy"),root)["steps"],1)
            check=invoke("RESEARCH REPLAY",dict(mission="bounded-study"),root)
            self.assertEqual([x["status"] for x in check["checks"]],["refuted","tileable"])
            early=invoke("RESEARCH REPLAY",dict(mission="bounded-study",checkpoint=first["checkpoint"]),root)
            self.assertEqual(len(early["checks"]),1)
            with self.assertRaises(ValueError):
                invoke("RESEARCH REPLAY",dict(mission="copy",checkpoint=last["checkpoint"]),root)

    def test_no_imported_premises_and_no_duplicate_work(self):
        with TemporaryDirectory() as root:
            duplicated=dict(self.data,tasks=self.data["tasks"]+[self.data["tasks"][0]])
            with self.assertRaises(ValueError):invoke("RESEARCH START",duplicated,root)
            # A control is never allowed to overwrite the open problem.
            with self.assertRaises(ValueError):invoke("RESEARCH START",dict(self.data,global_question="solved"),root)
            with self.assertRaises(ValueError):invoke("VERIFY",dict(graph_spec=GRAPH,tiling_spec=TILE,certificate={}),root)

    def test_positive_local_cycle_and_a_tampered_witness(self):
        g={"vertices":10,"min_degree":3,
           "edges":[[i,(i+1)%5] for i in range(5)]+[[i,i+5] for i in range(5)]
                   +[[i+5,(i+2)%5+5] for i in range(5)]}
        r=invoke("GRAPH POWER CYCLE",dict(power_cycle_spec=g))
        self.assertEqual((r["status"],r["length"]),("proved",8))
        bad=dict(r["certificate"],cycle=[0,1,2,3])
        self.assertEqual(invoke("VERIFY",dict(power_cycle_spec=g,certificate=bad))["status"],"rejected")
        self.assertEqual(invoke("GRAPH POWER CYCLE",dict(power_cycle_spec=g,budget=1))["status"],"open")

    def test_extend_exhausted_journal_without_losing_receipts(self):
        with TemporaryDirectory() as root:
            one=dict(self.data,tasks=self.data["tasks"][:1],budget=2000)
            invoke("RESEARCH START",one,root)
            first=invoke("RESEARCH STEP",{"mission":"bounded-study"},root)
            finished=invoke("RESEARCH STATUS",dict(mission="bounded-study",full=True),root)
            i=finished["state"]["results"][0]["task_id"]
            self.assertEqual(finished["status"],"exhausted")
            with self.assertRaises(ValueError):
                invoke("RESEARCH EXTEND",dict(mission="bounded-study",tasks=self.data["tasks"][1:],
                                             reason="irrelevant link",extra_work=5000,based_on=["forged"]),root)
            a=invoke("RESEARCH EXTEND",dict(mission="bounded-study",tasks=self.data["tasks"][1:],
                          extra_work=5000,reason="The first obstruction has been archived; check a different contract.",based_on=[i]),root)
            self.assertEqual(a["remaining"],5000)
            self.assertEqual(invoke("RESEARCH STEP",dict(mission="bounded-study"),root)["status"],"advanced")
            self.assertEqual(len(invoke("RESEARCH REPLAY",dict(mission="bounded-study"),root)["checks"]),2)
            old=invoke("RESEARCH REPLAY",dict(mission="bounded-study",checkpoint=first["checkpoint"]),root)
            self.assertEqual(len(old["checks"]),1)

import copy
from tempfile import TemporaryDirectory
import unittest

from frontier.harness import invoke


class ResearchCycle(unittest.TestCase):
    request = {"goal":["implies","p",["and","p","q"]],"objects":{"p":"Bool","q":"Bool"}}
    theorem = {"goal":["implies","p","p"],"objects":{"p":"Bool"}}

    def test_plan_preserves_assumptions_and_does_not_claim_proof(self):
        out=invoke("PLAN",self.request)
        self.assertEqual(out["status"],"proposal")
        self.assertEqual(out["obligations"],[{"goal":"q","context":("p",)}])

    def test_cycle_recheck_cache_and_scope(self):
        with TemporaryDirectory() as root:
            run=invoke("CYCLE",dict(self.theorem,operators=["search"]),root)
            self.assertEqual((run["status"],run["verification"]),("proved","replayed"))
            cert=run["certificate"]
            self.assertEqual(invoke("MEMORIZE",dict(self.theorem,certificate=cert),root)["status"],"stored")
            self.assertEqual(invoke("RECALL",self.theorem,root)["status"],"proved")
            self.assertEqual(invoke("CYCLE",dict(self.theorem,reuse=True),root)["training"],False)
            self.assertEqual(invoke("RECALL",dict(self.theorem,evaluation=True),root)["status"],"disabled")
            self.assertEqual(invoke("RECALL",self.request,root)["status"],"miss")
            self.assertEqual(invoke("MEMORIZE",dict(self.request,certificate=cert),root)["status"],"rejected")
            forged=copy.deepcopy(cert);forged["evidence"]={}
            self.assertEqual(invoke("MEMORIZE",dict(self.theorem,certificate=forged),root)["status"],"rejected")
            shorter=invoke("COMPRESS",dict(self.theorem,certificate=cert),root)
            self.assertIn(shorter["status"],("compressed","unchanged"))

    def test_optional_bypass_and_stagnation(self):
        with TemporaryDirectory() as root:
            run=invoke("CYCLE",dict(self.theorem,budget=1,estimated_local_work=2,host_ready=True),root)
            self.assertEqual(run["status"],"bypass")
            r={"action":"search","before":"same","cost":4,"reward":0}
            out=invoke("META REVIEW",{"result":{"events":[r,r]}})
            self.assertEqual(out["status"],"review")
            self.assertTrue(out["stagnation"])
            self.assertEqual(out["avoid"][0]["attempts"],2)

    def test_distillation_and_conjecture_certificates(self):
        d=dict(objects={"p":"Bool","q":"Bool"},context=["p","q"],goal="p",budget=100)
        with TemporaryDirectory() as root:
            old=invoke("SEARCH",dict(d,full=True),root)["attempts"][-1]
            new=invoke("DISTILL",dict(d,certificate=old),root)
            self.assertEqual(new["context"],["p"])
            self.assertEqual(new["removed"],1)
            self.assertLessEqual(new["search_work"],100)
            c=invoke("CONJECTURES",dict(d,context=[],candidates=[True,False,True]),root)
            self.assertEqual([v["status"] for v in c["outcomes"]],["refuted","proved","refuted"])

    def test_host_proposal_is_tied_to_exact_goal(self):
        with TemporaryDirectory() as root:
            d=self.theorem
            h=invoke("HOST HANDOFF",dict(d,agents=6),root)
            self.assertEqual((h["requested_model"],h["requested_effort"]),("gpt-6.2-astra","ultra"))
            old=invoke("SEARCH",dict(d,full=True),root)["attempts"][-1]
            p=dict(certificate=old,goal_digest=h["goal_digest"])
            self.assertEqual(invoke("HOST REVIEW",dict(d,**p),root)["status"],"proved")
            self.assertEqual(invoke("HOST REVIEW",dict(self.request,**p),root)["status"],"rejected")

    def test_exact_index_is_metadata_not_a_hypothesis(self):
        with TemporaryDirectory() as root:
            d={"goal":"p","context":["p"],"objects":{"p":"Bool"}}
            cert=invoke("SEARCH",dict(d,full=True),root)["attempts"][-1]
            self.assertEqual(invoke("MEMORIZE",dict(d,certificate=cert),root)["status"],"stored")
            q={"goal":"p","objects":{"p":"Bool"}}
            self.assertEqual({e["relation"] for e in invoke("KNOWLEDGE",q,root)["edges"]},
                             {"premise","conclusion"})
            self.assertEqual(invoke("RECALL",q,root)["status"],"miss")
            self.assertEqual(invoke("KNOWLEDGE",dict(q,evaluation=True),root)["status"],"disabled")

    def test_equal_trial_never_promotes(self):
        d=dict(cases=[dict(family="logic",goal=True)],baseline="deduce",candidate="search",budget=20)
        with TemporaryDirectory() as root:
            a=invoke("STRATEGY TRIAL",d,root)
            self.assertEqual(a["status"],"not_promoted")
            self.assertTrue(a["mandatory_approval"])

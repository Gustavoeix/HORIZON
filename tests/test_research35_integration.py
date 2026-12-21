from tempfile import TemporaryDirectory
import unittest
from frontier.harness import invoke

PREMISES = {"facts":["a","b","unused"],"rules":[{"if":["a","b"],"then":"p"}],"goal":"p"}
METHOD = {"kind":"graph_orbits","vertices":4,"edges":[[0,1],[1,2],[2,3],[3,0]],
          "policy":"proper","colors":3,"quota":None,"generators":[[1,2,3,0], [0,3,2,1]]}

class ContractIntegration(unittest.TestCase):
    def test_real_task_round_trip(self):
        with TemporaryDirectory() as root:
            req = {"mission":"audit35","question":"Does the general conjecture follow? Still an open label.",
                   "tasks":[{"kind":"premise35","label":"Premise diagnostic","spec":PREMISES,"work":600},
                            {"kind":"methods35","label":"Square orbits","spec":METHOD,"work":30000}],
                   "budget":30600}
            initial = invoke("RESEARCH START",req,root)
            self.assertEqual(initial["global_question"], "open/unassessed")
            for label in ("Premise diagnostic","Square orbits"):
                r=invoke("RESEARCH STEP",{"mission":"audit35"},root)
                self.assertTrue(r["certified"], r)
                self.assertEqual(r["result"]["task"],label)
            replay=invoke("RESEARCH REPLAY",{"mission":"audit35"},root)
            self.assertEqual([r["status"] for r in replay["checks"]],["proved","proved"])
            self.assertEqual(replay["global_question"],"open/unassessed")

    def test_mixed_contracts_are_rejected_and_fake_monitor_has_no_authority(self):
        with self.assertRaises(ValueError):
            invoke("VERIFY",{"methods35_spec":METHOD,"premise_spec":PREMISES,"certificate":{}})
        with self.assertRaises(ValueError):
            invoke("PREMISE AUDIT",{"premise_spec":PREMISES,"certificate":{}})

    def test_deep_search_resumes_and_replays_at_the_entry_point(self):
        p = dict(objects={a:"Bool" for a in "pqr"},context=list("pqr"),
                 goal=["and",["and","p","q"],["and","q","r"]])
        out = invoke("DEEP SEARCH",{"problem":p,"budget":1})
        self.assertEqual(out["status"], "suspended")
        out = invoke("DEEP SEARCH",{"problem":p,"budget":100,"cursor":out["cursor"]})
        self.assertEqual(out["status"], "proved")
        cert = out["certificate"]
        self.assertEqual(invoke("DEEP VERIFY",{"problem":p,"certificate":cert})["status"], "proved")
        self.assertEqual(invoke("DEEP VERIFY",{"problem":dict(p,context=["p"]),"certificate":cert})["status"], "rejected")

    def test_auxiliary_separator_contract(self):
        p = {"vertices":6,"separator":[0,3],"left":[1,2],"edges":[[0,1],[1,2],[2,3],[3,4],[4,5]]}
        out = invoke("DISCOVERY LAB",{"discovery35_spec":p})
        self.assertEqual(out["count"], 0)
        self.assertEqual(invoke("VERIFY",{"discovery35_spec":p,"certificate":out["certificate"]})["status"],"proved")
        repair = invoke("DISCOVERY REPAIR",{"discovery35_spec":p,"max_trials":12})
        self.assertEqual(repair["status"],"proved",repair)
        self.assertTrue(invoke("DISCOVERY REPAIR VERIFY",{"discovery35_spec":p,"evidence":repair["evidence"]})["valid"])


    def test_graph_only_separator_invented_and_replayed(self):
        graph = {"vertices":6,"edges":[[0,1],[1,2],[2,3],[3,4],[4,5],[5,0]]}
        out = invoke("INFER SEPARATOR",{"graph":graph})
        self.assertEqual(out["count"],1)
        proof = out["certificate"]
        self.assertTrue(invoke("INFER SEPARATOR VERIFY",{"graph":graph,"certificate":proof})["valid"])
        self.assertFalse(invoke("INFER SEPARATOR VERIFY",{"graph":dict(graph,edges=graph["edges"][:-1]),"certificate":proof})["valid"])

    def test_kosmos_scope_not_a_proof_or_monitor(self):
        d=dict(action="retrieve",source_ids=["LeanAndComm"],
               request=dict(objects={"a":"Bool","b":"Bool"},context=[["and","a","b"]],
                            goal=["and","b","a"]))
        hit=invoke("KOSMOS RESEARCH",d)["results"][0]
        self.assertEqual(hit["outcome"],"scope_compatible")
        self.assertFalse(hit["proof_imported"])
        self.assertEqual(invoke("KOSMOS RESEARCH",dict(d,action="monitor"))["status"],"authorization_required")

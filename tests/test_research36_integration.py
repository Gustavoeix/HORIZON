from tempfile import TemporaryDirectory
import unittest
from frontier.harness import invoke

class Research36Integration(unittest.TestCase):
    def test_primal_dual_mission(self):
        payload={"objective":[4,3],"lower":[0,0],"upper":[6,6],
                 "rows":[{"a":[1,1],"b":4},{"a":[2,1],"b":[11,2]}]}
        with TemporaryDirectory() as p:
            invoke("RESEARCH START",{"mission":"duality36","question":"Exact bounded linear relaxation",
                "tasks":[{"kind":"duality36","label":"primal and dual","spec":payload,"work":100}]},p)
            result=invoke("RESEARCH STEP",{"mission":"duality36"},p)
            self.assertTrue(result["certified"],result)
            audit=invoke("RESEARCH REPLAY",{"mission":"duality36"},p)
            self.assertEqual(audit["checks"][0]["status"],"proved")
            self.assertEqual(audit["global_question"],"open/unassessed")


    def test_homology_transfer_dual_obstruction_and_exact_filling(self):
        d={"kind":"simplicial_homology_f2","vertices":3,"edges":[[0,1],[0,2],[1,2]],
           "faces":[],"queries":[[0,1,2]]}
        a=invoke("HOMOLOGY TRANSFER", {"transfer36_spec":d})
        self.assertEqual(a["betti"],[1,1,0])
        self.assertEqual(a["certificate"]["query_results"][0]["status"],"nontrivial")
        b=dict(d,faces=[[0,1,2]])
        self.assertEqual(invoke("VERIFY",{"transfer36_spec":b,"certificate":a["certificate"]})["status"],"rejected")
        r=invoke("TRANSFER",{"transfer36_spec":b})
        self.assertEqual(r["certificate"]["query_results"][0]["status"],"bounds")
        self.assertEqual(invoke("VERIFY",{"transfer36_spec":b,"certificate":r["certificate"]})["status"],"proved")

    def test_bounded_asymmetric_lemma_at_cli_boundary(self):
        d={"biases":[[1,2]]*24,"forbidden":[[[i,1] for i in range(12)]]+[[[i,1],[12+i,1]] for i in range(12)]}
        a=invoke("LLL CONSTRUCT",{"library36_spec":d})
        self.assertEqual(a["status"],"proved",a)
        self.assertEqual(invoke("VERIFY",{"library36_spec":d,"certificate":a["certificate"]})["status"],"proved")
        self.assertEqual(invoke("LLL CONSTRUCT",{"library36_spec":d,"budget":1})["status"],"open")

    def test_tournament_public_replay_requires_corresponding_scope(self):
        d={"objects":{"p":"Bool","q":"Bool"},"context":["q"],"goal":["or","p","q"]}
        a=invoke("TOURNAMENT36",{"problem":d,"budget":40})
        self.assertEqual(a["status"],"proved",a)
        c=a["certificate"]
        self.assertEqual(invoke("TOURNAMENT36 REPLAY",{"problem":d,"certificate":c})["status"],"proved")
        self.assertEqual(invoke("TOURNAMENT36 REPLAY",{"problem":dict(d,context=[]),"certificate":c})["status"],"rejected")

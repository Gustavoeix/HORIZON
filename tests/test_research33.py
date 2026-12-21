from tempfile import TemporaryDirectory
from unittest import TestCase

from frontier.harness import invoke


class Research33(TestCase):
    assumptions=dict(objects={"p":"Bool","q":"Bool"},context=["p"],goal="p")

    def test_provenance_edges_and_weakening(self):
        with TemporaryDirectory() as root:
            d=self.assumptions
            meta={"title":"Controlled example","citation":"Synthetic sequent, section 1","url":"https://example.org/section"}
            m=invoke("KG STORE",{"record":dict(kind="method",title="Assumption rule",provenance=meta,tags=["logic"])},root)
            cert=invoke("SEARCH",dict(d,full=True),root)["attempts"][-1]
            a=invoke("KG STORE",{"record":dict(kind="theorem",title="Registered example",provenance=meta,statement=d,
                            certificate=cert,links=[dict(relation="uses_method",id=m["id"])])},root)
            self.assertEqual(invoke("KG REPLAY",{"request":dict(d,context=["q","p"])},root)["status"],"proved")
            self.assertEqual(invoke("KG REPLAY",{"request":dict(d,context=["q"]), "id":a["id"]},root)["status"],"rejected")
            self.assertEqual(invoke("KG QUERY",{"tag":"logic"},root)["result"][0]["authority"],"reference")
            self.assertEqual(invoke("KG QUERY",{"tag":"logic","evaluation":True},root)["status"],"disabled")
            with self.assertRaises(ValueError):
                invoke("KG STORE",{"record":dict(kind="theorem",title="No proof",provenance=meta,
                      statement=dict(d,goal="q"),certificate=cert)},root)

    def test_route_do_not_redo_identical_budget(self):
        with TemporaryDirectory() as root:
            d={"request":self.assumptions,"host_ready":True}
            self.assertEqual(invoke("ADAPTIVE SESSION",d,root)["status"],"proved")
            r=invoke("ADAPTIVE SESSION",d,root)
            self.assertEqual(r["route"],"checked-replay")
            q=dict(d,request={"goal":["eq","x","x"],"objects":{"x":"Z"}})
            self.assertEqual(invoke("ADAPTIVE SESSION",q,root)["status"],"proved")
            self.assertNotEqual(invoke("ADAPTIVE SESSION",dict(d,evaluation=True),root)["route"],"checked-replay")

    def test_trial_approval_and_rollback(self):
        rows=[dict(self.assumptions,family="unit"),dict(self.assumptions,family="dual",context=["q","p"])]
        with TemporaryDirectory() as root:
            a=invoke("STRATEGY EVOLVE",dict(baseline=["then","finite","deduce"],cases=rows),root)
            self.assertEqual(a["status"],"candidate")
            with self.assertRaises(PermissionError):
                invoke("STRATEGY ACTIVATE",dict(candidate=a["id"]),root)
            self.assertEqual(invoke("STRATEGY ACTIVATE",dict(candidate=a["id"],approve=True),root)["status"],"activated")
            self.assertEqual(invoke("STRATEGY RUN",dict(request=self.assumptions),root)["status"],"proved")
            self.assertIsNone(invoke("STRATEGY ROLLBACK",{},root)["active"])

    def test_persist_gated_intermission_across_roots(self):
        import importlib.util
        if importlib.util.find_spec("torch") is None:
            self.skipTest("optional CPU PyTorch")
        from tests.test_attentive_continual import inputs
        training,calibration,heldout=inputs()
        with TemporaryDirectory() as root:
            self.assertEqual(invoke("CONTINUAL CURRENT",{},root)["status"],"empty")
            staged=invoke("CONTINUAL MISSION",dict(mission="seed",records=training,
                      calibration=calibration,retention=heldout[:2],budget=12,epochs=2),root)
            self.assertEqual(staged["status"],"staged")
            asks={"staged_id":staged["id"],"bootstrap":True}
            with self.assertRaises(PermissionError):
                invoke("CONTINUAL COMMIT",asks,root)
            r=invoke("CONTINUAL COMMIT",dict(asks,approve=True),root)
            self.assertEqual(r["status"],"accepted")
            self.assertEqual(invoke("CONTINUAL CURRENT",{},root)["id"],r["id"])
            self.assertIsNone(invoke("CONTINUAL ROLLBACK",{"approve":True},root)["id"])

    def test_generated_intermediate_requires_proof_and_replays_across_missions(self):
        q = dict(objects=dict(p="Bool",q="Bool",r="Bool",s="Bool"),
                 context=[["implies","p","q"],["implies","q","r"],["implies","r","s"]],
                 goal=["implies","p","s"])
        with TemporaryDirectory() as root:
            r=invoke("LEMMA DISCOVER",dict(request=q,store_verified=True,
                    provenance={"title":"Independent logic example","citation":"Internal test"}),root)
            found=[a for a in r["solutions"] if a["status"]=="proved"]
            self.assertTrue(found)
            a=found[0]
            b=invoke("KG REPLAY",{"request":dict(q,goal=a["goal"]),"id":a["knowledge_id"]},root)
            self.assertEqual(b["status"],"proved")
            self.assertTrue(r["original_goal_still_requires_proof"])

    def test_checked_proof_dependency_dag(self):
        q=dict(objects={"p":"Bool","q":"Bool"},goal=["implies","p",["and","p","p"]])
        with TemporaryDirectory() as root:
            p=invoke("PLAN GRAPH",dict(request=q),root)
            self.assertEqual(p["status"],"plan")
            self.assertEqual(len(p["nodes"]),3)
            self.assertEqual(len(p["nodes"][p["nodes"][p["root"]]["requires"][0]]["requires"]),1)
            r=invoke("PLAN GRAPH",dict(request=q,budget=60,execute=True),root)
            self.assertEqual(r["status"],"proved")
            self.assertTrue(r["certificate_authority"])
            o=invoke("PLAN GRAPH",dict(request=dict(q,goal=["implies","p","q"]),budget=24,execute=True),root)
            self.assertEqual(o["status"],"open")
            self.assertFalse(o["certificate_authority"])

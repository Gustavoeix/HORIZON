import copy
import tempfile
import unittest
from pathlib import Path

from frontier.harness import invoke
from frontier.memory import connect
from logos.core import parse
from logos.graph_policy import KEY, MAX_DEPTH, MAX_EDGES, encode, scores
from logos.morphe import State, key
from logos.paideia import replay


class GraphPolicy(unittest.TestCase):
    def test_typed_bound_scope_and_sharing(self):
        def repr(a,b,different):
            d={"goal":["forall",a,"Z",["exists",b,"Z",["eq",a,b if different else a]]]}
            return encode(parse(d),d,80)
        self.assertEqual(repr("x","y",True),repr("u","v",True))
        self.assertNotEqual(repr("x","y",True),repr("x","y",False))
        d={"goal":["eq",["add",2,2],["add",2,3]]}
        r=encode(parse(d),d,80)
        self.assertTrue(all(j < i for i,n in enumerate(r["nodes"]) for _,j in n[1]))
        swapped={"goal":["eq",["add",2,2],["add",2,2]]}
        self.assertNotEqual(r,encode(parse(swapped),swapped,80))
        self.assertIsNone(encode(State("",(("true",),)*(MAX_EDGES+1),(("true",),)),d,80))

    def test_real_training_replay_dedup_and_frozen_eval(self):
        case={"goal":["eq",["add","x",2],["add","x",2]],"objects":{"x":"Z"},
              "operators":["deduce"],"graph_policy":True,"full":True}
        with tempfile.TemporaryDirectory() as root:
            out=invoke("LEARN",case,root)
            self.assertEqual(out["status"],"proved")
            self.assertEqual(invoke("VERIFY",dict(case,certificate=out["attempts"][0]),root)["status"],"proved")
            mark=invoke("STATUS",{},root)["policy"]
            with connect(root) as db:
                m=db.load(mark)
            self.assertEqual(m[KEY]["n"],1)
            self.assertTrue(m[KEY]["emb"])
            self.assertNotEqual(m[KEY]["rel"],[[.7]*12 for _ in range(8)])
            self.assertEqual(key(replay(out["events"])),mark)
            invoke("LEARN",case,root)
            policy=invoke("STATUS",{},root)["policy"]
            with connect(root) as db:
                again=db.load(policy)
            self.assertEqual(again[KEY],m[KEY])
            self.assertTrue(invoke("REPLAY",{},root)["consistent"])
            held=dict(case,goal=["eq",["sub","x",2],["sub","x",2]],evaluation=True)
            val=invoke("DISCOVER",held,root)
            self.assertIn("graph_routing",val["events"][0])
            base=invoke("DISCOVER",dict(held,ablate=["graph_policy"]),root)
            self.assertNotIn("graph_routing",base["events"][0])
            self.assertEqual(invoke("STATUS",{},root)["policy"],policy)
            with self.assertRaises(PermissionError):
                invoke("LEARN",held,root)

    def test_timeout_or_partial_does_not_create_graph_weights(self):
        d={"goal":["eq","q","q"],"objects":{"q":"Bool"},
           "operators":["finite"],"budget":1,"graph_policy":True,"full":True}
        with tempfile.TemporaryDirectory() as root:
            out=invoke("LEARN",d,root)
            self.assertEqual(out["status"],"suspended")
            self.assertFalse(any("graph_encoding" in e for e in out["events"]))
            self.assertNotIn(KEY,replay(out["events"]))

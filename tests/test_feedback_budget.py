"""Budget and feedback examples. Deliberately fixed adversarial controls."""
from copy import deepcopy
import tempfile
import unittest
from unittest.mock import patch

from frontier.harness import invoke
from logos.core import Operator
from logos.morphe import key
from logos.paideia import learn, replay
from logos.zetesis import run


class FeedbackAndBudget(unittest.TestCase):
    def test_nominal_backend_cannot_execute_beyond_budget(self):
        d = {"goal":["eq",["add",1,1],2], "operators":["ideal"]}
        m = {}
        low = run(d,m,"LEARNING",1,0)
        self.assertEqual((low["status"],low["reason"]),("suspended","budget"))
        self.assertEqual(low["remaining"],1)
        self.assertEqual(low["attempts"],[])
        self.assertFalse(m)
        enough = run(d,m,"LEARNING",8,0)
        self.assertEqual(enough["status"],"proved")
        self.assertEqual(sum(e["cost"] for e in enough["events"]),8)
        self.assertEqual(enough["remaining"],0)
        self.assertEqual(run(dict(d,certificate=enough["attempts"][0]),m,"CERTIFICATION",1,0)["reason"],"budget")

    def test_cheap_operator_still_runs(self):
        d = dict(goal=["eq",2,2],operators=["ideal","deduce"],strategy=["then","ideal","deduce"])
        out = run(d,{},"ADAPTIVE",1,0)
        self.assertEqual((out["status"],out["remaining"]),("proved",0))
        self.assertEqual([e["action"] for e in out["events"]],["deduce"])

    def test_censored_and_partial_arms_never_change_any_policy_channel(self):
        cases = [
            (1,dict(goal=["eq","q","q"],objects={"q":"Bool"},operators=["finite"])),
            (1,dict(goal=["eq","x","x"],objects={"x":"Z"},operators=["refute"])),
            (6,dict(goal="q",context=[["implies","p","q"]],objects={"p":"Bool","q":"Bool"},operators=["deduce"])),
            (16,dict(objects={"x":"Z"},maps=[{"x":["sub","x",1]}],operators=["invariant"])),
        ]
        with tempfile.TemporaryDirectory() as root:
            initial = invoke("STATUS",{},root)["policy"]
            for units,d in cases:
                with self.subTest(operators=d["operators"]):
                    out=invoke("LEARN",dict(d,budget=units,full=True),root)
                    self.assertTrue(out["events"])
                    self.assertEqual(invoke("STATUS",{},root)["policy"],initial)
                    self.assertEqual(replay(out["events"]),{})
                    self.assertTrue(invoke("REPLAY",{},root)["consistent"])
                    self.assertLessEqual(sum(e["cost"] for e in out["events"]),units)

    def test_prior_attempt_does_not_get_free_credit(self):
        d = dict(goal=["eq","x","x"],objects={"x":"Z"},
                 operators=["refute","deduce"],strategy=["then","refute","deduce"])
        m={}
        out=run(d,m,"LEARNING",100,0)
        miss,win = out["events"]
        self.assertEqual([miss["reward"],win["reward"]],[0,1])
        k=key(["sequence",win["start"],["refute"]])
        self.assertEqual(m["trajectory"][k],[0.,1])
        self.assertEqual(m,replay(out["events"]))
        legacy=deepcopy(out["events"])
        for e in legacy:
            del e["feedback_version"]
        self.assertGreater(replay(legacy)["trajectory"][k][0],0.)

    def test_unverified_reward_cannot_poison_policy(self):
        e=dict(feedback_version=2,allowance=4,cost=1,status="proved",
               validity="E1",obligations=[],reward=1)
        m={}
        learn(m,e)
        self.assertFalse(m)

    def test_worker_refuses_evaluation_learning_and_fake_spend(self):
        d=dict(goal=True,operators=["deduce"])
        with self.assertRaises(PermissionError):
            run(dict(d,evaluation=True),{},"LEARNING",1,0)
        m={}
        with patch.object(Operator,"execute",return_value={"spent":2}):
            with self.assertRaisesRegex(ValueError,"invalid logical cost"):
                run(d,m,"LEARNING",1,0)
        self.assertFalse(m)

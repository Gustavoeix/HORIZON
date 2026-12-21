"""Verified policy/value guidance and matched ablations."""
import copy
import json
import unittest
from tempfile import TemporaryDirectory

from frontier.harness import invoke
from logos.morphe import read
from logos.proof_guidance import KEY,collect,observe,policy,value
from logos.search import check,explore,moves

def problem(n, prefix="d"):
    return dict(objects={x:"Bool" for x in ("p","q","r",*(f"{prefix}{i}" for i in range(n)))},
                context=["p",*(["implies","p",f"{prefix}{i}"] for i in range(n)),
                         ["implies","p","q"],["implies","q","r"]],goal="r")

def trained():
    model={}
    for i in range(18):
        s=read(problem(2+2*(i%3)))
        r=explore(s,{"algorithm":"astar"},400)
        assert check(s,r)
        observe(model,dict(status="proved",validity="E4",reward=1,proof_neural_rows=collect(s,r)))
    return model


class NeuralSearch(unittest.TestCase):
    def test_policy_value_updates_and_reproducibility(self):
        a,b=trained(),trained()
        self.assertEqual(a,b)
        s=read(problem(5,"heldout"))
        here=((s.gamma,s.G[0]),)
        options=list(moves(here))
        p=policy(a[KEY],here,options)
        uniform=policy({},here,options)
        self.assertAlmostEqual(sum(p),1)
        self.assertTrue(all(0<x<1 for x in p))
        self.assertNotEqual(p,uniform)
        self.assertNotEqual(value(a[KEY],here),.5)
        self.assertGreater(a[KEY]["n_policy"],0)
        self.assertGreater(a[KEY]["n_value"],0)

    def test_two_algorithms_guide_and_replay(self):
        s=read(problem(5,"heldout"))
        model=trained()[KEY]
        for algorithm in ("neural_astar","neural_mcts"):
            d=dict(algorithm=algorithm,_proof_neural=model)
            r=explore(s,d,80)
            self.assertTrue(check(s,r),algorithm)
            self.assertGreater(r["policy_scores"],0)
            self.assertGreater(r["value_predictions"],0)
            self.assertFalse(check(s,dict(r,path=r["path"][:-1])))
            baseline=explore(s,dict(d,ablate=["proof_neural"]),80)
            self.assertLess(r["spent"],baseline["spent"])
            self.assertEqual(baseline["policy_scores"],0)
            self.assertEqual(baseline["value_predictions"],0)
            if algorithm=="neural_astar":
                self.assertEqual(len(r["path"]),len(baseline["path"]))
            start=explore(s,d,1)
            self.assertTrue(check(s,explore(s,d,80,json.loads(json.dumps(start["cursor"])))))

    def test_censored_attempt_cannot_train(self):
        s=read(problem(3))
        r=explore(s,{"algorithm":"neural_mcts"},1)
        self.assertFalse(collect(s,r))
        model=trained()
        before=copy.deepcopy(model)
        observe(model,dict(status="suspended",validity="E0",reward=0,
                           proof_neural_rows=[{"injected":True}]))
        self.assertEqual(model,before)

    def test_local_closure_reward_is_not_a_proof_or_label(self):
        s=read(dict(objects=dict(p="Bool",q="Bool"),context=["p"],goal=["and","p","q"]))
        trial=explore(s,dict(algorithm="neural_mcts"),2)
        self.assertEqual(trial["local_verified_rewards"],1)
        self.assertFalse(check(s,trial))
        self.assertEqual(collect(s,trial),[])

    def test_real_learning_replay_and_mixed_focus(self):
        d=dict(problem(3),algorithm="astar",operators=["search"],full=True,
               train_proof_neural=True,budget=120)
        with TemporaryDirectory() as t:
            r=invoke("FRONTIER LEARN",d,t)
            self.assertEqual(r["status"],"proved")
            self.assertTrue(r["events"][0]["proof_neural_rows"])
            self.assertTrue(invoke("FRONTIER REPLAY",{},t)["consistent"])
            z=invoke("FRONTIER SEARCH",dict(d,algorithm="mixed",proof_neural=True,refresh=True),t)
            self.assertEqual(z["status"],"proved")
            self.assertGreater(z["attempts"][0]["evidence"]["proof_neural_queries"],0)
            self.assertEqual(invoke("FRONTIER VERIFY",dict(d,certificate=z["attempts"][0]),t)["status"],"proved")


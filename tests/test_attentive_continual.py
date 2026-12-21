import copy
import importlib.util
import tempfile
import unittest

from frontier.harness import invoke
from logos.attentive_policy import encode,fingerprint
from logos.morphe import key


def boolean(context,goal):
    return dict(objects=dict(p="Bool",q="Bool",r="Bool"),context=context,goal=goal)


def row(family,case,action="deduce"):
    return dict(family=family,case=case,action=action)


def inputs():
    train=[row("train-atom",boolean(["p"],"p")),
           row("train-atom",boolean(["p"],"q")),
           row("train-arrow",boolean([],["implies","p","p"])),
           row("train-integer",dict(goal=["eq","x","x"],objects={"x":"Z"}))]
    calibration=[
        row("cal-pair",boolean([["and","p","q"]],"q")),
        row("cal-pair",boolean([["and","p","r"]],"q")),
        row("cal-two",boolean(["p","q"],["and","p","q"])),
        row("cal-two",boolean(["p","q"],"r")),
    ]
    heldout=[
        row("held-negated-premise",boolean(["p",["not","q"]],"p")),
        row("held-negated-premise",boolean(["p",["not","q"]],"r")),
        row("held-inequality",dict(goal=["le",["mul","x","y"],["add","x","y"]],
                                   objects=dict(x="Z",y="Z"))),
    ]
    return train,calibration,heldout


class NotationEncoding(unittest.TestCase):
    def test_rename_and_permute_preserve_notation_fingerprint(self):
        a=dict(objects=dict(x="Z",y="Z"),context=[["eq","x","y"],["le",0,"x"]],
               goal=["forall","k","Z",["eq",["add","k","x"],["add","k","y"]]])
        b=dict(objects=dict(u="Z",v="Z"),context=[["le",0,"v"],["eq","v","u"]],
               goal=["forall","p","Z",["eq",["add","p","v"],["add","p","u"]]])
        self.assertEqual(fingerprint(encode(a)),fingerprint(encode(b)))
        b["goal"][3][2][1]="v"
        self.assertNotEqual(fingerprint(encode(a)),fingerprint(encode(b)))


@unittest.skipUnless(importlib.util.find_spec("torch"),"optional CPU PyTorch unavailable")
class AttentionContinual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        torch.set_num_threads(1)

    def test_attention_training_calibration_and_separate_evaluation(self):
        train,cal,hold=inputs()
        with tempfile.TemporaryDirectory() as temp:
            def call(cmd,**kw):
                return invoke("FRONTIER "+cmd,kw,temp)
            t=call("ATTENTION TRAIN",records=train,budget=12,epochs=5)
            model=t["model"]; before=key(model)
            self.assertLess(t["report"]["loss_after"],t["report"]["loss_before"])
            a=call("ATTENTION CALIBRATE",model=model,records=cal,budget=12)
            with self.assertRaisesRegex(ValueError,"overlap"):
                call("ATTENTION CALIBRATE",model=model,records=train,budget=12)
            e=call("ATTENTION EVALUATE",model=model,calibration=a,records=hold,budget=12)
            self.assertEqual((e["n"],key(model)),(3,before))
            self.assertGreaterEqual(e["coverage"],0.)
            with self.assertRaisesRegex(ValueError,"overlap"):
                call("ATTENTION EVALUATE",model=model,calibration=a,records=cal,budget=12)
            no=call("ATTENTION PREDICT",model=model,case=hold[0]["case"],budget=12)
            self.assertEqual(no["reason"],"uncalibrated")
            wrong_budget=call("ATTENTION PREDICT",model=model,calibration=a,case=hold[0]["case"],budget=13)
            self.assertEqual(wrong_budget["reason"],"budget_outside_calibration")
            ood=call("ATTENTION PREDICT",model=model,calibration=a,case=hold[-1]["case"],budget=12)
            self.assertEqual(ood["reason"],"out_of_distribution")
            rename=copy.deepcopy(hold[0]["case"])
            rename["objects"]={"a":"Bool","b":"Bool","c":"Bool"}
            rename["context"]=[["not","a"],"b"];rename["goal"]="b"
            p=call("ATTENTION PREDICT",model=model,case=rename,budget=12)
            self.assertAlmostEqual(p["scores"]["deduce"],no["scores"]["deduce"],places=12)

    def test_intermission_is_staged_and_ties_do_not_replace_prior(self):
        train,cal,hold=inputs()
        with tempfile.TemporaryDirectory() as temp:
            def call(cmd,**kw):
                return invoke("FRONTIER "+cmd,kw,temp)
            first=call("CONTINUAL STAGE",mission="seed",records=train,calibration=cal,
                       retention=hold[:2],budget=12,epochs=2)
            before=key(first)
            unchanged=call("CONTINUAL ACCEPT",staged=first,expected_stage=first["id"])
            self.assertEqual(unchanged["status"],"kept_previous")
            boot=call("CONTINUAL ACCEPT",staged=first,expected_stage=first["id"],bootstrap=True)
            self.assertEqual((boot["status"],key(first)),("accepted",before))
            prior=boot["checkpoint"]; prevhash=key(prior)
            new=[row("second-arithmetic",dict(goal=["eq",["sub","x",1],["sub","x",1]],objects={"x":"Z"})),
                 row("second-arithmetic",dict(goal=["eq",["sub","x",1],["add","x",1]],objects={"x":"Z"}))]
            staged=call("CONTINUAL STAGE",previous=prior,mission="round2",records=new,calibration=cal,
                        retention=hold[2:],budget=12,epochs=2)
            self.assertEqual(key(prior),prevhash)
            self.assertNotEqual(key(staged["candidate"]["model"]),key(prior["model"]))
            self.assertEqual(len(staged["report"]["probes"]),3)
            latest=call("CONTINUAL ACCEPT",previous=prior,staged=staged,expected_stage=staged["id"])
            self.assertEqual((latest["status"],key(latest["checkpoint"])),("kept_previous",prevhash))
            with self.assertRaisesRegex(ValueError,"stale"):
                call("CONTINUAL ACCEPT",previous=prior,staged=staged,expected_stage=first["id"])
            with self.assertRaisesRegex(ValueError,"overlap"):
                call("CONTINUAL STAGE",previous=prior,mission="contaminate",records=cal,
                     calibration=cal,retention=hold,budget=12,epochs=1)

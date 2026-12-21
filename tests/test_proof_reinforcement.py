from unittest import TestCase
from frontier.harness import invoke


class ProofReinforcement(TestCase):
    training=[
        dict(family="support",objects={"p":"Bool"},goal=["or","p",True]),
        dict(family="support",objects={"p":"Bool"},goal=["or",False,["implies","p","p"]])]
    holdout=[
        dict(family="nested",objects={"q":"Bool"},goal=["or",["and","q","q"],True]),
        dict(family="nested",objects={"q":"Bool"},goal=["or","q",["and",True,True]])]

    def test_frozen_exact_policy(self):
        r=invoke("RL TRAIN",dict(cases=self.training,epochs=32))
        self.assertEqual(r,invoke("RL TRAIN",dict(cases=self.training,epochs=32)))
        self.assertEqual(r["episodes"],64)
        self.assertGreater(r["replayed_proofs"],50)
        e=invoke("RL EVAL",dict(cases=self.holdout,policy=r["policy"]))
        self.assertEqual([x["fixed"]["status"] for x in e["rows"]],["open","open"])
        self.assertEqual([x["learned"]["status"] for x in e["rows"]],["proved","proved"])
        for x,d in zip(e["rows"],self.holdout):
            from logos.morphe import read
            from logos.search import check
            self.assertTrue(check(read(d),x["learned"]["certificate"]))

    def test_renaming_and_heldout_rejected(self):
        r=invoke("RL TRAIN",dict(cases=self.training,epochs=2))
        aka=dict(family="different",objects={"y":"Bool"},goal=["or","y",True])
        with self.assertRaises(ValueError):
            invoke("RL EVAL",dict(cases=[aka],policy=r["policy"]))
        with self.assertRaises(PermissionError):
            invoke("RL TRAIN",dict(cases=self.training,evaluation=True))

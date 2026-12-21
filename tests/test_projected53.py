"""Native worker tests for composition of two independently checked discoveries."""
import copy
import json
from pathlib import Path
import unittest

from frontier.harness import invoke

ROOT = Path(__file__).resolve().parents[1]


class ProjectedSeparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.request = json.loads((ROOT / "examples/forge51-projected-obstruction.json").read_text())

    def test_synthesis_representation_then_obstruction(self):
        out = invoke("RESEARCH", self.request)
        self.assertEqual(out["status"], "verified")
        self.assertEqual(out["result"]["claim"], "target_unreachable")
        self.assertEqual(out["projection"], {"initial": ["0","1"],"target":["42","46"]})
        packet = self.request["forge"]
        self.assertTrue(invoke("VERIFY", {"forge":packet,"certificate":out["certificate"]})["accepted"])
        child = {"kind":"polynomial_first_integrals","variables":packet["variables"],"maps":packet["maps"],
                 "separate":packet["separate"],"degree":1}
        self.assertEqual(invoke("RESEARCH", self.request | {"forge":child})["status"],"open")
        self.assertEqual(invoke("RESEARCH", self.request | {"forge":child | {"degree":2}})["status"],"verified")

    def test_replay_rejects_each_changed_leg_and_original_points(self):
        packet = self.request["forge"]
        cert = invoke("RESEARCH", self.request)["certificate"]
        forged = copy.deepcopy(cert)
        forged["receipt"]["model"]["updates"]["advance"][0][0][0] = "2"
        self.assertFalse(invoke("VERIFY",{"forge":packet,"certificate":forged})["accepted"])
        forged = copy.deepcopy(cert)
        forged["receipt"]["obstruction"] = None
        self.assertFalse(invoke("VERIFY",{"forge":packet,"certificate":forged})["accepted"])
        changed = packet | {"separate": {"initial":[0,1,0],"target":[42,1,0]}}
        self.assertFalse(invoke("VERIFY",{"forge":changed,"certificate":cert})["accepted"])
        self.assertEqual(invoke("RESEARCH", self.request | {"forge":changed})["status"],"open")
        short = invoke("RESEARCH", self.request | {"budget":3})
        self.assertEqual(short["status"],"open")
        self.assertLessEqual(short["work"],3)


if __name__ == "__main__":
    unittest.main()

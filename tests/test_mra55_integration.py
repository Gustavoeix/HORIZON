"""Native acceleration, checked receipt and original-claim regressions."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from frontier.harness import invoke

ROOT = Path(__file__).resolve().parents[1]


def recurrence():
    return json.loads((ROOT/"examples/forge55-difference-shortcut.json").read_text())["forge"]


class MRAIntegration(unittest.TestCase):
    def test_compact_insight_round_trip_and_tampering(self):
        p = recurrence()
        with TemporaryDirectory() as root:
            out = invoke("FORGE ACCELERATE", {"forge":p,"budget":2000}, root)
            self.assertEqual(out["status"],"verified")
            self.assertIn("a[n+1] - a[n]",out["insight"]["substitution"])
            self.assertNotIn("certificate",out)
            replay = {"receipt":out["receipt"],"expected_problem":out["problem"],
                      "expected_insight":out["insight"]}
            result = invoke("FORGE ACCELERATE REPLAY", replay | {"include_certificate":True}, root)
            self.assertTrue(result["accepted"])
            self.assertEqual(result["insight"],out["insight"])
            self.assertTrue(invoke("VERIFY", {"forge":p,"certificate":result["certificate"]}, root)["accepted"])
            self.assertFalse(invoke("FORGE ACCELERATE REPLAY", replay | {
                "expected_insight":out["insight"] | {"follows":"b[n+1] = 3*b[n]"}}, root)["accepted"])
            self.assertFalse(invoke("FORGE ACCELERATE REPLAY", replay | {"expected_problem":"0"*64}, root)["accepted"])

    def test_refutation_is_not_a_proof_and_full_mode_does_not_store(self):
        p = recurrence() | {"initial":[1,4]}
        with TemporaryDirectory() as root:
            r = invoke("FORGE ACCELERATE", {"forge":p,"budget":2000,"detail":"full"}, root)
            self.assertEqual((r["status"], r["polarity"]),("refuted","refutation"))
            self.assertFalse((Path(root)/"logos.sqlite").exists())
            mixed = {"kind":"all_of","goals":[recurrence(),p]}
            self.assertEqual(invoke("RESEARCH",{"forge":mixed,"budget":2500,"evaluation":True}, root)["status"], "open")

    def test_insufficient_budget_is_inconclusive(self):
        with TemporaryDirectory() as root:
            o = invoke("FORGE ACCELERATE", {"forge":recurrence(),"budget":1}, root)
            self.assertEqual(o["status"],"open")
            self.assertNotIn("receipt",o)
            self.assertLessEqual(o["work"],1)


if __name__ == "__main__":
    unittest.main()

"""Exercise native commands separately from the implementations' unit tests."""
import json
from pathlib import Path
import unittest

from frontier.harness import invoke

HERE = Path(__file__).resolve().parents[1]


class RouteIntegration(unittest.TestCase):
    def test_inclusion_and_finite_refutation_have_distinct_polarity(self):
        obj = {"types": {"V": {"kind": "axis", "labels": ["a", "b"]},
                "Rel": {"kind": "relation", "source": "V", "target": "V"}},
                "objects": {"R": {"type": "Rel", "value": []}}}
        r = {"ref": "R"}

        def op(name, *args):
            return {"op": name, "args": list(args)}

        expression = op("compose", op("compose", r, op("transpose", r)), r)
        p = dict(kind="universal_path_inclusion", space=obj, left=r, right=expression)
        q = dict(p, left=expression, right=r)
        for packet, status, polarity in ((p, "verified", "proof"), (q, "refuted", "refutation")):
            out = invoke("RESEARCH", {"forge":packet,"evaluation":True})
            self.assertEqual(out["status"], status)
            evidence = invoke("VERIFY", {"forge":packet, "certificate":out["certificate"]})
            self.assertEqual(evidence["polarity"], polarity)
        conjunction = {"kind":"all_of","goals":[p,q]}
        self.assertEqual(invoke("RESEARCH",{"forge":conjunction,"evaluation":True})["status"], "open")

    def test_evolved_duration_budget_and_recheck(self):
        original = json.loads((HERE/"examples/forge51-invented-duration.json").read_text())
        p = original["forge"]
        out = invoke("RESEARCH", original | {"evaluation":True})
        self.assertEqual(out["status"],"verified")
        self.assertTrue(invoke("VERIFY", {"forge":p, "certificate":out["certificate"]})["accepted"])
        self.assertEqual(invoke("RESEARCH", original | {"evaluation":True,"ablate":["nonlinear"]})["status"],"open")
        self.assertFalse(invoke("VERIFY", {"forge":p | {"transitions": p["transitions"][:-1]},
                                           "certificate":out["certificate"]})["accepted"])


if __name__ == "__main__":
    unittest.main()

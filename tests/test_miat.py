import json
from importlib.util import find_spec
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from horizon.harness import invoke
from horizon.prism import apex, research, verify


@unittest.skipUnless(find_spec("scale"), "requires the optional SCALE library")
class Integration(unittest.TestCase):
    def setUp(self):
        self.shared = json.loads(
            (Path(__file__).parents[1] / "examples/prism-shared.json").read_text()
        )["prism"]

    def checked(self, p):
        result = apex(p)
        self.assertEqual(result["status"], "verified", result)
        c = result["certificate"]
        self.assertTrue(verify(p, c)["accepted"])
        self.assertFalse(verify(dict(p, extra=True), c)["accepted"])
        return c

    def test_plans(self):
        p = self.shared
        c = self.checked(p)
        self.assertEqual(c["receipt"]["cost"], 5)
        c["receipt"]["steps"].reverse()
        self.assertFalse(verify(p, c)["accepted"])
        for b in (0, 1, 32, 70, 95):
            r = research(p, budget=b)
            self.assertLessEqual(r["work"], b)
            self.assertIsNone(r["certificate"])
        self.assertIsNone(apex(dict(p, max_cost=4))["certificate"])
        self.assertIsNone(apex(dict(p, goals=["unknown"]))["certificate"])

    def test_graphs(self):
        p = {
            "kind": "signed_assignment",
            "vertices": ["x", "y"],
            "edges": [["x", "y", -1]],
        }
        c = self.checked(p)
        c["receipt"]["x"] = True
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, edges=[["x", "x", -1]]))["certificate"])
        p = {
            "kind": "tight_paths",
            "vertices": ["x", "y"],
            "edges": [["x", "y", 1], ["y", "x", 1]],
            "paths": [[0]],
        }
        c = self.checked(p)
        c["receipt"]["x"] += 1
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, paths=[[0], [1]]))["certificate"])

    def test_linear(self):
        p = {
            "kind": "nuisance_completion",
            "candidate": [1, 2],
            "measurements": [[1, 1]],
            "target": [4],
            "nuisance": [[1, 1]],
        }
        c = self.checked(p)
        self.assertEqual(c["receipt"], ["3/2", "5/2"])
        c["receipt"] = ["2", "2"]
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, nuisance=[[1, -1]]))["certificate"])

    def test_guidance(self):
        p = {
            "kind": "finite_guidance",
            "legal": {"a": ["i"], "b": ["j"]},
            "prices": {"i": 1, "j": 2},
            "tests": {
                "fast": [1, {"a": "0", "b": "1"}],
                "slow": [5, {"a": "a", "b": "b"}],
            },
        }
        c = self.checked(p)
        self.assertEqual(c["receipt"]["worst"], 3)
        c["receipt"]["tree"]["branches"]["0"]["deliver"] = "j"
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, tests={}))["certificate"])

    def test_public_replay(self):
        with TemporaryDirectory() as root:
            r = invoke("HORIZON APEX", {"prism": self.shared}, root)
            out = invoke(
                "HORIZON APEX REPLAY",
                {"receipt": r["receipt"], "expected_insight": r["insight"]},
                root,
            )
            self.assertTrue(out["accepted"])
            r = invoke(
                "HORIZON RESEARCH", {"prism": self.shared, "evaluation": True}, root
            )
            self.assertTrue(
                invoke(
                    "HORIZON VERIFY",
                    {"prism": self.shared, "certificate": r["certificate"]},
                    root,
                )["accepted"]
            )

    def test_proposal_is_never_a_premise(self):
        for ids in (["c", "d", "e"], ["d", "e"], ["ghost"]):
            p = dict(self.shared, proposal=ids)
            result = research(p)
            self.assertTrue(verify(p, result["certificate"])["accepted"])
            self.assertEqual(result["certificate"]["receipt"]["cost"], 5)
        p = dict(self.shared, proposal=["d", "e"], hypotheses=[])
        self.assertIsNone(apex(p)["certificate"])

    def test_observation_history(self):
        from horizon.lens import next_observation

        p = {
            "kind": "finite_guidance",
            "legal": {"a": ["i"], "b": ["j"]},
            "prices": {"i": 1, "j": 2},
            "tests": {"split": [1, {"a": "0", "b": "1"}]},
        }
        c = self.checked(p)
        self.assertEqual(next_observation(p, c, [])["test"], "split")
        self.assertEqual(next_observation(p, c, [["split", "0"]])["instruction"], "i")
        with self.assertRaises(ValueError):
            next_observation(p, c, [["split", "b"]])

    def test_transfer_rechecks_assumptions(self):
        from horizon.atlas import transfer_plan

        p = self.shared
        c = self.checked(p)
        target = transfer_plan(p, c, dict(p, hypotheses=[]))
        self.assertIsNone(apex(target)["certificate"])
        with self.assertRaises(ValueError):
            transfer_plan(p, c, dict(p, rules=p["rules"][:-1]))

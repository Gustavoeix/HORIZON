"""Use the same CLI dispatcher and bounded worker an actual host uses."""
import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from frontier.harness import invoke

ROOT = Path(__file__).resolve().parents[1]


def packet():
    return json.loads((ROOT / "examples/forge51_evolved_context.json").read_text())


class Integration(unittest.TestCase):
    def test_program_is_derived_and_replayed_against_same_exact_goal(self):
        spec = packet()
        out = invoke("RESEARCH", spec)
        self.assertEqual(out["status"], "verified")
        self.assertLessEqual(out["work"], spec["budget"])
        self.assertIsNone(out["host_tokens"])
        req = {"forge": spec["forge"], "certificate": out["certificate"]}
        self.assertTrue(invoke("VERIFY", req)["accepted"])
        self.assertEqual(invoke("FORGE CHECK PROGRAM", {
            "forge": spec["forge"], "program": out["program"]})["status"], "verified")
        changed = copy.deepcopy(req)
        changed["forge"]["relations"][0]["pairs"].append({
            "lhs": ["a", "b"], "rhs": ["b", "a"]})
        self.assertFalse(invoke("VERIFY", changed)["accepted"])
        self.assertEqual(invoke("RESEARCH", spec | {"ablate": ["evolution"]})["status"], "open")

    def test_cycle_is_a_refutation_not_an_exhaustion_heuristic(self):
        spec = packet()
        spec["forge"]["relations"][0]["pairs"].append({
            "lhs": ["a", "b"], "rhs": ["b", "a"]})
        out = invoke("RESEARCH", spec)
        self.assertEqual((out["status"], out["route"]), ("refuted", "word_cycle"))
        req = {"forge": spec["forge"], "certificate": out["certificate"]}
        self.assertEqual(invoke("VERIFY", req)["polarity"], "refutation")
        changed = copy.deepcopy(req)
        changed["certificate"]["receipt"]["walk"][1] = ["c"]
        self.assertFalse(invoke("VERIFY", changed)["accepted"])
        self.assertEqual(invoke("RESEARCH", spec | {"ablate": ["cycle_shortcut"]})["status"], "open")

    def test_resume_reuses_positive_and_does_not_lift_a_model(self):
        p = {"kind": "research_hypergraph", "atoms": ["a", "b", "c", "d"],
             "facts": ["a"], "edges": [
                 {"relation": "implies", "premises": ["a"], "conclusion": "b"},
                 {"relation": "implies", "premises": ["a", "b"], "conclusion": "c"},
                 {"relation": "implies", "premises": ["c"], "conclusion": "d"}], "goal": "d"}
        with TemporaryDirectory() as root:
            a = invoke("RESEARCH", {"forge": p, "budget": 1, "mission": "resume"}, root)
            self.assertEqual(a["status"], "open")
            b = invoke("RESUME", {"engine": "forge", "budget": 4, "mission": "resume"}, root)
            self.assertEqual(b["status"], "verified")
            self.assertFalse(b["restart"])
        broken = p | {"facts": []}
        a = invoke("RESEARCH", {"forge": broken, "budget": 10, "evaluation": True})
        self.assertEqual(a["status"], "refuted")
        self.assertEqual(invoke("VERIFY", {"forge": broken, "certificate": a["certificate"]})["polarity"],
                         "refutation")
        combined = {"kind": "all_of", "goals": [p, broken]}
        b = invoke("RESEARCH", {"forge": combined, "budget": 24, "evaluation": True})
        self.assertEqual(b["status"], "open")

    def test_portfolio_only_reuses_replayed_receipts(self):
        p = packet()["forge"]
        job = {"id": "first", "packet": p}
        a = invoke("FORGE ALLOCATE", {"jobs": [job, job | {"id": "alias"}], "budget": 64})
        self.assertEqual(a["status"], "completed")
        self.assertEqual(a["metrics"]["distinct_contracts"], 1)
        b = invoke("FORGE ALLOCATE", {"resume": a["checkpoint"], "budget": 2})
        self.assertEqual(b["status"], "completed")
        self.assertEqual(b["metrics"]["search_calls"], 0)
        self.assertEqual(b["metrics"]["checkpoint_hits"], 1)
        self.assertIsNone(b["metrics"]["host_tokens"])


if __name__ == "__main__":
    unittest.main()

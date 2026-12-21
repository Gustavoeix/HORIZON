import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from frontier.limited import run
from logos.formal36 import invoke
from logos.premise_minimization import solve


LEAN = os.environ.get("FRONTIER_LEAN_BINARY")
ACTUAL_LEAN = bool(LEAN and Path(LEAN).is_absolute() and Path(LEAN).is_file())
SPEC = {
    "facts": ["a", "b", "discard"],
    "rules": [{"if": ["a", "b"], "then": "c"}, {"if": ["c"], "then": "goal"}],
    "goal": "goal",
}


def _request(spec):
    return {"spec": spec, "certificate": solve(spec)["certificate"]}


class FormalHorn(unittest.TestCase):
    def test_proof_and_every_deletion_are_separate_claims(self):
        r = invoke(_request(SPEC))
        self.assertEqual(r["status"], "lean_generated")
        self.assertFalse(r["kernel_checked"])
        self.assertEqual(r["retained_premises"], ["a", "b"])
        self.assertEqual(r["original_premises"], SPEC["facts"])
        self.assertEqual(r["minimality"], "inclusion, not minimum cardinality")
        self.assertEqual([x.rsplit(".", 1)[1] for x in r["statement_ids"]],
                         ["retainedEntails", "originalEntails", "counterfactual0", "deletionNotEntails0",
                          "counterfactual1", "deletionNotEntails1"])
        self.assertNotIn("sorry", r["lean_source"])
        self.assertNotIn("axiom ", r["lean_source"])
        self.assertIn("have s0 :", r["lean_source"])
        self.assertIn("Bool.noConfusion", r["lean_source"])

    def test_supplied_cert_is_required_and_scope_is_replayed(self):
        self.assertEqual(invoke({"spec": SPEC})["status"], "rejected")
        self.assertEqual(invoke({"spec": SPEC, "certificate": None})["status"], "rejected")
        task = copy.deepcopy(_request(SPEC))
        task["spec"]["rules"][0]["if"].append("never")
        self.assertEqual(invoke(task)["status"], "rejected")
        task = copy.deepcopy(_request(SPEC))
        task["certificate"]["deletions"]["a"].append("a")
        self.assertEqual(invoke(task)["status"], "rejected")

    def test_receipt_binds_replay_even_if_changed_spec_also_entails_goal(self):
        task = copy.deepcopy(_request(SPEC))
        original = invoke(task)
        task["receipt"] = original["receipt"]
        self.assertEqual(invoke(task), original)
        task["spec"]["facts"].append("otherDiscard")
        self.assertEqual(invoke(task)["status"], "rejected")

    def test_only_generated_identifiers_and_never_mission_lean(self):
        weird = "atom with punctuation \n brackets. #check True!"
        task = _request({"facts": [weird], "rules": [], "goal": weird})
        r = invoke(task)
        self.assertIn(weird, r["atom_indices"])
        self.assertNotIn(weird, r["lean_source"])
        self.assertEqual(invoke(dict(task, lean_binary="/tmp/user-controlled"))["status"], "rejected")
        self.assertEqual(invoke(dict(task, lean_source="theorem falseTarget : True := trivial"))["status"], "rejected")

    def test_audit_is_fail_closed(self):
        task = _request(SPEC)
        fake_audit = {"status": "finished", "code": 0, "stdout": "", "stderr": ""}
        with patch("logos.formal36.run", return_value=fake_audit):
            r = invoke(task, lean_binary=Path(__file__).resolve())
        self.assertEqual(r["status"], "lean_unverified")
        self.assertFalse(r["kernel_checked"])

    @unittest.skipUnless(ACTUAL_LEAN, "set FRONTIER_LEAN_BINARY to a trusted Lean 4 installation")
    def test_actual_lean_proof_countermodels_and_edge_cases(self):
        cases = [
            (SPEC, "proved", 6),
            ({"facts": ["b"], "rules": [{"if": ["a", "b"], "then": "c"}], "goal": "goal"}, "refuted", 2),
            ({"facts": [], "rules": [{"if": [], "then": "goal"}], "goal": "goal"}, "proved", 2),
            ({"facts": [], "rules": [], "goal": "goal"}, "refuted", 2),
            ({"facts": ["goal"], "rules": [], "goal": "goal"}, "proved", 4),
        ]
        for spec, status, theorems in cases:
            with self.subTest(spec=spec):
                r = invoke(_request(spec), lean_binary=LEAN)
                self.assertEqual(r["status"], "lean_verified", r.get("diagnostics"))
                self.assertEqual(r["conclusion"], status)
                self.assertTrue(r["kernel_checked"])
                self.assertEqual(len(r["statement_ids"]), theorems)
                self.assertEqual(r["axioms"], [])

    @unittest.skipUnless(ACTUAL_LEAN, "set FRONTIER_LEAN_BINARY to a trusted Lean 4 installation")
    def test_kernel_itself_rejects_erroneous_claim_and_countermodel(self):
        source = invoke(_request(SPEC))["lean_source"]
        self.assertIn("exact s1", source)
        self.assertIn("def valuation0 (i : Nat) : Bool :=", source)
        altered_model = source.replace("def valuation0 (i : Nat) : Bool :=\n  match i with"
                                       "\n  | 1 => true\n  | _ => false",
                                       "def valuation0 (_ : Nat) : Bool := true", 1)
        self.assertNotEqual(altered_model, source)
        for corrupted in (source.replace("exact s1", "exact f0", 1), altered_model):
            with tempfile.TemporaryDirectory(prefix="frontier-horn-test-") as d:
                response = run([LEAN, "-j1", "--stdin"], corrupted, d, seconds=10, memory_mib=8192)
            self.assertEqual(response["status"], "finished")
            self.assertNotEqual(response["code"], 0)

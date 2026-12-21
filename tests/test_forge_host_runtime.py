"""Tests through the adapter and a fresh process, not direct engine-only calls."""
import copy
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from frontier.harness import invoke


def problem():
    return {
        "kind": "lattice_slice_count", "dimensions": ["x"],
        "facets": [{"axis": "x", "coeff": [-1, 0, 0, 0]},
                   {"axis": "x", "coeff": [1, -1, 0, 0]}],
    }


class TestForgeNativeHost(TestCase):
    def test_status_and_resume_private_mission_without_legacy_collision(self):
        with TemporaryDirectory() as d:
            request = {"mission": "fair", "forge": problem(), "budget": 1}
            first = invoke("FRONTIER RESEARCH", request, d)
            self.assertEqual(first["status"], "open")
            historical = invoke("FRONTIER STATUS", {"mission": "fair"}, d)
            self.assertIsNone(historical["checkpoint"])
            backend = {"engine": "forge", "mission": "fair"}
            self.assertEqual(invoke("FRONTIER STATUS", backend, d)["checkpoint"], first["checkpoint"])
            more = invoke("FRONTIER RESUME", backend | {"budget": 10000}, d)
            self.assertTrue(more["restart"])
            self.assertEqual(more["status"], "verified")
            self.assertEqual(invoke("FRONTIER RESUME", backend, d)["checkpoint"], more["checkpoint"])

    def test_view_only_held_out_no_store(self):
        with TemporaryDirectory() as d:
            expect = invoke("FRONTIER RESEARCH", {"forge": problem(), "evaluation": True}, d)
            self.assertEqual(expect["status"], "verified")
            self.assertFalse(list(Path(d).iterdir()))
            with self.assertRaises(PermissionError):
                invoke("FRONTIER RESEARCH",
                       {"forge": problem(), "evaluation": True, "learn": True}, d)
            with self.assertRaises(PermissionError):
                invoke("FRONTIER RESEARCH", {"forge": problem(), "agents": 6}, d)
            self.assertFalse(list(Path(d).iterdir()))

    def test_verified_replay_rejects_different_premises(self):
        with TemporaryDirectory() as d:
            g = problem()
            cert = invoke("FRONTIER RESEARCH", {"forge": g, "evaluation": True}, d)["certificate"]
            self.assertTrue(invoke("FRONTIER VERIFY", {"forge": g, "certificate": cert}, d)["accepted"])
            other = copy.deepcopy(g)
            other["facets"][1]["coeff"][-1] = 1
            self.assertFalse(invoke("FRONTIER VERIFY", {"forge": other, "certificate": cert}, d)["accepted"])
            self.assertFalse(invoke("FRONTIER VERIFY", {"forge": g, "certificate": None}, d)["accepted"])

    def test_explicit_admission_and_head_checked_rollback(self):
        g = {"kind": "polynomial_antidifference", "variables": ["k"], "index": "k",
             "terms": [["1", [2]]]}
        with TemporaryDirectory() as d:
            req = {"forge": g, "learn": True}
            result = invoke("FRONTIER RESEARCH", req, d)
            self.assertEqual(result["status"], "verified")
            status = invoke("FRONTIER FORGE LIBRARY STATUS", {}, d)
            self.assertGreater(status["rows"], 0)
            guided = invoke("FRONTIER RESEARCH", {"forge": g, "evaluation": True,
                            "library_version": status["version"], "ablate": ["synthesis"]}, d)
            self.assertEqual(guided["status"], "verified")
            self.assertEqual(invoke("FRONTIER FORGE LIBRARY STATUS", {}, d), status)
            with self.assertRaises(ValueError):
                invoke("FRONTIER FORGE LIBRARY ROLLBACK", {"expected": "stale"}, d)
            restored = invoke("FRONTIER FORGE LIBRARY ROLLBACK", {"expected": status["version"]}, d)
            self.assertIsNone(restored["version"])
            self.assertEqual(restored["rows"], 0)

    def test_stdin_entry(self):
        result = subprocess.run([sys.executable, "-B", "-m", "frontier.harness", "FRONTIER RESEARCH", "-"],
                                input=json.dumps({"forge": problem(), "evaluation": True}),
                                text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout)["status"], "verified")

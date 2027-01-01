import json
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

from horizon.harness import invoke
from horizon.pentasynthesis_bridge import execute


class Pentasynthesis(unittest.TestCase):
    def test_optional_dependency(self):
        with patch.dict(sys.modules, {"pentasynthesis": None}):
            self.assertEqual(execute("check")["status"], "unavailable")
        self.assertTrue(invoke("HORIZON PRISM CAPABILITIES")["pentasynthesis"]["optional"])

    def test_boundaries(self):
        for req in ({"engine": "prism", "problem": {}}, {"seconds": True, "problem": {}},
                    {"problem": {}, "spec": {}}, {"problem": {}, "mission": "m"}):
            with self.assertRaises(ValueError):
                invoke("HORIZON PENTASYNTHESIS", req)

    def test_optional_worker(self):
        report = invoke("HORIZON PENTASYNTHESIS CHECK")
        if report.get("reason") == "Install the pentasynthesis extra":
            self.assertFalse(invoke("HORIZON PENTASYNTHESIS VERIFY",
                                    {"problem": {}, "certificate": {}})["accepted"])
            return
        self.assertEqual(report["status"], "ok")
        req = json.loads((Path(__file__).parents[1]/"examples/pentasynthesis.json").read_text())
        problems = [req["problem"], dict(kind="erdos261", origin=42, horizon=99),
                    dict(kind="erdos261", origin=42, horizon=100),
                    dict(kind="erdos647", costs=[1, 1, 1], origins=[25, 26, 60]),
                    dict(kind="automaton", transitions=[[0, 1], [1, 1]], start=0, accept=[1])]
        for problem in problems:
            request = dict(req, problem=problem)
            result = invoke("HORIZON RESEARCH", request)
            self.assertEqual((result["status"], result["text_status"]), ("finite_result", "open"))
            packet = result["certificate"]
            self.assertEqual(packet["problem"], problem)
            replay = dict(request, certificate=packet)
            self.assertTrue(invoke("HORIZON VERIFY", replay)["accepted"])
            packet["scope"] = "universal"
            self.assertFalse(invoke("HORIZON PENTASYNTHESIS VERIFY", replay)["accepted"])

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

    def test_discovery(self):
        req = json.loads((Path(__file__).parents[1] /
                          "examples/pentasynthesis-discovery.json").read_text())
        result = invoke("HORIZON RESEARCH", req)
        if result.get("reason") == "Install the pentasynthesis extra":
            self.skipTest("PENTASYNTHESIS extra not installed")
        self.assertEqual(result["status"], "recurrence_result")
        self.assertEqual(result["text_status"], "open")
        self.assertEqual(result["interaction"]["degree"], 2)
        self.assertEqual(len(result["plan"]["masks"]), 32)
        req.pop("search")
        replay = dict(req, certificate=result["certificate"], plan=result["plan"])
        self.assertTrue(invoke("HORIZON VERIFY", replay)["accepted"])
        replay["plan"]["masks"].pop()
        self.assertFalse(invoke("HORIZON VERIFY", replay)["accepted"])
        replay["plan"] = None
        self.assertFalse(invoke("HORIZON VERIFY", replay)["accepted"])
        request = {"engine": "pentasynthesis", "problem": {
            "kind": "discover", "initial": [2], "rules": [[[[1, 2], [1, 0]]]]*2}}
        failed = invoke("HORIZON RESEARCH", request)
        self.assertEqual(failed["status"], "open")
        self.assertNotIn("certificate", failed)

    def test_search_boundaries(self):
        for options in ({"search": {"code": "no"}}, {"width": 2}, {"plan": {}},
                        {"edits": [], "width": True}):
            with self.assertRaises(ValueError):
                invoke("HORIZON PENTASYNTHESIS", dict(problem={"kind": "discover"}, **options))

    def test_swarm_in_worker(self):
        req = json.loads((Path(__file__).parents[1] /
                          "examples/pentasynthesis-swarm.json").read_text())
        req["search"].update(with_state=True)
        result = invoke("HORIZON RESEARCH", req)
        if result.get("reason") == "Install the pentasynthesis extra":
            self.skipTest("PENTASYNTHESIS extra not installed")
        self.assertEqual(result["status"], "swarm_result")
        self.assertEqual(result["text_status"], "open")
        original = dict(engine="pentasynthesis", problem=req["problem"])
        replay = dict(original, certificate=result["certificate"])
        self.assertTrue(invoke("HORIZON VERIFY", replay)["accepted"])
        replay["certificate"]["result"]["target"][0] = 0
        self.assertFalse(invoke("HORIZON VERIFY", replay)["accepted"])
        resumed = invoke("HORIZON RESEARCH", dict(original, search={
            "seed": 42, "resume": result["checkpoint"], "steps": 24}))
        self.assertEqual(resumed["outcome"], "proved")
        transferred = invoke("HORIZON RESEARCH", dict(original, method={
            "moves": [[0, 0]], "order": 0}))
        self.assertEqual(transferred["outcome"], "proved")
        failed = invoke("HORIZON RESEARCH", dict(original, method={"moves": [], "order": 0}))
        self.assertEqual(failed["status"], "open")
        self.assertNotIn("certificate", failed)
        bad = dict(req["problem"], goal=[[1, "n"]])
        report = invoke("HORIZON RESEARCH", dict(original, problem=bad))
        self.assertEqual(report["outcome"], "refuted")
        self.assertEqual(report["text_status"], "open")

    def test_swarm_boundaries(self):
        for options in ({"search": {"with_state": 1}}, {"search": {"log": "private"}},
                        {"method": {}, "search": {}}, {"method": "execute"}):
            with self.assertRaises(ValueError):
                invoke("HORIZON PENTASYNTHESIS", dict(problem={"kind": "swarm"}, **options))

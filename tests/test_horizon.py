import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks.path_sum import run
from horizon.harness import invoke
from horizon.prism import apex, verify


class PathSum(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((Path(__file__).parents[1]/"examples/prism-path.json").read_text())["prism"]

    def test_paths(self):
        self.assertEqual(run(), dict(positive=36, verified=36, inconsistent=20, incorrect=0, refuted=20, open=0))

    def test_nonlinear_rational(self):
        # P=x², next=x²
        p = dict(kind="polynomial_path_sum", degree=2, branches=[
            {"next": [[[1,2]]], "cost": [[1,4],[-1,2]]}])
        self.assertEqual(apex(p)["insight"]["potential"], [[1,1,2]])
        p["branches"] = [{"next": [[[1,1],[1,0]]], "cost": [[1,1]]}]
        self.assertEqual(apex(p)["insight"]["potential"], [[-1,2,1],[1,2,2]])

    def test_binding_and_replay(self):
        c = apex(self.p)["certificate"]
        self.assertTrue(verify(self.p, c)["accepted"])
        changed = deepcopy(self.p)
        changed["branches"][1]["cost"] = []
        self.assertFalse(verify(changed, c)["accepted"])
        for term in ([2,1,1,1], [True,1,1,1], [1,0,1,1], [1,1,-1,2]):
            c["receipt"]["potential"] = [term]
            self.assertFalse(verify(self.p, c)["accepted"])

    def test_bounds(self):
        for p, budget in [(self.p, 7),
                          (self.p | {"degree": True}, 100), (self.p | {"extra": []}, 100)]:
            result = apex(p, budget=budget)
            self.assertEqual(result["status"], "open")
            self.assertLessEqual(result["work"], budget)

    def test_cli(self):
        with TemporaryDirectory() as root:
            out = invoke("HORIZON PRISM APEX", {"prism": self.p}, root)
            self.assertEqual(out["insight"]["potential"], [[1,1,1,1]])
            replay = invoke("HORIZON APEX REPLAY", {"receipt": out["receipt"]}, root)
            self.assertTrue(replay["accepted"])
        self.assertIn("polynomial_path_sum", invoke("HORIZON PRISM CAPABILITIES")["accelerator"]["typed_routes"])

    def test_degree_obstruction(self):
        p = self.p | {"degree": 1}
        result = apex(p)
        self.assertEqual(result["status"], "refuted")
        c = result["certificate"]
        c["receipt"]["obstruction"][0][1] = 0
        self.assertFalse(verify(p, c)["accepted"])
        self.assertEqual(apex(self.p)["status"], "verified")

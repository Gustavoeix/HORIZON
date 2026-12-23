import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from frontier.forge import engine
from horizon.atlas import run
from horizon.harness import invoke
from horizon.prism.discover import discover
from horizon.prism.semantic import translate

EXAMPLES = Path(__file__).resolve().parents[1]/"examples"


class GlobalRoutes(TestCase):
    def test_density(self):
        report = run(json.loads((EXAMPLES/"atlas-density.json").read_text()))
        self.assertEqual(report["density"],"4/9")
        self.assertTrue(report["inclusion_minimal"])
        self.assertEqual(report["additional_forbidden_triples"],
                         dict(modulus=9,step_residues=list(range(1,9))))
        self.assertEqual(len(report["reduced_shapes"]),4)
        for trial in report["trials"]:
            self.assertTrue(engine.verify(trial["problem"],trial["certificate"])["accepted"])
        trial = report["trials"][0]
        c = trial["certificate"]
        c["receipt"]["potential"] = [0]*len(c["receipt"]["potential"])
        self.assertFalse(engine.verify(trial["problem"],c)["accepted"])
        self.assertEqual(discover(trial["problem"],budget=1)["status"],"open")

    def test_domain(self):
        for d,status in (("Z","verified"),("R","refuted"),("N","verified")):
            r = discover(text=f"forall x in {d}: x*(x-1) >= 0")
            self.assertEqual(r["status"],status)
            self.assertTrue(r["replay"]["accepted"])
        self.assertEqual(discover(text="forall x in R: (x^2-2)^2 >= 0")["status"],"verified")
        self.assertEqual(discover(text="forall n in N: sum(k=0..n-1, 2*k+1) >= n^2")["status"],"verified")
        self.assertIsNone(translate("forall x in R: x.__class__ >= 0")["problem"])
        p = translate("forall x in R: (x^2-2)^2 >= 0")["problem"]
        c = discover(p)["certificate"]
        c["receipt"]["cuts"] = []
        self.assertFalse(engine.verify(p,c)["accepted"])

    def test_no_repeated_worker(self):
        p = dict(kind="global_polynomial_sign",domain="Z",coefficients=[0,-1,1])
        with TemporaryDirectory() as root:
            q = dict(mission="held",prism=p,budget=1)
            first = invoke("RESEARCH",q,root)
            self.assertEqual(first["status"],"open")
            resume = dict(engine="prism",mission="held")
            with patch("frontier.forge_runtime._call",side_effect=AssertionError):
                for command,data in [("RESEARCH",q),("RESUME",resume)]:
                    r = invoke(command,data,root)
                    self.assertEqual(r["work"],0)
                    self.assertEqual(r["checkpoint"],first["checkpoint"])
                    self.assertEqual(r["stop_reason"],"unchanged_search")
            self.assertEqual(invoke("RESUME",dict(resume,budget=10000),root)["status"],"verified")

    def test_partial_stop(self):
        with TemporaryDirectory() as root:
            with patch("frontier.forge_runtime._call",return_value=dict(status="partial",work=1)) as worker:
                invoke("RESEARCH",dict(prism={"kind":"stub"}),root)
                r = invoke("RESUME",dict(engine="prism"),root)
                self.assertFalse(r["resumed"])
                self.assertEqual(worker.call_count,1)

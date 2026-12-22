from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmarks.prism_compression import problem, compare
from frontier.forge import engine
from horizon.harness import invoke
from horizon.reading import extract, read


class QuadraticTheory(unittest.TestCase):
    def setUp(self):
        self.q = json.loads((Path(__file__).parents[1]/"examples/atlas-theory.json").read_text())

    def test_opt_in_for_one_request_only(self):
        with TemporaryDirectory() as folder:
            with patch("horizon.lens.urlopen") as fetch:
                invoke("HORIZON ATLAS ACTIVATE PLAN",self.q,folder)
                for command in ("ATLAS RUN","ATLAS PLAN","PRISM ATLAS RUN","ATLAS LITERATURE",
                                "ATLAS SHOW","PRISM ATLAS STATUS"):
                    with self.assertRaises(PermissionError):
                        invoke(command,{},folder)
                invoke("HORIZON APEX",{"prism":problem(4),"detail":"full"},folder)
                fetch.assert_not_called()
                self.assertEqual(list(Path(folder).iterdir()),[])

    def test_all_small_symmetric_matrices(self):
        for a,b,c in product(range(-2,3),repeat=3):
            p = dict(kind="quadratic_nonnegative",matrix=[[a,b],[b,c]])
            out = engine.research(p,budget=3)
            self.assertEqual(out["status"],"verified" if min(a,c)>=0 and a*c>=b*b else "refuted")
            self.assertTrue(engine.verify(p,out["certificate"])["accepted"])

    def test_lifted_negative_direction(self):
        p = dict(kind="quadratic_nonnegative",matrix=[[1,2,3],[2,4,7],[3,7,9]])
        out = engine.research(p,budget=4)
        self.assertLess(out["replay"]["value"],0)
        out["certificate"]["receipt"]["counterexample"]=[0]*3
        self.assertFalse(engine.verify(p,out["certificate"])["accepted"])

    def test_sharp_and_null(self):
        for d,expected in (([1,0,0,-1],[1,3]),([1,1,1,1],[0,1])):
            p = self.q["target"] | dict(kind="quadratic_sharp",direction=d)
            c = engine.research(p,budget=10)["certificate"]
            self.assertEqual(c["receipt"]["coefficient"],expected)
            self.assertTrue(engine.verify(p,c)["accepted"])
            for key,value in (("coefficient",[1,2]),("contact",[0]*4)):
                bad = deepcopy(c)
                bad["receipt"][key] = value
                self.assertFalse(engine.verify(p,bad)["accepted"])

    def test_shorter_certificate(self):
        a,b = compare(8,1)
        self.assertEqual((a["steps"],b["steps"]),(28,7))
        self.assertTrue(b["minimum"])
        p = problem(8)
        c = engine.research(p,budget=8)["certificate"]
        c["receipt"]["pivots"]=[0,0]
        self.assertFalse(engine.verify(p,c)["accepted"])
        self.assertEqual(engine.research(p,budget=1)["status"],"open")

    def test_unsupported_or_broken_chains(self):
        for text in ("x^2=y^2>=0", "x^3>=0", "__import__('os')>=0","z^2+1>=0"):
            with self.assertRaises(ValueError):
                extract(text)

    def test_cross_domain_and_autonomous_model(self):
        papers = self.q["papers"]
        a = read(papers,None,200,6)
        self.assertEqual(len(a["connections"]),1)
        self.assertEqual(len(a["operators"]),2)
        self.assertIn("refuted",{v["status"] for v in a["operators"].values()})
        p = a["auxiliary_model"]["problem"]
        self.assertTrue(engine.verify(p,a["composed"])["accepted"])
        self.assertTrue(any(l["certificate"]["receipt"]["coefficient"]==[1,2] for l in a["lemmas"]))
        self.assertTrue(a["obstacles"])
        for x in a["lemmas"]+a["obstacles"]:
            self.assertTrue(engine.verify(x["problem"],x["certificate"])["accepted"])

    def test_two_distinct_sources(self):
        papers = self.q["papers"][:1] + [dict(source="C",domain="other",text="$$a^2>=0$$")]
        p = dict(kind="quadratic_nonnegative",matrix=[[2,-1],[-1,1]])
        result = read(papers,p,100,0)
        self.assertEqual(len({t["operator"] for t in result["synthesis"]}),2)
        self.assertTrue(engine.verify(p,result["composed"])["accepted"])

    def test_bounded_handoff(self):
        r = invoke("HORIZON ATLAS ACTIVATE",self.q)
        self.assertEqual(r["target_status"],"proved")
        self.assertTrue(r["trace"][0]["replay"])
        summary = r["literature"]["study"]["summary"]
        self.assertEqual(summary["negative_examples"],1)
        self.assertEqual(summary["generated_directions"],10)
        self.assertEqual(r["generated"],10)
        self.assertFalse(invoke("HORIZON ATLAS ACTIVATE")["persistent"])
        for budget in range(12):
            out = read(self.q["papers"],self.q["target"],budget,4)
            self.assertLessEqual(out["spent"],budget)

    def test_arxiv_explicit_ids_only(self):
        from horizon.lens import arxiv
        with patch("horizon.lens.urlopen") as request:
            with self.assertRaises(ValueError):
                arxiv([dict(id="https://example.com",domain="test")])
            request.assert_not_called()
            stream = request.return_value.__enter__.return_value
            stream.read.return_value = br'<title>A</title><math alttext="(x_{1}-x_{2})^{2}\geq 0"></math>'
            q = dict(conjecture="A",arxiv=[dict(id="2301.12345v1",domain="analysis")])
            r = invoke("HORIZON ATLAS ACTIVATE READ",q)
            self.assertEqual(r["retrieval"][0]["extracted"],1)
            self.assertEqual(len(r["literature"]["study"]["operators"]),1)
            self.assertEqual(r["target_status"],"conjectural")
            request.assert_called_once_with("https://arxiv.org/html/2301.12345v1",timeout=10)

    def test_reading_preserves_existing_gaps(self):
        a = invoke("ATLAS ACTIVATE",self.q | {"hypotheses":[dict(id="gap",statement="open")],
                                             "routes":[["gap"]]})
        self.assertEqual(a["unavoidable"],["gap"])

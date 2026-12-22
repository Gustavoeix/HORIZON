import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmarks.path_sum import cases
from frontier.forge.engine import verify
from frontier.forge.ir import digest
from horizon.atlas import run
from horizon.harness import invoke
from horizon.lens import search


class Atlas(unittest.TestCase):
    def setUp(self):
        self.q = json.loads((Path(__file__).parents[1]/"examples/atlas-path.json").read_text())
        self.p = self.q["target"]

    def test_transfer_and_direct(self):
        a,b = run(self.q),run(self.q | {"policy":"direct"})
        self.assertTrue(a["trace"][0]["transfer"])
        self.assertLess(a["spent"],b["spent"])
        for out in (a,b):
            self.assertTrue(verify(self.p,out["evidence"][digest(self.p)])["accepted"])

    def test_conflict(self):
        _,p = list(cases())[1]
        out = run(self.q | {"target":p})
        self.assertEqual(out["target_status"],"refuted")
        self.assertTrue(out["trace"][0]["conflict"])
        self.assertTrue(verify(p,out["evidence"][digest(p)])["accepted"])

    def test_failed_transfer(self):
        self.p["branches"][1]["cost"] = [[2,2,0]]
        a = run(self.q | {"attempts":1})
        self.assertFalse(a["trace"][0]["transfer"])
        self.assertEqual(a["target_status"],"conjectural")
        self.assertEqual(run(self.q)["trace"][1]["id"],"target")

    def test_false_route_does_not_refute_conjecture(self):
        q = dict(conjecture="Unformalized conjecture", hypotheses=[
            dict(id="false",problem=self.p | {"degree":1},chance=99),
            dict(id="open",statement="Missing bridge",experiment=dict(protocol="sample",observations="passed"))],
            routes=[["false"],["open"]])
        a = run(q)
        self.assertEqual(a["records"]["false"]["status"],"refuted")
        self.assertEqual(a["records"]["open"]["status"],"experimental")
        self.assertEqual(a["unavoidable"],["open"])
        self.assertEqual(a["target_status"],"conjectural")
        self.assertFalse(a["conditional_ready"])

    def test_shared_dependency_and_duplicates(self):
        q = dict(conjecture="Shear formula", hypotheses=[
            dict(id="unused",problem=self.p | {"degree":1}),
            dict(id="a",problem=self.p),dict(id="b",problem=self.p,requires=["a"])],
            routes=[["b"]])
        a = run(q)
        self.assertEqual(len(a["trace"]),1)
        self.assertTrue(a["conditional_ready"])
        self.assertEqual(a["target_status"],"conjectural")
        self.assertEqual(a["records"]["unused"]["status"],"conjectural")
        q["hypotheses"][1]["requires"] = ["b"]
        with self.assertRaises(ValueError):
            run(q)

    def test_limits(self):
        for budget in range(12):
            a = run(self.q | {"budget":budget})
            self.assertLessEqual(a["spent"],budget)
            self.assertEqual(a["spent"],sum(t["charged"] for t in a["trace"]))
        self.assertEqual(run(self.q|{"attempts":0})["trace"],[])

    def test_literature(self):
        s = dict(url="doi:example",facet="obstacles",links=["target"],note="review")
        a = run(self.q | {"sources":[s,s],"catalog":[dict(title="Polynomial shear paths",url="example")],
                          "attempts":0})
        self.assertEqual(a["literature"]["omitted"],1)
        self.assertEqual(len(a["literature"]["agenda"]),14)
        self.assertEqual(a["literature"]["leads"][0]["link"],"conjecture")
        self.assertEqual(a["target_status"],"conjectural")
        with patch("horizon.lens.urlopen",side_effect=TimeoutError):
            self.assertEqual(search({"queries":["shear"]})["failed_queries"],["shear"])

    def test_snapshot_and_untrusted_evidence(self):
        with TemporaryDirectory() as root:
            q = self.q | {"learn":True}
            first = invoke("ATLAS ACTIVATE",q,root)
            second = invoke("ATLAS ACTIVATE",q,root)
            self.assertTrue(second["trace"][0]["replay"])
            saved = invoke("ATLAS ACTIVATE SHOW",{"snapshot":first["snapshot"]},root)
            self.assertEqual(saved["request"]["target"],self.p)
            with self.assertRaises(ValueError):
                invoke("ATLAS ACTIVATE",q | {"evaluation":True},root)
            out = invoke("ATLAS ACTIVATE",self.q | {"evaluation":True},root)
            self.assertFalse(out["trace"][0]["replay"])
            evidence = {digest(self.p):{"forged":True}}
            self.assertEqual(run(self.q | {"evidence":evidence,"attempts":1})["target_status"],"conjectural")

    def test_conjunction_replay(self):
        p = dict(kind="all_of",goals=[self.p,self.p,self.p | {"degree":2}])
        a = run(self.q | {"target":p})
        self.assertEqual(a["target_status"],"proved")
        self.assertEqual(len(a["trace"]),3)
        self.assertTrue(verify(p,a["evidence"][digest(p)])["accepted"])
        p["goals"].append(self.p | {"degree":1})
        self.assertEqual(run(self.q | {"target":p})["stop"],"refuted_child")

    def test_many_irrelevant_ideas(self):
        ideas = [dict(id=f"lead{i}",statement=f"Unlinked lead {i}") for i in range(350)]
        q = dict(conjecture="Example",hypotheses=ideas+[dict(id="bridge",problem=self.p)],
                 routes=[["bridge"]])
        a = run(q)
        self.assertEqual([row["id"] for row in a["trace"]],["bridge"])

    def test_refutation_is_not_a_positive_premise(self):
        _,p = list(cases())[1]
        certs = run(self.q | {"target":p})["evidence"]
        bad = dict(kind="conjunction",children=certs)
        self.assertFalse(verify(dict(kind="all_of",goals=[p]),bad)["accepted"])

    def test_dominated_route(self):
        q = dict(conjecture="Example", hypotheses=[
            dict(id="a", problem=self.p), dict(id="b", problem=self.p | {"degree":1}),
            dict(id="gap",statement="Unverified bridge")],
            routes=[["a","gap"],["a","b","gap"]])
        a = run(q)
        self.assertEqual([t["id"] for t in a["trace"]],["a"])
        self.assertEqual(a["unavoidable"],["gap"])

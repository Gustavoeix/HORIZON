"""Mathematical boundaries of finite, graph and arithmetic replay."""
from copy import deepcopy
from unittest import TestCase
from logos.apodeixis import audit
from logos.aporia import search
from logos.core import parse
from logos.heuresis import invariant


class ExactEvidence(TestCase):
    def test_finite_witness_is_replayable_without_prefix_scan(self):
        d = dict(objects={"a": "T", "x": "T"}, domains={"T": ["zero", "one"]},
                 goal=["eq", "x", "a"])
        s = parse(d)
        r = search(s, d, 4)
        self.assertEqual(r["spent"], 2)
        self.assertEqual(audit("finite", s, d, r, 1), ("refuted", "E2"))
        for x in ("outside", False, 1):
            bad = {"witness": {"a": "zero", "x": x}}
            self.assertEqual(audit("finite", s, d, bad, 4)[0], "open")

    def test_harness_finite_verify_does_not_repeat_search(self):
        from tempfile import TemporaryDirectory
        from frontier.harness import invoke

        d = dict(objects=dict.fromkeys(("p", "q", "r"), "Bool"),
                 goal=["implies", "p", ["implies", "q", ["implies", "r", False]]],
                 operators=["finite"])
        with TemporaryDirectory() as path:
            r = invoke("FRONTIER DISCOVER", dict(d, full=True), path)
            self.assertEqual(r["status"], "refuted")
            cert = r["attempts"][0]
            self.assertEqual(cert["evidence"]["spent"], 8)
            self.assertEqual(invoke("FRONTIER VERIFY", dict(d, certificate=cert, budget=4), path)["status"],
                             "refuted")

    def test_harness_replays_graph_and_map_claims_on_exact_input(self):
        from tempfile import TemporaryDirectory
        from frontier.harness import invoke

        graph = dict(graph={"vertices": 3, "edges": [[0, 1]]}, operators=["graph"])
        maps = dict(objects={"x": "Z", "y": "Z"}, maps=[dict(x=["add", "x", 1], y="y")],
                    degree=1, operators=["invariant"])
        with TemporaryDirectory() as path:
            for d, expected, altered in (
                (graph, "maximum", dict(graph, graph={"vertices": 3, "edges": [[0, 1], [1, 2]]})),
                (maps, "identity", dict(maps, maps=[dict(x="x", y=["add", "y", 1])])),
            ):
                with self.subTest(expected=expected):
                    r = invoke("FRONTIER DISCOVER", dict(d, full=True), path)
                    self.assertEqual(r["status"], expected)
                    cert = r["attempts"][0]
                    self.assertEqual(invoke("FRONTIER VERIFY", dict(d, budget=32, certificate=cert), path)["status"],
                                     expected)
                    with self.assertRaisesRegex(ValueError, "wrong certificate context"):
                        invoke("FRONTIER VERIFY", dict(altered, budget=32, certificate=cert), path)
                    if expected == "identity":
                        wrong = deepcopy(cert)
                        wrong["evidence"]["variables"] = ["y", "x"]
                        self.assertEqual(invoke("FRONTIER VERIFY", dict(d, budget=32, certificate=wrong), path)["status"],
                                         "open")

    def test_graph_certificate_belongs_to_integer_simple_graph(self):
        d = {"graph": {"vertices": 3, "edges": [[0, 1]]}}
        s = parse(d)
        self.assertEqual(audit("graph", s, d, {"independent": [0, 2]}, 20), ("maximum", "E2"))
        bad = {"independent": [False, 2]}
        self.assertEqual(audit("graph", s, d, bad, 20)[0], "open")
        bad = {"independent": [0.0, 2]}
        self.assertEqual(audit("graph", s, d, bad, 20)[0], "open")
        bad = {"independent": [0, 2], "symmetries": [[0, 2, 1]]}
        self.assertEqual(audit("graph", s, d, bad, 20)[0], "open")

    def test_invariant_coordinate_order_is_part_of_the_certificate(self):
        d = dict(objects={"x": "Z", "y": "Z"}, maps=[dict(x=["add", "x", 1], y="y")],
                 degree=1)
        s = parse(d)
        r = invariant(d, 8)
        self.assertEqual(r["vectors"], [[0, 1]])
        self.assertEqual(audit("invariant", s, d, r, 8), ("identity", "E2"))
        r["variables"] = ["y", "x"]
        self.assertEqual(audit("invariant", s, d, r, 8)[0], "open")

    def test_ratio_requires_the_exact_nonzero_guard_and_a_defined_region(self):
        positive = dict(objects={"x": "Z", "y": "Z"},
                        maps=[dict(x=["mul",2,"x"], y=["mul",2,"y"])])
        s = parse(positive)
        r = invariant(positive, 12)
        r.update(vectors=[], extra=[], squared_norm_nonincreasing=False)
        self.assertTrue(r["ratios"])
        self.assertEqual(audit("invariant", s, positive, r, 12), ("identity", "E2"))
        no_guard = deepcopy(r)
        no_guard["ratios"][0].pop("requires")
        self.assertEqual(audit("invariant", s, positive, no_guard, 12)[0], "open")
        zero_map = dict(positive, maps=[dict(x=0, y=0)])
        self.assertEqual(audit("invariant", parse(zero_map), zero_map, r, 12)[0], "open")

    def test_modular_replay_requires_integer_polynomial_premises(self):
        positive = dict(objects={"x":"Z"}, goal=False, context=[["eq",["mul",2,"x"],1]])
        self.assertEqual(audit("modular", parse(positive), positive, {"modulus": 2}, 4), ("proved", "E2"))
        rational = dict(objects={"x":"Q","z":"Z"}, goal=False,
                        context=[["eq",["mul",["rat",2,1],"x"],["rat",1,1]],["eq","z",0]])
        self.assertEqual(audit("modular", parse(rational), rational, {"modulus": 2}, 8)[0], "open")


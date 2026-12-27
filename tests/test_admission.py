"""Typed recognition, replay against original hypotheses, and ablations."""

import sys
import unittest
from copy import deepcopy
from importlib.util import find_spec
from unittest.mock import patch

from horizon.prism import apex, research, verify

SCALE = find_spec("scale") is not None


def coupled():
    x, y = [[1, [1, 0]]], [[1, [0, 1]]]
    return {
        "kind": "polynomial_orbit",
        "variables": ["x", "y"],
        "initial": [0, 0],
        "degree": 4,
        "maps": {"rotate": [y, [[-1, [1, 0]]]]},
        "identity": x,
    }


def slopes():
    return {
        "kind": "polynomial_path_sum",
        "initial": [1, 2],
        "degree": 4,
        "branches": [
            {"next": [[[2, 1, 0]], [[3, 0, 1]]], "cost": [[5, 1, 0], [4, 0, 1]]}
        ],
    }


class Admission(unittest.TestCase):
    def check(self, p, route):
        r = apex(p)
        self.assertEqual(r["status"], "verified", r)
        accounting = r["accounting"]
        self.assertEqual(accounting["routes"][-1][:2], [route, "candidate"])
        self.assertLessEqual(
            sum(entry[2] for entry in accounting["routes"])
            + accounting["public_boundary_replay_units"],
            r["work"],
        )
        c = r["certificate"]
        with patch.dict(sys.modules, {"scale": None}):
            self.assertTrue(verify(p, c)["accepted"])
        return c

    def test_division_including_negative_rationals(self):
        p = coupled()
        p["identity"] = [["-1/2", [2, 0]], ["-1/2", [0, 2]]]
        c = self.check(p, "principal")
        self.assertEqual(c["receipt"]["induction"], [[[[0, 1, [0, 0]]]]])
        c["receipt"]["induction"][0][0][0][1] = -1
        self.assertFalse(verify(p, c)["accepted"])
        p["initial"] = [1, 1]
        r = research(p)
        self.assertEqual(r["status"], "refuted")
        self.assertEqual(r["routes"][0][0], "initial")

    @unittest.skipUnless(SCALE, "optional SCALE")
    def test_dual_and_forward_lifts(self):
        p = coupled()
        cert = self.check(p, "S2")
        self.assertEqual(len(cert["receipt"]["equations"]), 2)
        del p["identity"]
        p["exclude"] = [0, 3]
        self.check(p, "S2")
        p["exclude"] = [0, 0]
        self.assertEqual(research(p)["status"], "refuted")

    @unittest.skipUnless(SCALE, "optional SCALE")
    def test_independent_slope_reconstruction_and_mutation(self):
        p = slopes()
        cert = self.check(p, "S3")
        self.assertEqual(cert["receipt"]["potential"], [[5, 1, 1, 0], [2, 1, 0, 1]])
        bad = deepcopy(cert)
        bad["receipt"]["potential"][0][0] = 4
        self.assertFalse(verify(p, bad)["accepted"])
        self.assertEqual(research(p, budget=200)["status"], "verified")
        self.assertEqual(
            research(p, budget=200, ablate=["structural"])["status"], "open"
        )

    def test_underidentified_or_missing_library(self):
        p = slopes()
        p["branches"][0]["next"][1] = [[1, 0, 1]]
        p["branches"][0]["cost"].pop()
        for case in [p, coupled()]:
            with patch.dict(sys.modules, {"scale": None}):
                r = research(case)
            self.assertEqual(r["status"], "verified")
            self.assertTrue(any(a[1] == "declined" for a in r["routes"]))
            self.assertTrue(verify(case, r["certificate"])["accepted"])
        r = research(p)
        self.assertEqual(r["routes"][0][:2], ["S3", "declined"])
        self.assertTrue(verify(p, r["certificate"])["accepted"])

    def test_no_false_certificate_on_small_budget(self):
        for p in [slopes(), coupled()]:
            for budget in (0, 5, 17, 60, 95, 150):
                r = research(p, budget=budget)
                self.assertLessEqual(r["work"], budget)
                if r["certificate"] is not None:
                    self.assertTrue(verify(p, r["certificate"])["accepted"])
                else:
                    self.assertEqual(r["status"], "open")

    @unittest.skipUnless(SCALE, "optional SCALE")
    def test_rule_components_and_shared_alternatives(self):
        p = {
            "kind": "shared_horn_proof",
            "hypotheses": ["base"],
            "goals": [],
            "max_cost": 24,
            "max_depth": 3,
            "rules": [],
        }

        def add(head, parents, price):
            p["rules"].append(
                {
                    "id": str(len(p["rules"])),
                    "conclusion": head,
                    "premises": parents,
                    "cost": price,
                }
            )

        for i in range(12):
            goal = f"g{i}"
            p["goals"].append(goal)
            add(goal, ["base"], 4)
            add(f"x{i}", ["base"], 1)
            add(f"y{i}", [f"x{i}"], 1)
            add(goal, [f"y{i}"], 0)
        r = research(p)
        self.assertEqual(r["accounting"]["planning"], "independent")
        self.assertEqual(r["certificate"]["receipt"]["cost"], 24)
        self.assertEqual(len(r["accounting"]["component_methods"]), 12)
        self.assertTrue(verify(p, r["certificate"])["accepted"])
        self.assertEqual(research(p, ablate=["decomposition"])["status"], "open")
        # A cheaper producer hidden behind two initially unused alternatives
        # joins the first two goals. Charging it twice would miss the cap.
        add("bridge", ["base"], 3)
        add("g0", ["bridge"], 0)
        add("g1", ["bridge"], 0)
        p["max_cost"] = 23
        r = research(p)
        self.assertEqual(len(r["accounting"]["component_methods"]), 11)
        self.assertTrue(verify(p, r["certificate"])["accepted"])
        self.assertEqual(r["certificate"]["receipt"]["cost"], 23)
        self.assertIsNone(research(dict(p, max_cost=22))["certificate"])

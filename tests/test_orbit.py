"""Induction on all words, negative evidence on one actual word."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from frontier.forge.ir import digest
from horizon.harness import invoke
from horizon.prism import apex, research, verify


def example(name):
    return json.loads(
        (Path(__file__).parents[1] / "examples" / f"prism-{name}.json").read_text()
    )["prism"]


def rebind(cert, p):
    c = deepcopy(cert)
    c["problem"] = c["receipt"]["source"] = digest(p)
    return c


class Orbit(unittest.TestCase):
    def checked(self, p, polarity="proof"):
        result = apex(p)
        self.assertEqual(
            result["status"], "verified" if polarity == "proof" else "refuted", result
        )
        c = result["certificate"]
        with patch(
            "frontier.forge.orbit._close",
            side_effect=AssertionError("constructor used in replay"),
        ):
            self.assertEqual(verify(p, c)["polarity"], polarity)
        return c

    def test_discover_without_conserved_quantity(self):
        p = example("orbit")
        base = {k: p[k] for k in ("variables", "maps", "degree")}
        old = dict(
            base,
            kind="polynomial_first_integrals",
            separate={"initial": p["initial"], "target": p["exclude"]},
        )
        self.assertEqual(research(old)["status"], "open")
        cert = self.checked(p)
        receipt = cert["receipt"]
        self.assertEqual(len(receipt["equations"]), 1)
        self.assertEqual(receipt["induction"][0][0][0][2], [1, 0])
        for changes in [
            {"initial": [0, 1]},
            {"exclude": [1000, 1000000]},
            {"degree": 1},
        ]:
            q = p | changes
            self.assertFalse(verify(q, rebind(cert, q))["accepted"])
        for field in ("induction", "conclusion", "equations"):
            c = deepcopy(cert)
            c["receipt"][field] = []
            self.assertFalse(verify(p, c)["accepted"])
        for fake in (
            [0, 1, [0, 0]],
            [0, True, [1, 0]],
            [False, 1, [1, 0]],
            [0, 1, [-1, 1]],
        ):
            c = deepcopy(cert)
            c["receipt"]["induction"][0][0][0] = fake
            self.assertFalse(verify(p, c)["accepted"])

    def test_mutually_supporting_equations(self):
        # The errors y-x and z-2x rotate by a quarter turn.
        p = {
            "kind": "polynomial_orbit",
            "variables": ["x", "y", "z"],
            "degree": 1,
            "maps": {
                "turn": [
                    [[1, [1, 0, 0]], [1, [0, 0, 0]]],
                    [[1, [0, 0, 1]], [-1, [1, 0, 0]], [1, [0, 0, 0]]],
                    [[3, [1, 0, 0]], [-1, [0, 1, 0]], [2, [0, 0, 0]]],
                ]
            },
            "initial": [0, 0, 0],
            "identity": [[1, [0, 1, 0]], [-1, [1, 0, 0]]],
        }
        c = self.checked(p)
        self.assertEqual(len(c["receipt"]["equations"]), 2)
        c["receipt"]["induction"][0].pop()
        self.assertFalse(verify(p, c)["accepted"])

    def test_reject_finite_coincidence(self):
        # y=0 for the first four states. It fails at step four, beyond the
        # first linearly dependent sample at degree one.
        p = {
            "kind": "polynomial_orbit",
            "variables": ["x", "y"],
            "degree": 1,
            "maps": {"step": [[[1, [1, 0]], [1, [0, 0]]], [[1, [0, 1]]]]},
            "initial": [0, 0],
            "identity": [[1, [0, 1]]],
        }
        c = self.checked(p)
        p["maps"]["step"][1].extend([[1, [3, 0]], [-3, [2, 0]], [2, [1, 0]]])
        self.assertFalse(verify(p, rebind(c, p))["accepted"])
        # Reconsider the lost distinction using x² and x³ from the failed step.
        c = self.checked(p, "refutation")
        self.assertEqual(c["receipt"]["counterexample"], [0] * 4)

    def test_open_without_a_proof_or_a_path(self):
        p = {
            "kind": "polynomial_orbit",
            "variables": ["x"],
            "degree": 2,
            "initial": [0],
            "maps": {"tick": [[[1, [1]], [1, [0]]]]},
            "exclude": [-1],
        }
        result = apex(p)
        self.assertEqual(result["status"], "open")
        self.assertIsNone(result["certificate"])

    def test_original_path_or_no_refutation(self):
        p = example("orbit")
        p["exclude"] = [3, 9]
        c = self.checked(p, "refutation")
        c["receipt"]["counterexample"] = []
        self.assertFalse(verify(p, c)["accepted"])
        self.checked(dict(p, exclude=[0, 0]), "refutation")
        # Each coordinate can reach its own target. No single word reaches both.
        p["maps"] = {"shift": [[[1, [1, 0]], [1, [0, 0]]], [[1, [0, 1]], [1, [0, 0]]]]}
        self.checked(dict(p, exclude=[1, 2], degree=1))

    def test_projection_ignores_unrelated_explosive_coordinate(self):
        p = example("orbit")
        p["variables"].append("noise")
        p["initial"].append("3/2")
        p["exclude"].append(1)
        for action in p["maps"].values():
            for poly in action:
                for _, e in poly:
                    e.append(0)
            action.append([[1, [0, 0, 4]]])
        c = self.checked(p)
        self.assertTrue(
            all(e[-1] == 0 for f in c["receipt"]["equations"] for _, e in f)
        )
        # A forged projection misses a dependency on the discarded coordinate.
        p["maps"]["jump"][0].append([1, [0, 0, 1]])
        self.assertFalse(verify(p, rebind(c, p))["accepted"])

    def test_conditional_sum_and_global_obstruction(self):
        p = example("seeded-path")
        c = self.checked(p)
        self.assertEqual(
            c["receipt"]["potential"], [[-1, 2, 0, 1], [1, 6, 1, 0], [1, 3, 1, 1]]
        )
        q = deepcopy(p)
        del q["initial"]
        self.checked(q, "refutation")
        self.assertFalse(verify(q, rebind(c, q))["accepted"])
        changed = deepcopy(p)
        changed["branches"][0]["cost"].append([1, 0, 0])
        self.assertFalse(verify(changed, rebind(c, changed))["accepted"])
        for field in ("potential", "conclusion"):
            forged = deepcopy(c)
            forged["receipt"][field][0] = []
            self.assertFalse(verify(p, forged)["accepted"])

    def test_fallback_requires_discarded_coordinate(self):
        # A cost-only projection to x misses the accumulator y.
        p = {
            "kind": "polynomial_path_sum",
            "initial": [1, 0],
            "degree": 1,
            "branches": [
                {"next": [[[1, 1, 0]], [[1, 0, 1], [1, 1, 0]]], "cost": [[1, 1, 0]]}
            ],
        }
        self.assertEqual(self.checked(p)["receipt"]["potential"], [[1, 1, 0, 1]])

    def test_budget_includes_replay_and_failures(self):
        p = example("seeded-path")
        r = research(p)
        self.assertGreater(r["replay"]["work"], 0)
        for budget in (0, 2, r["work"] - 1, r["work"]):
            result = research(p, budget=budget)
            self.assertLessEqual(result["work"], budget)
            self.assertEqual(result["certificate"] is not None, budget == r["work"])
        self.assertEqual(research(p, ablate=["extensible_discovery"])["status"], "open")
        for bad in [
            {"initial": []},
            {"initial": [0, True]},
            {"initial": ["1/0", 0]},
            {"extra": 1},
        ]:
            self.assertIsNone(apex(p | bad)["certificate"])

    def test_worker_and_replay(self):
        p = example("orbit")
        with TemporaryDirectory() as root:
            ans = invoke("HORIZON APEX", {"prism": p, "detail": "full"}, root)
            self.assertEqual(ans["insight"]["decision"], "unreachable")
            self.assertTrue(
                invoke(
                    "HORIZON VERIFY",
                    {"prism": p, "certificate": ans["certificate"]},
                    root,
                )["accepted"]
            )
            self.assertEqual(ans["host_calls"], 0)

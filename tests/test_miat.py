import json
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

from horizon.harness import invoke
from horizon.prism import apex, research, verify


@unittest.skipUnless(find_spec("scale"), "requires the optional SCALE library")
class Integration(unittest.TestCase):
    def setUp(self):
        self.shared = json.loads(
            (Path(__file__).parents[1] / "examples/prism-shared.json").read_text()
        )["prism"]

    def checked(self, p):
        result = apex(p)
        self.assertEqual(result["status"], "verified", result)
        c = result["certificate"]
        self.assertTrue(verify(p, c)["accepted"])
        self.assertFalse(verify(dict(p, extra=True), c)["accepted"])
        return c

    def test_plans(self):
        p = self.shared
        c = self.checked(p)
        self.assertEqual(c["receipt"]["cost"], 5)
        c["receipt"]["steps"].reverse()
        self.assertFalse(verify(p, c)["accepted"])
        for b in (0, 1, 32, 70, 95):
            r = research(p, budget=b)
            self.assertLessEqual(r["work"], b)
            self.assertIsNone(r["certificate"])
        self.assertIsNone(apex(dict(p, max_cost=4))["certificate"])
        self.assertIsNone(apex(dict(p, goals=["unknown"]))["certificate"])

    def test_graphs(self):
        p = {
            "kind": "signed_assignment",
            "vertices": ["x", "y"],
            "edges": [["x", "y", -1]],
        }
        c = self.checked(p)
        c["receipt"]["x"] = True
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, edges=[["x", "x", -1]]))["certificate"])
        p = {
            "kind": "tight_paths",
            "vertices": ["x", "y"],
            "edges": [["x", "y", 1], ["y", "x", 1]],
            "paths": [[0]],
        }
        c = self.checked(p)
        c["receipt"]["x"] += 1
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, paths=[[0], [1]]))["certificate"])

    def test_linear(self):
        p = {
            "kind": "nuisance_completion",
            "candidate": [1, 2],
            "measurements": [[1, 1]],
            "target": [4],
            "nuisance": [[1, 1]],
        }
        c = self.checked(p)
        self.assertEqual(c["receipt"], ["3/2", "5/2"])
        c["receipt"] = ["2", "2"]
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, nuisance=[[1, -1]]))["certificate"])

    def test_guidance(self):
        p = {
            "kind": "finite_guidance",
            "legal": {"a": ["i"], "b": ["j"]},
            "prices": {"i": 1, "j": 2},
            "tests": {
                "fast": [1, {"a": "0", "b": "1"}],
                "slow": [5, {"a": "a", "b": "b"}],
            },
        }
        c = self.checked(p)
        self.assertEqual(c["receipt"]["worst"], 3)
        c["receipt"]["tree"]["branches"]["0"]["deliver"] = "j"
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, tests={}))["certificate"])

    def test_public_replay(self):
        with TemporaryDirectory() as root:
            r = invoke("HORIZON APEX", {"prism": self.shared}, root)
            out = invoke(
                "HORIZON APEX REPLAY",
                {"receipt": r["receipt"], "expected_insight": r["insight"]},
                root,
            )
            self.assertTrue(out["accepted"])
            r = invoke(
                "HORIZON RESEARCH", {"prism": self.shared, "evaluation": True}, root
            )
            self.assertTrue(
                invoke(
                    "HORIZON VERIFY",
                    {"prism": self.shared, "certificate": r["certificate"]},
                    root,
                )["accepted"]
            )

    def test_proposal_is_never_a_premise(self):
        for ids in (["c", "d", "e"], ["d", "e"], ["ghost"]):
            p = dict(self.shared, proposal=ids)
            result = research(p)
            self.assertTrue(verify(p, result["certificate"])["accepted"])
            self.assertEqual(result["certificate"]["receipt"]["cost"], 5)
        p = dict(self.shared, proposal=["d", "e"], hypotheses=[])
        self.assertIsNone(apex(p)["certificate"])

    def test_observation_history(self):
        from horizon.lens import next_observation

        p = {
            "kind": "finite_guidance",
            "legal": {"a": ["i"], "b": ["j"]},
            "prices": {"i": 1, "j": 2},
            "tests": {"split": [1, {"a": "0", "b": "1"}]},
        }
        c = self.checked(p)
        self.assertEqual(next_observation(p, c, [])["test"], "split")
        self.assertEqual(next_observation(p, c, [["split", "0"]])["instruction"], "i")
        with self.assertRaises(ValueError):
            next_observation(p, c, [["split", "b"]])

    def test_transfer_rechecks_assumptions(self):
        from horizon.atlas import transfer_plan

        p = self.shared
        c = self.checked(p)
        target = transfer_plan(p, c, dict(p, hypotheses=[]))
        self.assertIsNone(apex(target)["certificate"])
        with self.assertRaises(ValueError):
            transfer_plan(p, c, dict(p, rules=p["rules"][:-1]))

    def test_prefix_compiler(self):
        rules = []
        goals = []
        for i in range(10):
            g = f"g{i}"
            goals.append(g)
            for name, prem, head, c in [
                (g, [], g, 2),
                (f"x{i}", [], str(i), 1),
                (f"z{i}", [str(j) for j in range(i + 1)], g, 0),
            ]:
                rules.append(
                    {"id": name, "premises": prem, "conclusion": head, "cost": c}
                )
        p = {
            "kind": "shared_horn_proof",
            "hypotheses": [],
            "goals": goals,
            "rules": rules,
            "max_depth": 2,
            "max_cost": 10,
        }
        answer = research(p)
        self.assertEqual(answer["accounting"]["planning"], "prefix")
        self.assertEqual(answer["accounting"]["complete_P2_join_floor"], 524800)
        self.assertLess(answer["work"], answer["accounting"]["complete_P2_join_floor"])
        r = self.checked(p)["receipt"]
        self.assertEqual((r["depth"], r["cost"], len(r["steps"])), (2, 10, 20))
        self.assertIsNone(research(dict(p, max_depth=1))["certificate"])

    def test_timed_paths(self):
        p = dict(self.shared, max_depth=2)
        result = research(p)
        self.assertEqual(result["accounting"]["planning"], "closure")
        # Requiring an extra intermediate fact breaks the two-level contract.
        from copy import deepcopy

        chain = deepcopy(p)
        chain["rules"][2]["premises"] = ["init"]
        chain["rules"].append(
            {"id": "start", "premises": ["base"], "conclusion": "init", "cost": 0}
        )
        planned = research(dict(chain, max_depth=3))
        self.assertEqual(planned["accounting"]["planning"], "pending_maxima")
        self.assertEqual(planned["certificate"]["receipt"]["depth"], 3)
        self.assertIsNone(research(chain)["certificate"])
        c = self.checked(p)
        c["receipt"]["depth"] = 1
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, max_depth=1))["certificate"])
        self.assertIsNone(apex(dict(p, max_depth=True))["certificate"])
        p = dict(
            p,
            hypotheses=["0"],
            goals=["8"],
            max_cost=8,
            max_depth=8,
            rules=[
                {
                    "id": str(i),
                    "premises": [str(i - 1)],
                    "conclusion": str(i),
                    "cost": 1,
                }
                for i in range(1, 9)
            ],
        )
        c = self.checked(p)
        self.assertEqual(c["receipt"]["height"], 4)
        c["receipt"]["height"] = 3
        self.assertFalse(verify(p, c)["accepted"])
        c["receipt"]["height"] = 4
        c["receipt"]["groups"][0].reverse()
        self.assertFalse(verify(p, c)["accepted"])
        self.assertIsNone(apex(dict(p, max_depth=4))["certificate"])

    def test_one_host_attempt(self):
        from horizon.prism import resolve_once

        p = dict(
            self.shared,
            rules=self.shared["rules"]
            + [{"id": "sink", "premises": ["base"], "conclusion": "unused", "cost": 1}],
        )
        seen = []

        def propose(view, cap):
            seen.append(view)
            return ["c", "d", "e"], 6

        result = resolve_once(p, propose, budget=10000, host_work=40, token_cap=9)
        self.assertTrue(verify(p, result["certificate"])["accepted"])
        self.assertEqual((result["host_calls"], result["host_tokens"]), (1, 6))
        self.assertNotIn("sink", seen[0]["rules"])
        self.assertEqual(
            [x[0] for x in result["accounting"]["operators"]],
            ["projection", "host", "P1"],
        )

        def broken(view, cap):
            raise TimeoutError()

        result = resolve_once(p, broken, budget=10000, host_work=40, token_cap=9)
        self.assertTrue(verify(p, result["certificate"])["accepted"])
        self.assertIsNone(result["host_tokens"])
        self.assertIn(["host", "refused", 40], result["accounting"]["operators"])
        result = resolve_once(p, propose, budget=25, host_work=40, token_cap=9)
        self.assertEqual((len(seen), result["host_calls"]), (1, 0))
        self.assertLessEqual(result["work"], 25)

    def test_factor_witness(self):
        p = json.loads(
            (Path(__file__).parents[1] / "examples/prism-partition.json").read_text()
        )["prism"]
        c = self.checked(p)
        self.assertEqual(c["receipt"]["total"], 77)
        for key, value in (
            ("total", 76),
            ("blocks", [15]),
            ("factors", [11, 7]),
            ("blocks", [True, 12]),
            ("links", [[0, 0, 2, 0], [1, 0, 1, 0]]),
        ):
            self.assertFalse(
                verify(p, dict(c, receipt=dict(c["receipt"], **{key: value})))[
                    "accepted"
                ]
            )
        for budget in (0, 50, 115, 180):
            result = research(p, budget=budget)
            ledger = result["accounting"]
            self.assertEqual(
                result["work"],
                ledger["other_work"] + sum(x[2] for x in ledger["operators"]),
            )
            self.assertEqual(sum(ledger["stages"].values()), ledger["other_work"])
            self.assertLessEqual(result["work"], budget)
        for terms in (
            [[[0, 1], [0, 0, 0, 1]]],
            [[[1, 1], [0, 1, 1, 2]]],
            [[[2], [1, 1]]],
        ):
            self.assertIsNone(apex(dict(p, terms=terms))["certificate"])

    def test_partition_publication(self):
        from horizon.atlas import PartitionSeries

        s = PartitionSeries()
        p = {"kind": "factor_product", "n": 4, "terms": [[[0, 1], [0, 1, 1, 1]]]}
        first = s.advance(p)
        self.assertTrue(first["accounting"]["retained"])
        self.assertEqual(len(s.revisions), 1)
        self.assertIsNone(s.advance(dict(p, terms=[]))["certificate"])
        self.assertEqual(len(s.revisions), 1)
        q = dict(p, terms=p["terms"] + [[[1, 3], [0, 1, 1, 1]]])
        second = s.advance(q)
        self.assertTrue(second["accounting"]["retained"])
        self.assertTrue(verify(q, second["certificate"])["accepted"])
        self.assertTrue(verify(p, first["certificate"])["accepted"])
        self.assertEqual(second["certificate"], self.checked(q))
        self.assertEqual(len(s.revisions), 2)

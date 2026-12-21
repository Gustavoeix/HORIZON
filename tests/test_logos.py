import unittest, tempfile, itertools
from frontier.harness import invoke
from logos.morphe import key, term, subst, alpha, read
from logos.aphairesis import generalize, match
from frontier.kriterion import freeze, paired
from frontier.synergia import schedule


class Harness(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def call(self, c="DISCOVER", **d):
        return invoke(c, d, self.root)

    def test_scope(self):
        t = term(["forall", "y", "Z", ["eq", "x", "y"]])
        self.assertEqual(
            alpha(subst(t, "x", "y")),
            alpha(term(["forall", "z", "Z", ["eq", "y", "z"]])),
        )
        with self.assertRaises(KeyError):
            read(
                dict(
                    context=[["exists", "x", "Z", ["eq", "x", 0]]], goal=["eq", "x", 0]
                )
            )

    def test_sorts(self):
        bad = ["eq", "f", "A"]
        with self.assertRaises(ValueError):
            self.call(goal=bad, context=[bad], objects={"f": "F", "A": "Set"})
        with self.assertRaises(ValueError):
            self.call(goal=bad, objects={"f": "Set_X", "A": "Set_Y"})
        self.assertEqual(
            self.call(goal=bad, context=[bad], objects={"f": "Set_X", "A": "Set_X"})[
                "status"
            ],
            "proved",
        )

    def test_generalize(self):
        env = {"x": "Z", "y": "Z", "p": "Bool"}
        pat = generalize(("add", "x", "x"), ("add", "y", "y"), env, {})
        self.assertTrue(match(pat, ("add", 2, 2), env, {}))
        self.assertIsNone(match(pat, ("add", 2, 3), env, {}))
        self.assertIsNone(match(pat, ("add", "p", "p"), env, {}))

    def test_audit(self):
        d = dict(
            objects={"p": "Bool", "q": "Bool"},
            goal=["implies", "p", ["and", "q", "p"]],
            context=[["implies", "p", "q"]],
        )
        a = self.call(full=True, **d)
        self.assertEqual(a["status"], "proved")
        cert = a["attempts"][0]
        self.assertEqual(
            self.call("CERTIFICATION", certificate=cert, **d)["status"], "proved"
        )
        ev = cert["evidence"]
        ev["nodes"][ev["root"]]["refs"] = [ev["root"]]
        self.assertEqual(
            self.call("CERTIFICATION", certificate=cert, **d)["status"], "open"
        )

    def test_finite(self):
        d = dict(
            objects={"a": "Bool", "b": "Bool"},
            goal=["or", "a", "b"],
            operators=["finite"],
        )
        self.assertEqual(self.call(**d)["status"], "refuted")
        d.update(goal=["eq", "a", "a"], budget=1)
        self.assertEqual(self.call(**d)["status"], "suspended")
        self.assertEqual(self.call("RESUME")["status"], "proved")
        self.assertEqual(
            self.call(
                goal=["forall", "x", "T", ["exists", "y", "T", ["eq", "x", "y"]]],
                domains={"T": ["a", "b"]},
            )["status"],
            "proved",
        )

    def test_algebra(self):
        self.assertEqual(
            self.call(
                objects={"x": "Z"},
                context=[["eq", ["mul", "x", "x"], 1]],
                goal=["eq", ["mul", "x", ["mul", "x", "x"]], "x"],
            )["status"],
            "proved",
        )
        r = self.call(
            "DISCOVERY",
            objects={"x": "Z", "y": "Z"},
            maps=[{"x": ["add", "x", 2], "y": ["sub", "y", 2]}],
        )
        self.assertTrue(r["vectors"])
        self.assertTrue(r["extra"])
        self.assertEqual(r["status"], "identity")
        self.assertEqual(
            self.call(samples=[0, 1, 1, 2, 3, 5, 8])["coefficients"], ["1", "1"]
        )

    def test_cache_and_rollback(self):
        d = dict(goal=["eq", 1, 1])
        a = self.call(**d)
        self.assertTrue(self.call(**d)["cache_hit"])
        self.call("BRANCH", name="copy")
        self.call("LEARNING", **d)
        self.assertNotEqual(
            self.call("STATUS")["policy"], self.call("STATUS", mission="copy")["policy"]
        )
        self.assertFalse(self.call(**d)["cache_hit"])
        self.call("ROLLBACK")
        self.assertEqual(self.call("ROLLBACK")["checkpoint"], a["checkpoint"])
        self.assertTrue(self.call(**d)["cache_hit"])
        self.assertFalse(self.call(**d, context=[True])["cache_hit"])

    def test_synthesis(self):
        d = dict(examples=[[0, 0], [1, 1], [2, 4]])
        a = self.call("DISCOVERY", **d)
        self.assertEqual(a["status"], "sample_fit")
        with self.assertRaises(ValueError):
            self.call("PROMOTE", approve=key(a["program"]), holdout=[[3, 8]])
        self.call("PROMOTE", approve=key(a["program"]), holdout=[[3, 9]])
        self.assertEqual(self.call(examples=[[4, 16]])["actions"], ["reuse"])

    def test_controls(self):
        self.assertEqual(self.call("BYPASS")["status"], "bypass")
        with self.assertRaises(PermissionError):
            schedule(None, [1] * 4, 0, 10)
        with self.assertRaises(ValueError):
            freeze([dict(family="a")], ["a"])
        self.assertEqual(paired({1: True}, {1: False})["exact_p"], 1)
        with self.assertRaises(ValueError):
            self.call(goal=["eq", '__import__("os")', 0])
        with self.assertRaises(PermissionError):
            self.call("LEARNING", evaluation=True, goal=True)

    def test_integer(self):
        a = self.call(objects={"x": "Z"}, goal=["le", 0, "x"])
        self.assertEqual(a["status"], "refuted")
        self.assertLess(a["witness"]["x"], 0)
        b = self.call(
            objects={"x": "Z"},
            goal=["le", 0, ["mul", "x", "x"]],
            operators=["induction"],
            induct="x",
        )
        self.assertIn("negative", b)
        self.assertTrue(b["open"])

    def test_congruence(self):
        d = dict(
            objects=dict(x="Point", y="Point", z="Point"),
            signature={"f": ["Point", "Color"]},
            context=[["eq", "x", "y"], ["eq", "y", "z"]],
            goal=["eq", ["f", "x"], ["f", "z"]],
        )
        a = self.call(**d)
        self.assertEqual(a["status"], "proved")
        self.assertIn("congruence", a["actions"])

    def test_graph(self):
        a = self.call(
            graph=dict(vertices=5, edges=[[i, (i + 1) % 5] for i in range(5)])
        )
        self.assertEqual(a["status"], "maximum")
        self.assertEqual(len(a["independent"]), 2)

    def test_library(self):
        d = dict(objects={"x": "Z", "y": "Z"}, goal=["eq", "x", "x"])
        self.call("INDEX", source="local", **d)
        d["goal"] = ["eq", "y", "y"]
        rows = self.call("ANALOGY", **d)
        self.assertTrue(rows[0]["obligations"])

    def test_boolean_properties(self):
        from logos.aporia import search

        for a, b in itertools.product([False, True], repeat=2):
            for op, v in [("and", a and b), ("or", a or b), ("implies", not a or b)]:
                s = read(dict(goal=[op, a, b]))
                self.assertEqual("witness" not in search(s, {}, 1), v)

    def test_ratio(self):
        a = self.call(
            objects={"x": "Z", "y": "Z"},
            maps=[{"x": ["mul", 2, "x"], "y": ["mul", 2, "y"]}],
        )
        self.assertTrue(a["ratios"])
        self.assertTrue(a["open"])

    def test_contradiction(self):
        a = self.call(
            context=["p", ["not", "p"], True],
            goal=False,
            objects={"p": "Bool"},
            operators=["finite"],
        )
        self.assertEqual(len(a["inconsistent"]), 2)

    def test_learning_replay(self):
        self.call("LEARNING", objects={"p": "Bool"}, goal="p")
        r = self.call("REPLAY")
        self.assertTrue(r["consistent"])
        self.assertGreater(r["events"], 1)
        a = self.call("SHOW")
        self.assertEqual(a["result"]["events"][-1]["reward"], 1)

    def test_batch(self):
        a = self.call("BATCH", items=[dict(goal=True), dict(goal=False)])
        self.assertEqual([v["status"] for v in a], ["proved", "refuted"])

    def test_no_free_variable_conflation(self):
        d = dict(
            goal=["forall", "x", "T", ["P", "x"]],
            signature={"P": ["T", "Bool"]},
            objects={"x": "T"},
            context=[["P", "x"]],
        )
        self.assertEqual(self.call(**d)["status"], "open")

    def test_sat(self):
        d = dict(
            objects=dict(p="Bool", q="Bool"),
            context=["p"],
            goal=["and", "p", "q"],
            operators=["sat"],
        )
        self.assertEqual(self.call(**d)["status"], "refuted")
        d["goal"] = "p"
        self.assertEqual(self.call(**d)["status"], "open")

    def test_model_integrity(self):
        from frontier.memory import connect

        with connect(self.root) as db:
            h = db.put(["known"])
            db.db.execute(
                "update blobs set data=(select data from blobs where hash=?) where hash=?",
                (db.put(["other"]), h),
            )
            with self.assertRaises(ValueError):
                db.load(h)

    def test_arithmetic_translation(self):
        from unittest.mock import patch

        with patch("frontier.backends.capabilities", return_value={"lean": None}):
            result = self.call("FORMAL", goal=["eq", ["add", 1, 2], 3])
            self.assertEqual(result["status"], "unavailable")
            self.assertIn("by decide", result["source"])

    def test_uninterpreted_carrier(self):
        req = dict(objects={"x": "T", "y": "T"}, goal=["eq", "x", "y"])
        self.assertEqual(self.call(**req)["status"], "open")
        self.assertEqual(
            self.call(**req, domains={"T": ["i", "j"]})["status"], "refuted"
        )

    def test_abduction(self):
        a = self.call(
            objects=dict(p="Bool", q="Bool"),
            context=[["implies", "p", "q"]],
            goal="q",
            guards=["p", False],
            operators=["repairs"],
        )
        self.assertEqual(a["hypotheses"], [["p"]])
        self.assertEqual(a["status"], "open")

    def test_cursor(self):
        d = dict(
            objects=dict(p="Bool", q="Bool"),
            goal=["not", ["and", "p", "q"]],
            budget=1,
            operators=["finite"],
        )
        self.call(**d)
        for i in (2, 3):
            self.assertEqual(self.call("RESUME")["cursor"], i)
        self.assertEqual(self.call("RESUME")["status"], "refuted")

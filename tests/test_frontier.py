import unittest, tempfile
from frontier.harness import invoke


class Integration(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.call = lambda c="DISCOVER", **d: invoke(c, d, t.name)

    def test_egraph(self):
        d = dict(
            goal=["eq", ["mul", "x", ["add", 1, 2]], ["add", "x", ["mul", "x", 2]]],
            objects={"x": "Z"},
            operators=["egraph"],
        )
        r = self.call(full=True, **d)
        self.assertEqual(r["status"], "proved")
        cert = r["attempts"][0]
        cert["evidence"]["trace"] = []
        self.assertEqual(
            self.call("CERTIFICATION", certificate=cert, **d)["status"], "open"
        )

    def test_exact(self):
        for t in [
            ["eq", ["rat", 1, 2], ["rat", 2, 4]],
            ["eq", ["mod", 5, 3], ["mod", 2, 3]],
            ["member", 1, ["set", 2, 1]],
            ["eq", ["dot", ["vec", 1, 2], ["vec", 1, 2]], 5],
        ]:
            self.assertEqual(self.call(goal=t)["status"], "proved")

    def test_search(self):
        for alg in ("astar", "iddfs", "beam", "mcts", "best"):
            d = dict(
                operators=["search"],
                algorithm=alg,
                objects=dict(p="Bool", q="Bool", r="Bool"),
                goal="r",
                context=[
                    ["or", "p", "q"],
                    ["implies", "p", "r"],
                    ["implies", "q", "r"],
                ],
            )
            self.assertEqual(self.call(**d, budget=1)["status"], "suspended")
            r = self.call("RESUME", budget=512, full=True)
            self.assertEqual(r["status"], "proved", alg)
            self.assertEqual(
                self.call("CERTIFICATION", certificate=r["attempts"][0], **d)["status"],
                "proved",
            )

    def test_compat(self):
        from nous.harness import invoke as old
        from frontier.migration import migrate

        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            r = old("NOUS DISCOVER", dict(goal=True), a)
            self.assertEqual(migrate(a, b), "copied")
            self.assertEqual(migrate(a, b), "existing")
            self.assertEqual(
                invoke("FRONTIER CHECKPOINT", {}, b)["checkpoint"], r["checkpoint"]
            )

    def test_procedures(self):
        fit = self.call(
            "FRONTIER SYNTHESIZE",
            examples=[[-2, 2], [1, 1], [0, 0]],
            templates=[["if", ["lt", "x", 0], "A", "B"]],
        )
        self.assertEqual(fit["status"], "sample_fit")
        with self.assertRaises(ValueError):
            self.call("DISCOVER", examples=[[1, 1]], templates=[["iterate", 1000, "x"]])
        a = self.call("FRONTIER LEARN", objects={"p": "Bool"}, goal="p", full=True)
        self.assertTrue(a["events"][-1]["state_in"])
        self.assertTrue(self.call("FRONTIER REPLAY")["consistent"])
        self.assertTrue(self.call("FRONTIER EVOLVE"))

    def test_modular(self):
        a = self.call(
            "FRONTIER DISCOVER",
            objects=dict(x="Z"),
            context=[["eq", ["mul", 2, "x"], 1]],
            goal=False,
            operators=["modular"],
        )
        self.assertEqual((a["status"], a["modulus"]), ("proved", 2))

    def test_factor(self):
        a = self.call(
            goal=["eq", ["mul", "x", "x"], 1], objects={"x": "Z"}, operators=["factor"]
        )
        self.assertEqual(len(a["factors"]), 2)
        self.assertEqual(a["status"], "open")

    def test_reject_redundant(self):
        self.call("LEARN", goal=["le", 2, 3])
        p = next(a for a in self.call("EVOLVE") if a["plan"] == ["then", "finite"])
        with self.assertRaisesRegex(ValueError, "no work reduction"):
            self.call("EVOLVE", approve=p["id"], holdout=[dict(goal=["le", 3, 5])])

    def test_evolution(self):
        ctx = [["le", i, i + 10] for i in range(9)]
        r = self.call("LEARN", context=ctx, goal=["le", 2, 3])
        p = next(a for a in self.call("EVOLVE") if a["plan"] == ["then", "finite"])
        self.call(
            "EVOLVE", approve=p["id"], holdout=[dict(context=ctx, goal=["le", 3, 5])]
        )
        self.assertEqual(
            self.call(context=ctx, goal=["le", 6, 9])["actions"], ["finite"]
        )
        self.call("ROLLBACK")
        self.call("ROLLBACK")
        self.assertFalse(self.call("STRATEGIES"))

    def test_scipy(self):
        import importlib.util

        if importlib.util.find_spec("scipy") is None:
            self.skipTest("optional")
        a = self.call(
            graph=dict(vertices=3, edges=[[0, 1], [1, 2]]),
            backend="scipy",
            operators=["scipy_graph"],
        )
        self.assertEqual(a["status"], "maximum")

    def test_specialize(self):
        d = dict(
            objects={"a": "T"},
            signature={"P": ["T", "Bool"], "Q": ["T", "Bool"]},
            goal=["Q", "a"],
            context=[["forall", "x", "T", ["implies", ["P", "x"], ["Q", "x"]]]],
        )
        self.assertEqual(self.call(operators=["specialize"], **d)["status"], "open")
        d["context"].append(["P", "a"])
        self.assertEqual(self.call(**d)["status"], "proved")

    def test_safety(self):
        from frontier.kosmos import references

        with self.assertRaises(PermissionError):
            references(None, "A000001")
        self.assertEqual(
            self.call("REASON", goal=["eq", 1, 1], ablate=["external", "adaptive"])[
                "status"
            ],
            "proved",
        )
        with self.assertRaises(ValueError):
            self.call(strategy=["python", "eval"], goal=True)

    def test_rewrite_scope_and_guards(self):
        d = dict(
            operators=["egraph"],
            objects={"p": "Bool", "x": "Z", "y": "Z"},
            goal=["eq", "x", "y"],
            context=[["implies", "p", ["eq", "x", "y"]]],
        )
        self.assertEqual(self.call(**d)["status"], "open")
        d["context"].append("p")
        self.assertEqual(self.call(**d)["status"], "proved")
        with self.assertRaises(ValueError):
            self.call(goal=True, signature={"if": ["Bool"]})

    def test_guide(self):
        d = dict(
            mission="example",
            objects={"p": "Bool", "q": "Bool"},
            context=["p", ["implies", "p", "q"]],
            goal="q",
        )
        r = self.call("FRONTIER SEARCH", **d, algorithm="astar", full=True)
        self.assertEqual(
            self.call("FRONTIER VERIFY", **d, certificate=r["attempts"][-1])["status"],
            "proved",
        )
        self.assertEqual(
            self.call(
                "FRONTIER DISCOVER",
                objects={"x": "Z"},
                goal=False,
                context=[["eq", ["mul", 2, "x"], 1]],
                operators=["modular"],
            )["status"],
            "proved",
        )

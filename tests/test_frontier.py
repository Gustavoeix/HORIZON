import unittest, tempfile
from nous.harness import invoke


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

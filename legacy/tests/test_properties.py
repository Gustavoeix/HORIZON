import itertools
import random
import unittest

from nous.core import Memory, cycle
from nous.logic import DOMAINS, signature, verify
from nous.normal import normalize, reconstruct


class Properties(unittest.TestCase):
    def test_random_terms(self):
        rng = random.Random(121)

        def tree(n):
            if n == 1:
                return rng.choice(("a", "b", "c", "e"))
            k = rng.randrange(1, n)
            return tree(k), tree(n - k)

        for d in DOMAINS:
            for i in range(100):
                x = tree(rng.randrange(1, 12))
                y, tr = normalize(x, d)
                self.assertEqual(signature(x, d), signature(y, d))
                self.assertTrue(verify(dict(domain=d, lhs=x, rhs=y), (tr, [])))
                self.assertEqual(normalize(y, d)[1], [])

    def test_permutations(self):
        for xs in itertools.permutations("abcd"):
            a, b, c, d = xs
            p = dict(
                domain="product", lhs=[[a, b], [c, d]], rhs=["a", ["b", ["c", "d"]]]
            )
            self.assertTrue(verify(p, reconstruct(p)))

    def test_frozen(self):
        m = Memory(":memory:")
        self.addCleanup(m.db.close)
        p = dict(domain="max", lhs=[["x", "x"], "e"], rhs="x", family="test")
        cycle(m, p, train=False)
        self.assertFalse(m.counts())

    def test_rollback_invalid(self):
        with self.assertRaises(ValueError):
            verify(
                dict(domain="sum", lhs=["e", "a"], rhs="a"), [[["left", [False]]], []]
            )

    def test_horn(self):
        from nous.horn import check, schema, solve

        m = Memory(":memory:")
        self.addCleanup(m.db.close)
        p = dict(
            facts=[["lt", "a", "b"], ["lt", "b", "c"], ["lt", "c", "d"]],
            goal=["lt", "a", "d"],
            rules={
                "trans": {
                    "if": [["lt", "?x", "?y"], ["lt", "?y", "?z"]],
                    "then": ["lt", "?x", "?z"],
                }
            },
        )
        r = solve(m, p, train=True)
        self.assertTrue(check(p, r["proof"]))
        self.assertEqual(len(r["proof"]), 2)
        r["proof"][-1]["parents"] = []
        self.assertFalse(check(p, r["proof"]))
        self.assertEqual(
            schema([["p", "?a"]], ["q", "?a"]), schema([["r", "?b"]], ["s", "?b"])
        )

    def test_generalization(self):
        from nous.logic import compile_pattern

        op = compile_pattern(
            (("e", ("x", "x")), "e"), [("right", ()), ("left", ())], "sum"
        )
        self.assertEqual(op["pattern"], (("e", "?0"), "e"))
        from nous.abstraction import infer

        self.assertEqual(
            infer([("idem", ()), ("left", ())], "max")[0], (("e", "?0"), ("e", "?0"))
        )
        with self.assertRaises(ValueError):
            infer(
                [
                    ("left", ()),
                    ("left", (0,)),
                    ("idem", ()),
                    ("left", (0,)),
                    ("left", (0, 0)),
                    ("left", (0, 0, 0)),
                ],
                "words",
            )

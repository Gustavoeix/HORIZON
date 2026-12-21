import unittest, tempfile
from frontier.harness import invoke
from logos.episteme import generalize, tree, subgroup
from logos.collision_check import verify


class Tests(unittest.TestCase):
    def test_contract(self):
        t = generalize(tree([0, 1, 0]), tree([1, 2, 1]))
        self.assertEqual(t[2], t[4])
        with self.assertRaises(ValueError):
            generalize(tree([]), ["shift", 1])
        self.assertFalse(subgroup([(4, 0), (6, 0)])((1, 0)))
        self.assertFalse(subgroup([(2, 0), (0, 2)])((1, 1)))
        self.assertFalse(verify([6], {}))
        with self.assertRaises(ValueError):
            verify([5], {})

    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as root:

            def call(c, **d):
                return invoke(c, d, root)

            v = call("LIBRARY")["version"]
            x = call("THEORY", lengths=[6], steps=1)
            self.assertEqual(x["status"], "open")
            with self.assertRaises(ValueError):
                call("ADMIT THEORY", checkpoint=x["checkpoint"])
            y = call("THEORY", lengths=[6], full=True)
            self.assertEqual(y["status"], "verified")
            self.assertEqual(y["run"]["parent"], x["checkpoint"])
            proof = y["run"]["proof"]
            self.assertFalse(verify([4], proof))
            proof.pop(next(iter(proof)))
            self.assertFalse(verify([6], proof))
            call("ADMIT THEORY", checkpoint=y["checkpoint"])
            self.assertTrue(call("LIBRARY")["programs"])
            call("RESTORE THEORY", version=v)
            self.assertFalse(call("LIBRARY")["programs"])

    def test_methods(self):
        x = invoke(
            "DRC",
            dict(
                neighbors=[[0, 1], [0, 2], [0, 1, 2]],
                right=3,
                arity=2,
                minimum=2,
                draws=2,
            ),
        )
        self.assertGreaterEqual(len(x["left"]), x["lower"])
        self.assertEqual(
            invoke(
                "GRID", dict(axes=[[1, 3], [0, 1]], terms=[[2, [1, 1]], [-1, [0, 0]]])
            )["coefficient"],
            2,
        )

    def test_specialization(self):
        import json
        from frontier.praxis import ROOT

        cert = json.loads((ROOT / "knowledge/translation40.json").read_text())[
            "certificate"
        ]
        self.assertTrue(invoke("CHECK THEORY", cert)["valid"])
        self.assertIn(
            len(
                invoke("ACTION", dict(cert, permutations=[[1, 0, 3, 2], [2, 3, 0, 1]]))[
                    "cycle"
                ]
            ),
            [4, 8, 16],
        )
        with self.assertRaises(ValueError):
            invoke("ACTION", dict(cert, permutations=[[1, 0, 3, 2], [0, 1, 2, 3]]))
        self.assertEqual(invoke("U2", {"values": [1, 0, 1, 0]})["energy"], 8)
        cert["proof"][next(iter(cert["proof"]))] = [0, 0, 0, 0]
        self.assertFalse(invoke("CHECK THEORY", cert)["valid"])

    def test_frozen(self):
        with tempfile.TemporaryDirectory() as root:
            c = invoke("THEORY", dict(lengths=[6], evaluation=True), root)
            with self.assertRaises(PermissionError):
                invoke("ADMIT THEORY", dict(checkpoint=c["checkpoint"]), root)
            x = invoke("THEORY", dict(lengths=[4]), root)
            self.assertEqual(x, invoke("THEORY", dict(lengths=[4]), root))

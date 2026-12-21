import tempfile
import unittest

from nous.harness import invoke


class DiscoveryRegression(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name

    def discover(self, **request):
        return invoke("NOUS DISCOVER", request, self.root)

    def test_conflicting_premise_remains_open(self):
        goal = ["subset", "f", "A"]
        result = self.discover(goal=goal, context=[["injective", "f"], goal])
        self.assertEqual(result["status"], "open")
        self.assertEqual(result["derivation"]["open_nodes"], [0])
        self.assertIn(["f", "Function", "Set"],
                      result["derivation"]["nodes"][0]["obstacle"])
        self.assertEqual(self.discover(goal=goal, context=[goal])["status"], "given")

    def test_policy_evolution_and_rollback(self):
        goal = ["subset", ["image", "f", "A"], ["image", "f", "B"]]
        request = dict(goal=goal, context=[["subset", "A", "B"]])
        self.discover(**request)
        request["adapt"] = False
        before = self.discover(**request)
        self.assertTrue(self.discover(**request)["cache_hit"])
        options = dict(policy="discovery")
        invoke("NOUS EVOLVE", options, self.root)
        after = self.discover(**request)
        self.assertFalse(after["cache_hit"])
        self.assertNotEqual(before["id"], after["id"])
        self.assertTrue(self.discover(**request)["cache_hit"])
        invoke("NOUS EVOLVE", dict(options, rollback=True), self.root)
        self.assertEqual(self.discover(**request)["id"], before["id"])

    def test_online_update_invalidates_old_plan(self):
        request = dict(goal=["subset", ["image", "f", "A"], ["image", "f", "B"]],
                       context=[["subset", "A", "B"]])
        self.discover(**request)
        self.assertFalse(self.discover(**request)["cache_hit"])

import copy
import unittest
from tempfile import TemporaryDirectory

from frontier.harness import invoke


class UpgradeCommands(unittest.TestCase):
    def test_synthesis_and_replay(self):
        with TemporaryDirectory() as root:
            spec = dict(initial=[0], forcing=[0, 0, 1])
            request = dict(difference_spec=spec)
            result = invoke("FRONTIER SYNTHESIZE", request, root)
            self.assertEqual(result["status"], "proved")
            cert = result["certificate"]
            self.assertEqual(invoke("FRONTIER VERIFY", dict(request, certificate=cert), root)["status"], "proved")
            cert = copy.deepcopy(cert)
            cert["procedure"]["coefficients"][0] += 1
            self.assertEqual(invoke("FRONTIER VERIFY", dict(request, certificate=cert), root)["status"], "rejected")
            self.assertEqual(invoke("FRONTIER SYNTHESIZE", dict(request, budget=1), root)["status"], "open")
            self.assertEqual(invoke("FRONTIER SYNTHESIZE", dict(request, ablate=["synthesis"]), root)["status"], "open")

    def test_transfer_and_replay(self):
        from tests.test_structural_transfer import problem
        with TemporaryDirectory() as root:
            case = problem()
            r = invoke("FRONTIER TRANSFER", case, root)
            self.assertEqual(r["status"], "proved")
            self.assertEqual(invoke("FRONTIER TRANSFER", dict(case, certificate=r["certificate"]), root)["status"], "proved")
            self.assertEqual(invoke("FRONTIER TRANSFER", dict(case, ablate=["abstraction"]), root)["status"], "open")
            with self.assertRaises(ValueError):
                invoke("FRONTIER TRANSFER", dict(case, goal=False), root)


if __name__ == "__main__":
    unittest.main()

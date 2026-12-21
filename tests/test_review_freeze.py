"""Scientific invariants for the public command adapter. No host inference."""
from tempfile import TemporaryDirectory
from unittest import TestCase
from frontier.harness import invoke


class CampaignIsolation(TestCase):
    case = dict(mission="frozen-review", objects={"p": "Bool", "q": "Bool"},
                context=["p", "q"], goal=["and", "p", "q"],
                operators=["search"], budget=1, full=True)

    def test_resuming_train_checkpoint_cannot_train_in_evaluation(self):
        with TemporaryDirectory() as root:
            first = invoke("LEARN", self.case, root)
            self.assertEqual(first["status"], "suspended")
            self.assertTrue(first["cursor"])
            mission = dict(mission=self.case["mission"])
            before = invoke("STATUS", mission, root)
            with self.assertRaises(PermissionError):
                invoke("RESUME", dict(mission, evaluation=True, budget=16), root)
            self.assertEqual(before, invoke("STATUS", mission, root))

    def test_batch_cannot_drop_parent_evaluation_setting(self):
        with TemporaryDirectory() as root:
            with self.assertRaises(PermissionError):
                invoke("BATCH", dict(evaluation=True, items=[
                    dict(self.case, mode="LEARNING", evaluation=False)
                ]), root)

    def test_clean_evaluation_resume_does_not_train(self):
        with TemporaryDirectory() as root:
            case = dict(self.case, evaluation=True)
            first = invoke("SEARCH", case, root)
            self.assertEqual(first["status"], "suspended")
            mission = dict(mission=case["mission"])
            before = invoke("STATUS", mission, root)["policy"]
            last = invoke("RESUME", dict(mission, evaluation=True, budget=16, full=True), root)
            self.assertEqual(last["status"], "proved")
            self.assertEqual(before, invoke("STATUS", mission, root)["policy"])
            cert = last["attempts"][-1]
            audit = invoke("VERIFY", dict(case, budget=16, certificate=cert), root)
            self.assertEqual(audit["status"], "proved")

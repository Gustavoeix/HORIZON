import unittest
from fractions import Fraction
from tempfile import TemporaryDirectory
from pathlib import Path

from harness.runtime import execute
from harness.store import sha


class StrategyTests(unittest.TestCase):
    target = {"statement": "For every prime p, 4/p is a sum of three positive unit fractions."}

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "mission.db")
        self.runop("init", target=self.target)

    def runop(self, op, **args):
        return execute(self.db, "main", op, args)

    def gap(self):
        self.runop("strategy-gap", id="seed", obligation="Find a direct seed for every hard prime.",
                   closure_test="Provide an exhaustive constructive argument.")

    def route(self, id, family=None):
        self.runop("strategy-route", id=id, gap="seed", family=family or id,
                   mechanism=id, falsifier="Prove a miss in the frozen domain.")

    def evidence(self, id, claim, *, effect=None, route="norm"):
        scope = dict(target=sha(self.target), gap="seed", route=route, effect=effect) if effect else "local"
        self.runop("record", id=id, claim=claim, status="audited",
                   kind="strategy-audit" if effect else "example",
                   scope=scope, proof="fixture", review="fixture, not a real-wide proof")

    def attempt(self, id, product, evidence=None, **args):
        return self.runop("strategy-trial", **(dict(id=id, route="norm", result=product,
                          summary="Test fixture", expected_head=self.runop("status")["head"]["id"],
                          evidence=evidence) | args))

    def recommend(self, rid="norm"):
        return self.runop("strategy-next", gap="seed", route=rid)

    def test_original_router_unchanged(self):
        before = self.runop("next")
        self.gap()
        self.route("norm")
        self.assertEqual(before, self.runop("next"))
        self.assertEqual(self.runop("status")["status"], "active")

    def test_exact_cp218_cases_switch_but_never_close(self):
        self.gap()
        self.route("norm")
        self.route("other")
        p = 101161
        for i, triple in enumerate([(25296, 111681744, 29428139544), (25300, 93068120, 222554200)]):
            self.assertEqual(sum(Fraction(1, x) for x in triple), Fraction(4, p))
            self.evidence(f"w{i}", {"p": p, "xs": triple})
            self.attempt(f"trial{i}", "local", f"w{i}")
        out = self.recommend()
        self.assertEqual((out["action"], out["route"]), ("switch", "other"))
        self.assertFalse(out["closes_target"])
        self.assertEqual(self.runop("status")["status"], "active")
        self.assertGreater(self.runop("verify"), 1)

    def test_bounded_with_no_alternative_and_no_duplicate_credit(self):
        self.gap()
        self.route("norm")
        self.evidence("one", "Case p = 101161")
        self.attempt("t1", "local", "one")
        self.evidence("duplicate", "CASE p=101161.")
        with self.assertRaisesRegex(ValueError, "already counted"):
            self.attempt("dup", "local", "duplicate")
        with self.assertRaisesRegex(ValueError, "reuse"):
            self.route("changedPrompt", "norm")
        self.evidence("two", "Second scoped example")
        self.attempt("t2", "local", "two")
        self.assertEqual(self.recommend()["action"], "hold")
        self.assertEqual(self.recommend()["states"]["norm"]["attempts"], 2)

    def test_gap_advance_requires_audited_exact_scope_and_reopens_after_review(self):
        self.gap()
        self.route("norm")
        self.route("other")
        self.evidence("case", "A local example")
        with self.assertRaisesRegex(ValueError, "wrongly scoped"):
            self.attempt("bad", "gap_advance", "case")
        self.attempt("one", "local", "case")
        self.evidence("unequal", "A second example")
        self.attempt("two", "local", "unequal")
        self.assertEqual(self.recommend()["action"], "switch")
        self.evidence("matched", "An independently reviewed fixture advances the exact gap", effect="gap_advance")
        self.attempt("three", "gap_advance", "matched")
        self.assertEqual(self.recommend()["states"]["norm"]["state"], "advance")
        self.runop("invalidate", id="matched", reason="Fixture made stale")
        self.assertEqual(self.recommend()["action"], "switch")
        self.assertFalse(self.recommend()["closes_target"])

    def test_budget_pending_stale_and_branch_order(self):
        self.gap()
        self.route("norm")
        self.route("other")
        stale = self.runop("status")["head"]["id"]
        self.attempt("pending", "review_needed")
        self.assertEqual(self.recommend()["action"], "review")
        with self.assertRaisesRegex(ValueError, "stale attempt"):
            self.attempt("late", "budget_exhausted", expected_head=stale)
        self.attempt("stop", "budget_exhausted")
        out = self.recommend()
        self.assertEqual(out["states"]["norm"]["state"], "budget_stop")
        self.assertEqual(out["states"]["norm"]["nonadvancing"], 0)
        self.assertEqual(out["route"], "other")
        execute(self.db, "copy", "branch", {"from": "main"})
        execute(self.db, "copy", "resume")
        self.assertEqual(execute(self.db, "copy", "strategy-next", {"gap": "seed", "route": "norm"}), out)

    def test_scoped_refutation_does_not_terminate_other_route(self):
        self.gap()
        self.route("norm")
        self.route("other")
        self.evidence("ref", "One restricted method is impossible", effect="route_refuted")
        self.attempt("r1", "route_refuted", "ref")
        out = self.recommend()
        self.assertEqual((out["action"], out["route"]), ("switch", "other"))
        self.assertFalse(out["closes_target"])
        with self.assertRaisesRegex(ValueError, "route refuted"):
            self.attempt("repeat", "review_needed")

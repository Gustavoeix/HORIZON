from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from harness import engines
from harness.outline import solve
from harness.runtime import execute
from harness.store import sha

from proofsearch import run, verify


class OutlineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "outline.db")
        self.target = {"statement": "Test target. Original proposition not certified by outline."}
        self.do("init", target=self.target)
        self.defs = dict(x2="x²≤4", y2="y²≤9", z2="z²≤9", xb="|x|≤2", yb="|y|≤3",
                         zb="|z|≤3", eqx="x=2", xy="|xy|≤6")

    def do(self, op, **data):
        return execute(self.path, "main", op, data)

    def rule(self, key, premises, conclusion=None, *, cases=None, scope="real variables", status="audited"):
        claim = dict(premises=premises)
        claim["cases" if cases else "conclusion"] = cases if cases else conclusion
        lock = sha(dict(target=sha(self.target), scope=scope, symbols=self.defs))
        self.do("record", id=key, kind="outline-rule", claim=claim, scope={"outline": lock},
                status=status, proof="Reviewed fixture implication", review="Fixture only")

    def outline(self, ass, goal, keys, scope="real variables", defs=None):
        request = dict(scope=scope, symbols=self.defs if defs is None else defs,
                       assumptions=ass, goal=goal, reviews=keys)
        return solve(self.do("outline-input", **request), run, verify)

    def test_and_join_and_independent_certificate_replay(self):
        self.rule("product", ["xb", "yb"], "xy")
        self.rule("boundx", ["x2"], "xb")
        self.rule("boundy", ["y2"], "yb")
        out = self.outline(["x2", "y2"], "xy", ["product", "boundx", "boundy"])
        self.assertEqual(out["status"], "checked_outline")
        self.assertEqual(set(out["review_support"]), {"product", "boundx", "boundy"})
        self.assertTrue(verify(out["encoded_problem"], out["encoded_certificate"])["valid"])
        self.assertFalse(out["proved_original"])
        self.assertEqual(self.do("status")["status"], "active")

    def test_wrong_variable_cycle_and_unreviewed_lead_leave_gap(self):
        self.rule("product", ["xb", "yb"], "xy")
        self.rule("boundx", ["x2"], "xb")
        self.rule("boundz", ["z2"], "zb")
        self.rule("cycle", ["xy", "eqx"], "yb")
        self.rule("unchecked", [], "yb", status="unverified")
        out = self.outline(["x2", "z2", "eqx"], "xy", ["unchecked", "product", "cycle", "boundx", "boundz"])
        self.assertEqual(out["status"], "open")
        self.assertEqual(out["blockers"], [{"review":"product","needs":["yb"]}])
        self.assertEqual(out["excluded_reviews"], ["unchecked"])
        self.assertGreater(abs(2 * 4), 6)

    def test_case_exhaustiveness_and_no_cross_branch_leakage(self):
        self.defs = dict(integer="n integer", even="n even", odd="n odd", bad="n positive", goal="n(n+1) even")
        self.rule("cover", ["integer"], cases=["even", "odd"])
        self.rule("evenproof", ["even"], "goal")
        out = self.outline(["integer"], "goal", ["cover", "evenproof"])
        self.assertEqual(out["attempted_splits"], [{"review":"cover","open_cases":["odd"]}])
        self.rule("wrong", ["even", "odd"], "goal")
        self.assertEqual(self.outline(["integer"], "goal", ["cover", "evenproof", "wrong"])["status"], "open")
        self.rule("oddproof", ["odd"], "goal")
        out = self.outline(["integer"], "goal", ["cover", "evenproof", "oddproof"])
        self.assertEqual(out["status"], "checked_outline")
        self.assertEqual(out["case_split"]["cases"], ["even", "odd"])
        absent = self.outline([], "goal", ["cover", "evenproof", "oddproof"])
        self.assertEqual(absent["attempted_splits"][0]["missing_exhaustiveness_premises"], ["integer"])

    def test_scope_changes_and_invalidation(self):
        self.rule("bound", ["x2"], "xb")
        self.assertEqual(self.outline(["x2"], "xb", ["bound"], scope="integers only")["excluded_reviews"], ["bound"])
        self.assertEqual(self.outline(["x2"], "xb", ["bound"], defs=dict(self.defs, xb="|z|≤2"))["status"], "open")
        self.do("pause")
        self.assertEqual(self.outline(["x2"], "xb", ["bound"])["status"], "checked_outline")
        self.do("resume")
        self.do("invalidate", id="bound", reason="Revoked fixture")
        self.assertEqual(self.outline(["x2"], "xb", ["bound"])["status"], "open")

    def test_retracted_path_leaves_alternate(self):
        self.defs = dict(ab="12=4·3", bc="60=12·5", ad="20=4·5", dc="60=20·3", ac="60=4·15")
        self.rule("left", ["ab", "bc"], "ac")
        self.rule("right", ["ad", "dc"], "ac")
        ass = ["ab", "bc", "ad", "dc"]
        self.do("invalidate", id="left", reason="withdraw first route")
        out = self.outline(ass, "ac", ["left", "right"])
        self.assertEqual(out["status"], "checked_outline")
        self.assertEqual(set(out["review_support"]), {"right"})
        self.do("invalidate", id="right", reason="withdraw second route")
        self.assertEqual(self.outline(ass, "ac", ["left", "right"])["status"], "open")

    def test_erdos_local_certificate_never_generalizes(self):
        p, D, A, B, C, E = 1609, 14, 1, 29, 2, 15
        x, y, z = D*A*B, p*D*C*A, p*D*C*B
        self.assertEqual(4*x, p+E)
        self.assertEqual(A+B, C*E)
        self.assertEqual(sum(Fraction(1,t) for t in (x,y,z)), Fraction(4,p))
        self.assertEqual((x,y,z), (406,45052,1306508))
        self.assertEqual((p+1)//7 + 1, 231)
        self.assertEqual(((p+1)//7 + 1)//7, 33)
        self.defs = dict(den="4DAB=p+E at p=1609 and supplied coordinates",
                         split="A+B=CE at same coordinates", local="A witness exists at 1609",
                         allp="A witness exists at every prime")
        self.rule("exact", ["den", "split"], "local")
        local = self.outline(["den", "split"], "local", ["exact"])
        self.assertEqual(local["status"], "checked_outline")
        broad = self.outline(["den", "split"], "allp", ["exact"])
        self.assertEqual(broad["status"], "open")
        self.assertFalse(broad["closes_target"])

import json
import unittest
from copy import deepcopy
from pathlib import Path
from itertools import product
from unittest.mock import patch

from benchmarks.concepts import hidden
from benchmarks.selector_family import check
from frontier.forge import engine
from frontier.forge.concepts import by_types, replay_rectangles
from frontier.forge.logic import Fuel,Reader,holds
from horizon.harness import invoke
from horizon.prism.semantic import translate


def example(name):
    return json.loads((Path(__file__).parents[1]/"examples"/(name+".json")).read_text())


class Invention(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = hidden()
        cls.r = invoke("HORIZON PRISM DISCOVER",dict(target=cls.p))

    def test_quotient(self):
        self.assertTrue(engine.verify(self.p,self.r["certificate"])["accepted"])
        self.assertEqual(sorted(self.r["replay"]["factor_orders"]),[5,7])
        self.assertEqual(self.r["replay"]["method"],"rectangles")
        a,b = self.r["concepts"]["coordinates"]
        self.assertEqual(len(set(zip(a,b))),35)
        bad = deepcopy(self.r["certificate"])
        bad["receipt"]["coordinates"][0][:] = [0]*35
        self.assertFalse(engine.verify(self.p,bad)["accepted"])
        bad = deepcopy(self.r["certificate"])
        bad["receipt"]["selector"] = [["x"]]
        self.assertFalse(engine.verify(self.p,bad)["accepted"])

    def test_reuse_without_labels(self):
        code = self.r["concepts"]["selector"]
        for u,v,seed in [(5,7,987),(5,3,100)]:
            q = hidden(u,v,seed) | {"selector":code}
            out = engine.research(q,budget=100000)
            self.assertEqual(out["status"],"verified")
            self.assertEqual(sorted(out["replay"]["factor_orders"]),sorted([u,v]))
        q = hidden(5,11,88) | {"selector":code}
        self.assertEqual(engine.research(q,budget=100000)["status"],"open")

    def test_selector_theorem(self):
        general = self.r["generalization"]
        c = deepcopy(general["certificate"])
        self.assertTrue(engine.verify(general["problem"],c)["accepted"])
        self.assertEqual(c["receipt"]["polynomial"],[0,1,-1,1])
        c["receipt"]["shift"][0] += 1
        self.assertFalse(engine.verify(general["problem"],c)["accepted"])
        self.assertEqual(check(2,3,5),14400)

    def test_unequal_partial_kernels(self):
        out = engine.research(hidden(5,9),budget=500000)
        self.assertEqual(sorted(out["replay"]["factor_orders"]),[5,9])

    def test_three_semantics(self):
        def structure(n,table):
            return {"order":n,"symbols":{"R":{"kind":"predicate","arity":2,"table":table}}}
        for bits in product((0,1),repeat=4):
            a = structure(2,list(bits))
            b = structure(2,[1,0,1,1])
            whole = structure(4,[bits[2*(i//2)+j//2]*b["symbols"]["R"]["table"][2*(i%2)+j%2]
                                 for i,j in product(range(4),repeat=2)])
            for text in ("forall x. exists y. !R(x,y) & x!=y",
                         "exists x. forall y. R(y,x) | R(x,y)",
                         "(forall x. R(x,x)) -> (exists x. !R(x,x))",
                         "forall x. (exists y. R(x,y)) -> !(forall z. z=x)",
                         "!(exists x. forall y. R(x,y) -> x=y)"):
                form = Reader().read(text)
                expected = holds(form,whole,Fuel(10000))
                self.assertEqual(by_types(form,[a,b],Fuel(10000))[0],expected)
                self.assertEqual(replay_rectangles(form,[a,b],Fuel(10000)),expected)

    def test_prime_and_budget(self):
        p = dict(kind="structure_sentence",structure=dict(order=3,symbols={}),
                 sentence="exists x. forall y. x=y")
        self.assertEqual(engine.research(p,budget=100)["status"],"refuted")
        self.assertEqual(engine.research(self.p,budget=1)["status"],"open")


class FirstOrder(unittest.TestCase):
    def test_origins_and_order(self):
        q = example("prism-quantifiers")
        r = invoke("PRISM TRANSLATE",q)
        for line in r["statements"]:
            self.assertEqual(line["source"],q["text"][line["start"]:line["end"]])
        self.assertEqual(engine.research(r["problem"],budget=10000)["status"],"refuted")
        self.assertEqual(translate("Teorema: f é uma função qualquer.")["status"],"needs_review")
        self.assertIsNone(translate("A new context.\nTheorem: f is an involution.")["problem"])
        self.assertIsNone(translate("Theorem: forall x. R(y,x)")["problem"])
        self.assertIsNone(translate("Theorem: f(x) = x")["problem"])

    def test_recursive_cuts(self):
        r = invoke("PRISM DISCOVER",example("prism-text"))
        target = r["translation"]["problem"]
        self.assertEqual(engine.research(target,budget=1000000)["status"],"open")
        self.assertEqual(r["status"],"verified")
        self.assertEqual(r["replay"]["lemmas"],2)
        self.assertTrue(invoke("HORIZON VERIFY",dict(prism=target,certificate=r["certificate"]))["accepted"])
        bad = deepcopy(r["certificate"])
        bad["receipt"]["steps"][0]["inputs"] = [1]
        self.assertFalse(engine.verify(target,bad)["accepted"])

    def test_activated_obstacles(self):
        q = example("atlas-gaps")
        with patch("horizon.lens.urlopen") as fetch:
            r = invoke("HORIZON ATLAS ACTIVATE",q)
            fetch.assert_not_called()
        study = r["literature"]["bridges"]
        self.assertEqual(r["target_status"],"proved")
        self.assertEqual([x["via_reference"] for x in study["reading"]],[False,True])
        self.assertEqual(study["unread"],["unrelated"])
        self.assertTrue(engine.verify(q["target"],study["certificate"])["accepted"])

    def test_false_source_cannot_prove_goal(self):
        q = example("atlas-gaps")
        q["target"]["axioms"] = []
        out = invoke("ATLAS ACTIVATE",q)
        self.assertEqual(out["target_status"],"refuted")
        self.assertFalse(out["literature"]["bridges"]["reading"])

    def test_countermodels_and_skolemization(self):
        for axioms,goal,expected in [
            ([],"forall x. exists y. x=y","verified"),
            ([],"exists y. forall x. x=y","refuted"),
            (["forall x. exists y. R(x,y)"],"exists y. forall x. R(x,y)","refuted"),
            (["forall x. exists y. R(x,y)","forall x,y. R(x,y) -> R(y,x)"],
             "forall x. exists y. R(y,x)","verified"),
            (["forall x. f(f(x))=x"],"forall x,y. f(x)=f(y) -> x=y","verified"),
            (["forall x. R(x)","exists x. !R(x)"],"forall y. y=y","open"),
            (["forall x. g(c(),x)=x"],"exists z. forall x. g(z,x)=x","verified")]:
            p = dict(kind="first_order_consequence",axioms=axioms,goal=goal)
            r = engine.research(p,budget=100000)
            self.assertEqual(r["status"],expected,(goal,r))
            if r["certificate"]:
                self.assertTrue(engine.verify(p,r["certificate"])["accepted"])
                bad = deepcopy(r["certificate"])
                if expected=="verified":
                    bad["receipt"]["trace"].pop()
                else:
                    bad["receipt"]["countermodel"]["order"] = 1
                self.assertFalse(engine.verify(p,bad)["accepted"])

    def test_bad_line_true_conclusion(self):
        out = invoke("PRISM DISCOVER",example("prism-audit"))
        self.assertEqual(out["status"],"verified")
        self.assertEqual([r["status"] for r in out["line_audit"]],["refuted","verified"])
        self.assertEqual(len(out["line_audit"][1]["problem"]["axioms"]),1)
        self.assertIsNone(translate("Theorem: f is injective.\nAssumption: f is injective.")["problem"])

    def test_public_lookup_depends_on_unresolved_obligation(self):
        from io import BytesIO
        public = {"seeds":["10.1234/public"],"depth":1}
        q = example("atlas-gaps") | dict(bibliography=public)
        with patch("horizon.lens.urlopen") as request:
            solved = invoke("ATLAS ACTIVATE",q)
            self.assertIn("skipped",solved["bibliography"])
            request.assert_not_called()
            # The quantified goal is beyond direct depth and no cuts are allowed.
            q["lemma_limit"] = 0
            q["target"]["goal"] = "forall privateName. exists y. f(y)=privateName"
            request.return_value = BytesIO(b'{"message":{"DOI":"10.1234/public","title":["A paper"]}}')
            out = invoke("ATLAS ACTIVATE",q)
            self.assertEqual(out["bibliography"]["lookups"],1)
            self.assertNotIn("privateName",str(request.call_args_list))
            self.assertIn("privateName",out["bibliography"]["blocked"][0])

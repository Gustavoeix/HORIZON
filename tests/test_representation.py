import json
from pathlib import Path
from unittest import TestCase
from frontier.forge import engine
from horizon.prism.discover import discover
from horizon.prism.semantic import translate


class Representation(TestCase):
    def test_second_order(self):
        path = Path(__file__).resolve().parents[1] / "examples/prism-expansion.json"
        p = json.loads(path.read_text())["target"]
        c = discover(p)["certificate"]
        self.assertTrue(engine.verify(p,c)["accepted"])
        c["receipt"]["witness"]["h"]["table"][0] = 0
        self.assertFalse(engine.verify(p,c)["accepted"])
        self.assertIsNone(discover(p,budget=2)["certificate"])

    def test_context(self):
        symbols = dict(P=dict(kind="predicate",arity=1,table=[1,0,0,0,0,0,0]),
                       f=dict(kind="function",arity=1,table=[0,0,1,2,2,2,2]))
        p = dict(kind="structure_sentence",structure=dict(order=7,symbols=symbols),
                 sentence="forall x. P(f(f(f(x))))")
        c = discover(p)["certificate"]
        self.assertEqual(c["receipt"]["classes"],[0,1,2,3,3,3,3])
        self.assertTrue(engine.verify(p,c)["accepted"])
        c["receipt"]["classes"][2] = 1
        self.assertFalse(engine.verify(p,c)["accepted"])

    def test_depth(self):
        p = dict(kind="first_order_consequence",axioms=["forall x. f(f(f(f(f(f(x))))))=x"],
                 goal="forall x. exists y. f(y)=x")
        self.assertEqual(discover(p,limit=0)["status"],"open")
        result = discover(dict(p,max_depth=8),limit=0)
        self.assertTrue(result["replay"]["accepted"])
        self.assertEqual(result["certificate"]["receipt"]["depth"],5)

    def test_numbered(self):
        report = translate(r"Theorem 2.4. $\forall x, P(x) \to P(x)$.")
        self.assertTrue(report["problem"])

    def test_orbit_integrity(self):
        from benchmarks.orbits import case
        p = case(23)
        result = discover(p)
        c = result["certificate"]
        self.assertTrue(engine.verify(p,c)["accepted"])
        perm = c["receipt"]["automorphism"]
        perm[0],perm[1] = perm[1],perm[0]
        self.assertFalse(engine.verify(p,c)["accepted"])
        p["structure"]["symbols"]["g"]["table"][0] = 0
        self.assertEqual(discover(p)["status"],"refuted")

    def test_second_order_dependencies(self):
        p = dict(kind="structure_sentence",structure=dict(order=3,symbols={}),
                 prefix=[["forall","f"],["exists","g"]],sentence="forall x. f(x)=g(x)")
        self.assertEqual(discover(p)["status"],"verified")
        p["prefix"].reverse()
        self.assertEqual(discover(p)["status"],"refuted")
        self.assertIsNone(discover(p,budget=1)["certificate"])

    def test_display(self):
        text = "Theorem: \\[\n\\forall x, P(x) \\to P(x)\n\\]"
        report = translate(text)
        self.assertTrue(report["problem"])
        self.assertEqual(report["statements"][0]["source"],text)

    def test_mask_semantics(self):
        from itertools import product
        from random import Random
        from frontier.forge import masks
        from frontier.forge.logic import Reader, Fuel, holds
        rng = Random(71)
        n = 13
        model = dict(order=n,symbols=dict(R=dict(kind="predicate",arity=2,
                                                table=[rng.randrange(2) for _ in range(n*n)])))
        for a,b,c in product(("forall","exists"),repeat=3):
            for body in ("R(x,y) & R(y,z) -> !R(z,x)", "R(z,z) | x=z | R(x,z)",
                         "!(R(x,z) & R(y,z)) -> (z=y | R(z,y))", "x!=z & z!=y"):
                form = Reader().read(f"{a} x. {b} y. {c} z. {body}")
                expected = holds(form,model,Fuel(100000))
                for replay in (False,True):
                    self.assertIs(masks.evaluate(model,masks.plan(form),Fuel(100000),replay),expected)

    def test_masks_replay(self):
        from benchmarks.compression import cases
        p = dict(cases(32))["order"]
        out = discover(p)
        c = out["certificate"]
        self.assertEqual(c["receipt"]["method"],"masks")
        self.assertTrue(engine.verify(p,c)["accepted"])
        c["receipt"]["truth"] = False
        self.assertFalse(engine.verify(p,c)["accepted"])

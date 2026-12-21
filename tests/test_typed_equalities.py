"""Check the typed inputs and exact replay boundary through the public adapter."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from unittest import TestCase
from frontier.harness import invoke
from logos import egraph, morphe


class TypedEqualities(TestCase):
    def test_symbolic_compound_sort_signature_and_conditional(self):
        d = dict(
            objects={"a": "@matrix:2:3", "b": "@matrix:3:4", "c":"@matrix:2:4"},
            signature={"F": ["@matrix:2:4", "@set:Z"]},
            goal=["eq", ["F", ["if", True, ["mm","a","b"],"c"]],
                  ["F", ["mm","a","b"]]],
            operators=["egraph"], full=True,
        )
        with TemporaryDirectory() as root:
            checked = invoke("DISCOVER",d,root)
            self.assertEqual(checked["status"],"proved")
            audit = invoke("VERIFY",dict(d,certificate=checked["attempts"][-1]),root)
            self.assertEqual(audit["status"],"proved")

    def test_binder_values_do_not_escape(self):
        for name in ("A", "B"):
            d = dict(goal=["forall",name,"@vec:3:Z",["eq",name,name]])
            s = morphe.read(d)
            self.assertEqual(morphe.free(s.G[0]), set())
        body=("forall","a","@vec:3:Z",("eq","a","x"))
        captured=morphe.subst(body,"x","a")
        self.assertEqual(morphe.free(captured),{"a"})

    def test_exact_rational_natural_and_nested_arithmetic(self):
        cases = [
            (["rat",3,5], ["mul",["rat",6,5],["rat",1,2]]),
            (["nat",9], ["mul",["add",["nat",1],["nat",2]],["nat",3]]),
            (["real",1,3], ["real",-5,-15]),
            (105,["mul",["add",15,6],5]),
        ]
        for left,right in cases:
            with self.subTest(left=left,right=right), TemporaryDirectory() as root:
                d=dict(goal=["eq",left,right],operators=["egraph"],full=True)
                result=invoke("DISCOVER",d,root)
                self.assertEqual(result["status"],"proved")
                self.assertEqual(invoke("VERIFY",dict(d,certificate=result["attempts"][0]),root)["status"],"proved")

    def test_malformed_and_cross_sort_rejected(self):
        for bad in ("@matrix:03:2","@matrix:0:2","@vec:257:Z","@vec:2:Bool","@subfield:Z",""):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                morphe.read(dict(objects={"a":bad},goal=["eq","a","a"]))
        for bad in (
            dict(objects={"a":"@matrix:2:3","b":"@matrix:2:4"},goal=["eq","a","b"]),
            dict(goal=["eq",["if",True,["nat",0],0],0]),
            dict(goal=["forall","x","Z"]),
            dict(goal=True, context="x"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                morphe.read(bad)

    def test_tampered_rewrite_and_unavailable_guard(self):
        d=dict(goal=["eq",["rat",1,2],["rat",1,3]])
        s=morphe.read(d)
        self.assertFalse(egraph.check(s,d,{"trace":[(["rat",1,2],["rat",1,3],"rewrite")]}))
        self.assertFalse(egraph.check(s,d,{"trace":[(["rat",1,2],["real",1,2],"rewrite")]}))
        self.assertFalse(egraph.check(s,d,{"trace":[(["rat",1,2],["rat",1,0],"rewrite")]}))
        d=dict(objects={"p":"Bool","a":"Q","b":"Q"},
               context=[["implies","p",["eq","a","b"]]],goal=["eq","a","b"])
        s=morphe.read(d)
        self.assertFalse(egraph.check(s,d,{"trace":[("a","b","conditional")]}))
        self.assertFalse(egraph.check(s,d,egraph.saturate(s,d,64)))

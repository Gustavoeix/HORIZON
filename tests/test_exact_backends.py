from copy import deepcopy
import os, shutil
from unittest import TestCase,skipUnless
from frontier.formal import prepare,verify,axiom_report
from frontier.optional_math import certify,invoke_backend,request_for

class Translation(TestCase):
    def test_binders_and_hypotheses(self):
        d=dict(goal=["eq","x",4],objects={"x":"Z"},context=[["eq","x",4]])
        r=prepare(d)
        self.assertIn("∀ (v0 : Int), (v0 = (4 : Int)) → (v0 = (4 : Int))",r["source"])
        self.assertNotEqual(prepare(dict(d,context=[]))["statement_sha256"],r["statement_sha256"])
        self.assertNotIn("sorry",r["source"])
        self.assertNotIn("native_decide",r["source"])
        self.assertEqual(verify(dict(d,receipt={"statement_sha256":"wrong"}))["status"],"rejected")

    def test_opaque_profiles_and_axiom_policy(self):
        self.assertEqual(verify({"goal":True,"tactic":"user string"})["status"],"unsupported")
        self.assertEqual(axiom_report("'frontier_target' does not depend on any axioms"),[])
        self.assertEqual(axiom_report("'frontier_target' depends on axioms: [propext, Quot.sound]"),["propext","Quot.sound"])
        self.assertIsNone(axiom_report("'frontier_target' depends on axioms: [sorryAx]"))
        self.assertIsNone(axiom_report("'other' does not depend on any axioms"))
        self.assertIsNone(axiom_report("warning\n'frontier_target' does not depend on any axioms"))

    @skipUnless(shutil.which("lean"),"no real Lean toolchain on PATH")
    def test_real_lean_closes_exact_claims_and_rejects_false(self):
        for d in [
            dict(goal=["eq",["add",2,3],5]),
            dict(goal=["eq",["add","x",1],4],objects={"x":"Z"},context=[["eq","x",3]]),
            dict(goal=["forall","x","T",["eq","x","x"]],domains={"T":["i","j","k"]}),
            dict(goal=["eq","p",True],objects={"p":"Bool"},context=["p"],tactic="simp"),
        ]:
            with self.subTest(d=d):
                r=verify(d)
                self.assertEqual(r["status"],"certified",r)
        self.assertEqual(verify({"goal":["eq",1,2]})["status"],"unverified")

    @skipUnless(shutil.which("lean"),"no real Lean toolchain on PATH")
    def test_extended_fragment_preserves_types_and_meaning(self):
        for d in [
            dict(goal=["eq",["f","x"],["f","y"]],context=[["eq","x","y"]],
                 objects={"x":"Z","y":"Z"},signature={"f":["Z","Z"]}),
            dict(goal=["eq",["f","p"],["f",True]],context=["p"],
                 objects={"p":"Bool"},signature={"f":["Bool","Bool"]}),
            dict(goal=["eq",["mod",-7,5],["mod",3,5]]),
            dict(goal=["eq",["dot",["vec",1,2],["vec",3,4]],11]),
            dict(goal=["not",["eq",["seq",True,False],["seq",False,True]]]),
            dict(goal=["eq",["matrix",["vec",0,2]],["matrix",["vec",0,2]]]),
        ]:
            with self.subTest(d=d):
                r=verify(d)
                self.assertEqual(r["status"],"certified",r)
        for d in [
            dict(goal=["eq",["f",1],["f",2]],signature={"f":["Z","Z"]}),
            dict(goal=["eq",["mod",-7,5],["mod",2,5]]),
            dict(goal=["eq",["dot",["vec",1,2],["vec",3,4]],10]),
        ]:
            with self.subTest(d=d):
                self.assertEqual(verify(d)["status"],"unverified")

    @skipUnless(shutil.which("lean") and os.environ.get("FRONTIER_MATHLIB_LEAN_PATH"),"trusted Mathlib not configured")
    def test_real_mathlib_proves_a_rational_polynomial_identity(self):
        x=["add","u",["rat",1,2]]
        d=dict(formal_backend="mathlib",tactic="ring",objects=dict(u="Q"),
               goal=["eq",["mul",x,x],["add",["add",["mul","u","u"],"u"],["rat",1,4]]])
        r=verify(d)
        self.assertEqual(r["status"],"certified",r)

class Adapters(TestCase):
    def test_sympy_gcd_verified_by_fraction_replay(self):
        x=dict(backend="sympy",operation="polynomial_gcd",a=[-1,0,1],b=[1,-2,1])
        r=invoke_backend(x)
        if r["status"]=="unavailable": self.skipTest("sympy absent")
        self.assertEqual(r["status"],"verified",r)
        self.assertEqual(r["evidence"]["coefficients"],["-1","1"])
        self.assertIsNone(certify(request_for(x,"polynomial_gcd"),["1"]))

    def test_public_pinned_external_executables(self):
        from frontier.harness import invoke
        cases = [
            ("gp", "gp", "polynomial_gcd", dict(a=[-1,0,1],b=[1,-2,1]), {"coefficients":["-1","1"]}),
            ("gap", "gap", "permutation_order", dict(permutation=[2,3,1,5,4]), {"order":6}),
            ("Singular", "Singular", "polynomial_gcd", dict(a=[-1,0,1],b=[1,-2,1]), {"coefficients":["-1","1"]}),
            ("sage", "sage", "polynomial_gcd", dict(a=[-1,0,1],b=[1,-2,1]), {"coefficients":["-1","1"]}),
        ]
        if not any(shutil.which(exe) for exe,*_ in cases):
            self.skipTest("no optional external executable on PATH")
        for exe,backend,op,q,expected in cases:
            if not shutil.which(exe):
                continue
            with self.subTest(backend=backend):
                r=invoke("FRONTIER PRAXIS",dict(backend=backend,operation=op,**q))
                self.assertEqual(r["status"],"verified",r)
                self.assertEqual(r["evidence"],expected)

    def test_bounded_linear_oracle_rejects_false_assignments(self):
        q=request_for(dict(lower=[0,0],upper=[4,4],rows=[["eq",[1,2],7],["le",[1,-1],0]]),"bounded_linear_witness")
        self.assertEqual(certify(q,[1,3]),{"assignment":[1,3]})
        self.assertIsNone(certify(q,[3,2]));self.assertIsNone(certify(q,[True,3]))

    def test_graph_oracle_rejects_more_than_one_kind_of_false_claim(self):
        q=request_for(dict(vertices=4,edges=[[0,1],[1,2],[2,3]],source=0,target=2),"graph_distance")
        self.assertEqual(certify(q,[0,1,2]),{"distance":2,"path":[0,1,2]})
        self.assertIsNone(certify(q,[0,2]));self.assertIsNone(certify(q,None))
        self.assertIsNone(certify(q,[False,1,2]))

    def test_no_generic_backend_escape(self):
        self.assertEqual(invoke_backend({"backend":"sympy","operation":"user code"})["status"],"unsupported")
        with self.assertRaises(ValueError):
            invoke_backend({"backend":"gp","operation":"polynomial_gcd","a":["arbitrary string"],"b":[1]})


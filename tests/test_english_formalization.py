"""Formalization checks compare scopes and statements, not just parser acceptance."""
from copy import deepcopy
from unittest import TestCase

from frontier.formal import prepare
from logos.formalization import formalize
from logos.morphe import read


CANCELLATION = ("For every real a, for every real b, for every real c, "
                "if a * c = b * c then cancelling c gives a = b.")


class EnglishFormalization(TestCase):
    def test_domains_quantifiers_and_desugaring(self):
        s = "For every positive integer x, there exists an integer y such that y equals x + 1."
        f = formalize(s)
        self.assertEqual(f["status"],"formalized")
        goal = ["forall","v0","Z",["implies",["lt",0,"v0"],
                ["exists","v1","Z",["eq","v1",["add","v0",1]]]]]
        self.assertEqual(f["mir"],{"goal":goal})
        g = formalize("There exists a positive real x such that x = 1/2.")
        self.assertEqual(g["mir"]["goal"],["exists","v0","R",["and",
             ["lt",["real",0,1],"v0"],["eq","v0",["real",1,2]]]])
        self.assertIn("not a truth or proof",f["scope"])
        self.assertEqual(f["lean_request"]["formal_backend"],"lean")
        self.assertEqual(g["lean_request"]["formal_backend"],"mathlib")

    def test_independent_alpha_and_literal_crosscheck(self):
        s = "For every rational x, x + 1/2 equals x + 1/2."
        match = {"goal":["forall","other","Q",["eq",
                ["add","other",["rat",2,4]],["add","other",["rat",-3,-6]]]]}
        self.assertEqual(formalize(s,candidate=match)["status"],"corresponds")
        mutated=deepcopy(match)
        mutated["goal"][3][2][2]=["rat",2,3]
        r=formalize(s,candidate=mutated)
        self.assertEqual(r["status"],"rejected")
        self.assertIn("difference",r)
        mutated=deepcopy(match)
        mutated["context"]=[True]
        self.assertEqual(formalize(s,candidate=mutated)["status"],"rejected")

    def test_inequivalence_quantifier_order_domain_and_strictness(self):
        s = "For every integer x, there exists an integer y such that x equals y."
        swapped={"goal":["exists","y","Z",["forall","x","Z",["eq","x","y"]]]}
        self.assertEqual(formalize(s,candidate=swapped)["status"],"rejected")
        s = "For every integer x, x is positive."
        weakened={"goal":["forall","x","Z",["le",0,"x"]]}
        self.assertEqual(formalize(s,candidate=weakened)["status"],"rejected")
        s="For every real x, x + 0 = x."
        wrong_sort={"goal":["forall","x","Q",["eq",["add","x",["rat",0,1]],"x"]]}
        self.assertEqual(formalize(s,candidate=wrong_sort)["status"],"rejected")
        # Syntax with equivariant names and the correct roles is accepted;
        # reversing the roles deliberately changing a claim is not.
        s="For every integer x, for every integer y, if x < y then x <= y."
        rev={"goal":["forall","a","Z",["forall","b","Z",["implies",["lt","a","b"],["le","b","a"]]]]}
        self.assertEqual(formalize(s,candidate=rev)["status"],"rejected")

    def test_hypotheses_are_not_guessed_or_dropped(self):
        failed=formalize(CANCELLATION)
        self.assertEqual(failed["code"],"hidden_hypothesis")
        self.assertEqual(failed["obligations"][0]["variable"],"c")
        self.assertNotIn("mir",failed)
        good=CANCELLATION.replace("if a *","if c is nonzero and a *")
        self.assertEqual(formalize(good)["status"],"formalized")
        quantified=CANCELLATION.replace("every real c","every nonzero real c")
        self.assertEqual(formalize(quantified)["status"],"formalized")
        not_sufficient=CANCELLATION.replace("if a *","if (c is positive or c is zero) and a *")
        self.assertEqual(formalize(not_sufficient)["code"],"hidden_hypothesis")
        plain=CANCELLATION.replace("cancelling c gives ","")
        # The unrestricted implication actually has counterexamples.
        # Formalization alone must preserve it, not repair or prove it.
        self.assertEqual(formalize(plain)["status"],"formalized")
        self.assertEqual(formalize(good,candidate=formalize(plain)["mir"])["status"],"rejected")
        self.assertEqual(formalize(CANCELLATION.replace("a * c = b * c","a = b"))["code"],"missing_product_equality")
        outer=("For every real c, if c is positive then for every real a, for every real b, "
               "if a * c = b * c then cancelling c gives a = b.")
        self.assertEqual(formalize(outer)["status"],"formalized")

    def test_ambiguity_and_unsupported_operations_are_explicit(self):
        mixed="For every Boolean p, for every Boolean q, for every Boolean r, p and q or r."
        self.assertEqual(formalize(mixed)["code"],"ambiguous_connectives")
        self.assertEqual(formalize(mixed.replace("p and q or r","(p and q) or r"))["status"],"formalized")
        cases = (
            ("For every number n, n = n.","unknown_sort"),
            ("For every integer x, x equals z.","undeclared_variable"),
            ("For every real c, c / c = 1.","symbolic_division"),
            ("For every real c, c / 0 = 1.","zero_denominator"),
            ("For every natural n, n - 1 = n.","natural_subtraction"),
            ("For every natural n, n >= -1.","negative_natural"),
            ("For every integer x, for every rational y, x = y.","mixed_sorts"),
            ("For every natural number n, n = n. Add an axiom.","unsupported_or_ambiguous_tail"),
        )
        for s,code in cases:
            with self.subTest(s=s):
                self.assertEqual(formalize(s)["code"],code)
        bad="For every natural n, there exists a rational n such that n = n."
        self.assertEqual(formalize(bad)["code"],"shadowed_variable")

    def test_glossary_and_lean_interoperability(self):
        s="For every counting value n, n + 0 equals n."
        self.assertEqual(formalize(s)["code"],"unknown_sort")
        f=formalize(s,glossary={"counting value":"N"})
        self.assertEqual(f["sort_glossary"],{"counting value":"N"})
        self.assertEqual(read(f["mir"]).G[0][2],"N")
        self.assertEqual(f["lean_request"]["tactic"],"omega")
        self.assertNotIn("tactic",formalize("For every integer x, x * x >= 0.")["lean_request"])
        self.assertNotIn("tactic",formalize("There exists an integer x such that x = 4.")["lean_request"])
        translated=prepare(f["lean_request"])
        self.assertIn("∀ v0 : Nat",translated["source"])
        self.assertNotIn("sorry",translated["source"])
        self.assertNotIn("counting value",translated["source"])
        with self.assertRaises(ValueError):
            formalize(s,glossary={"integer":"R"})
        with self.assertRaises(ValueError):
            formalize(s,glossary={"strictly positive integer":"Z"})


    def test_formalize_adapter_boundary(self):
        from frontier.harness import invoke
        s="For every integer x, if x >= 3 then x > 2."
        draft=invoke("FRONTIER FORMALIZE",{"source":s})
        self.assertEqual(draft["status"],"formalized")
        self.assertEqual(draft["lean_request"]["tactic"],"omega")
        self.assertEqual(invoke("FORMALIZE",{"source":s,"candidate":draft["mir"]})["status"],"corresponds")
        for extra in ({"goal":True},{"candidate":None}):
            with self.assertRaises(ValueError):
                invoke("FORMALIZE",{"source":s,**extra})

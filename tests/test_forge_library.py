"""No solver-produced answers as oracle; independent exact evaluation on a
degree-unisolvent grid and explicit adversarial replay tests."""
from copy import deepcopy
from fractions import Fraction as Q
from itertools import product
import unittest

from frontier.forge.library import empty,learn,reuse,compress,anti_unify,audit_corpus

def goal(terms,vs=None,ix="k"):
    return dict(kind="polynomial_antidifference", variables=vs or ["k"], index=ix, terms=terms)

def cert(g,terms):
    return dict(kind="polynomial_difference_identity",variables=g["variables"],index=g["index"],primitive=terms)

def train():
    # D((k^3-k)/3) = k^2+k; D((k^3-3k^2+2k)/3) = k^2-k.
    A=goal([[1,[2]],[1,[1]]]); F=cert(A,[["1/3",[3]],["-1/3",[1]]])
    B=goal([[1,[2]],[-1,[1]]]); G=cert(B,[["1/3",[3]],[-1,[2]],["2/3",[1]]])
    C=goal([[1,[0]]]); H=cert(C,[[1,[1]]])
    return learn(learn(learn(empty(),A,F),B,G),C,H)

def at(rows,pt):
    result=Q(0)
    for c,e in rows:
        term=Q(c)
        for x,p in zip(pt,e):
            term*=x**p
        result+=term
    return result

class Library(unittest.TestCase):
    def test_cross_family_guarded_coefficient_and_recursive_composition(self):
        lib=train(); self.assertEqual(len(lib["rows"]),3)
        self.assertEqual(len(lib["rows"][1]["derivation"]["subtract"]),1)
        # k is now the second variable and parameters never co-vary with k.
        terms=[["7/2",[1,2]],[-4,[4,1]],["5/3",[2,0]],[-10,[1,1]]]
        g=goal(terms,["t","x"],"x")
        y=reuse(lib,g); self.assertIsNotNone(y)
        for t,k in product(range(5),range(4)):
            self.assertEqual(at(y["terms"],[t,k+1])-at(y["terms"],[t,k]),at(terms,[t,k]))
        self.assertGreaterEqual(len(y["derivation"]),4)
        self.assertIsNone(reuse(lib,goal([[1,[15]]])))
        self.assertIsNone(reuse(empty(),g))
    def test_budget_and_readonly(self):
        g=goal([[1,[2]]]); lib=train(); m={"work":0}
        self.assertIsNone(reuse(lib,g,budget=0,meter=m)); self.assertEqual(m["work"],0)
        self.assertIsNone(reuse(lib,g,budget=1,meter=m)); self.assertEqual(m["work"],1)
        A=goal([[1,[0]]]); C=cert(A,[[1,[1]]])
        with self.assertRaises(PermissionError): learn(lib,A,C,evaluation=True)
        self.assertIs(learn(lib,A,C),lib)
    def test_damage_semantics_and_bad_sort(self):
        g=goal([[1,[1]]]); wrong=cert(g,[[1,[2]]])
        with self.assertRaises(ValueError): learn(empty(),g,wrong)
        g=goal([[1,[0]]]); f=cert(g,[[1,[1]],[2,[0]]])
        with self.assertRaises(ValueError): learn(empty(),g,f)
        lib=train(); lib["rows"][0]["primitive"][0][1]="7"
        with self.assertRaises(ValueError): reuse(lib,g)
        with self.assertRaises(ValueError): anti_unify(["Int","x"],["Q","x"])
    def test_scale_alignment_and_library_prune(self):
        g=goal([[2,[0]]]); f=cert(g,[[2,[1]]]); lib=learn(empty(),g,f)
        g=goal([[3,[0]]]); f=cert(g,[[3,[1]]]); lib=learn(lib,g,f)
        self.assertEqual(len(lib["rows"]),1)
        self.assertEqual(len(lib["schemas"]),1)
        tree=lib["schemas"][0]["candidate"]
        self.assertEqual(tree[2][2][2],tree[3][2])
        self.assertEqual(tree[2][2][2],["Scalar","$0"])
        lib=train(); new,r=compress(lib,[goal([[1,[0]]])])
        self.assertEqual(r,dict(verified=1,disabled=2))
        self.assertIsNotNone(reuse(new,goal([["13/7",[0]]])))
        self.assertIsNone(reuse(new,goal([[1,[2]]])))
        self.assertIsNotNone(reuse(lib,goal([[1,[1]]])))
    def test_corpus(self):
        data=audit_corpus()
        self.assertEqual((data["manuscripts"],data["source_linked_records"]),(756,24749))
        self.assertEqual(data["independently_verified_full_historical_proofs"],0)
        self.assertEqual(data["semantic_role_annotations"],1)
        self.assertEqual(data["separate_curated_finite_method_replays"],1)

class CoefficientObstructions(unittest.TestCase):
    def test_nonzero_multivariate_witness_avoids_zero_prefix(self):
        from frontier.forge.library import refute_proposal
        terms=[[1,[2,1]],[-1,[1,1]],[-1,[2,0]],[1,[1,0]]]
        g=goal(terms,["t","k"]); f=cert(g,[])
        w=refute_proposal(g,f);t,k=w["point"]
        self.assertEqual(w["failure"],"difference")
        self.assertNotEqual(at(terms,[t,k]),0)
        f=cert(g,[[2,[2,0]],[-2,[1,0]]])
        w=refute_proposal(g,f); t,k=w["point"]
        self.assertEqual((w["failure"],k),("normalization",0))
        self.assertNotEqual(at(f["primitive"],[t,0]),0)
        h=goal([[1,[0]]]); self.assertIsNone(refute_proposal(h,cert(h,[[1,[1]]])))

class ProductDiscovery(unittest.TestCase):
    def test_true_degree_lift_from_composed_programs(self):
        from frontier.forge.proof import verify_packet
        g=goal([[1,[1]]])
        h=cert(g,[["1/2",[2]],["-1/2",[1]]])
        L=learn(empty(),g,h)
        # D[(k(k-1)/2)^2] = k^3, exceeding the entire training span.
        target=goal([[1,[3]]])
        win=reuse(L,target); self.assertIsNotNone(win)
        self.assertEqual(win["work"],2)
        self.assertIsNone(reuse(L,target,budget=1))
        self.assertEqual(win["derivation"][0]["composition"]["parents"],[L["rows"][0]["id"]]*2)
        proof=cert(target,win["terms"])
        self.assertTrue(verify_packet(target,proof)["accepted"])
        # An independently checked development success becomes an ordinary row.
        nextlib=learn(L,target,proof)
        self.assertEqual(reuse(nextlib,target)["work"],1)
        self.assertEqual(len(nextlib["rows"]),2)
        keep,_=compress(L,[target])
        self.assertIsNotNone(reuse(keep,target))

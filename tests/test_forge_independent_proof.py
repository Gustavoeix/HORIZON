import copy
import unittest
from frontier.forge.proof import verify_packet

class IndependentDelta(unittest.TestCase):
    def setUp(self):
        self.g={"kind":"polynomial_antidifference","variables":["t","k"],"index":"k","terms":[["2",[1,1]],["1",[1,0]]]}
        self.c={"kind":"polynomial_difference_identity","variables":["t","k"],"index":"k","primitive":[["1",[1,2]]]}
    def ok(self,g,c): return verify_packet(g,c)["accepted"]
    def test_valid_parametric_identity(self): self.assertTrue(self.ok(self.g,self.c))
    def test_substitution_rejected(self):
        c=copy.deepcopy(self.c); c["index"]="t"
        self.assertFalse(self.ok(self.g,c)); c["index"]="k"; c["variables"].reverse()
        self.assertFalse(self.ok(self.g,c))
    def test_zero_and_duplicate_terms(self):
        g={**self.g,"terms":[["3/2",[1,1]],["-3/2",[1,1]]]}
        self.assertTrue(self.ok(g,{**self.c,"primitive":[]}))
        self.assertFalse(self.ok(self.g,{**self.c,"primitive":[]}))
    def test_adversarial_mutations(self):
        for t in ([[True,[1,2]]], [[1,[True,2]]], [[1,[-1,2]]], [["2/0",[1,2]]],
                  [["1",[0,0]],["1",[1,2]]], [["1",[1,1]]], [["1",[1,255]]],
                  [["NaN",[1,2]]], [[1.0,[1,2]]], [["1e3",[1,2]]]):
            with self.subTest(t=t): self.assertFalse(self.ok(self.g,{**self.c,"primitive":t}))
        self.assertFalse(self.ok(self.g,None)); self.assertFalse(self.ok(self.g,{"verified":True}))
    def test_nonzero_polynomial_agreeing_on_initial_samples(self):
        # Prearranged values at 0,1,2,3 do not prove identity: (x)_5 is nonzero.
        c={**self.c, "primitive":[[24,[0,1]],[-50,[0,2]],[35,[0,3]],[-10,[0,4]],[1,[0,5]]]}
        self.assertFalse(self.ok({**self.g, "terms":[]},c))

class ComposedSlice(unittest.TestCase):
    def setUp(self):
        self.g={"kind":"lattice_slice_count","dimensions":["x"],
                "facets":[{"axis":"x","coeff":[-1,0,0,0]},
                          {"axis":"x","coeff":[1,-1,0,0]},
                          {"axis":"x","coeff":[1,-1,0,5]}]}
        f=[["1/2",[1,0]],["1/2",[2,0]]]
        t={"kind":"polynomial_antidifference","variables":["k","n"],"index":"k","terms":[[1,[0,0]],[1,[1,0]]]}
        self.c={"kind":"slice_derivation",
                "reformulation":{"status":"reformulated","relation":"equivalence","target_relation":"sufficient","target":t,
                                 "certificate":{"kind":"slice_fibers","active":[{"axis":"x","lower":0,"upper":1}]}},
                "child":{"kind":"polynomial_difference_identity","variables":["k","n"],"index":"k","primitive":f},
                "lift":{"status":"verified","certificate":{"kind":"telescoped_slice_count","primitive_terms":f},
                        "result":{"kind":"polynomial_count","variable":"n","terms":[["1/2",[1]],["1/2",[2]]]}}}
    def test_certificate_for_arbitrary_n(self): self.assertTrue(verify_packet(self.g,self.c)["accepted"])
    def test_wrong_upper_hypothesis(self):
        bad=copy.deepcopy(self.c); bad["reformulation"]["certificate"]["active"][0]["upper"]=2
        self.assertFalse(verify_packet(self.g,bad)["accepted"])
    def test_domain_drift_and_injected_conclusion(self):
        bad=copy.deepcopy(self.g); bad["facets"][1]["coeff"][2]=1
        self.assertFalse(verify_packet(bad,self.c)["accepted"])
        bad=copy.deepcopy(self.c); bad["lift"]["result"]["terms"].append(["1",[3]])
        self.assertFalse(verify_packet(self.g,bad)["accepted"])
        self.assertFalse(verify_packet({**self.g,"coupled_facets":[[1,1]]},self.c)["accepted"])
    def test_one_way_relations_are_not_equivalent(self):
        bad=copy.deepcopy(self.c); bad["reformulation"]["target_relation"]="equivalence"
        self.assertFalse(verify_packet(self.g,bad)["accepted"])
    def test_substituted_primitive(self):
        bad=copy.deepcopy(self.c); bad["child"]["primitive"]=[[1,[1,0]]]
        self.assertFalse(verify_packet(self.g,bad)["accepted"])

class BinomialMoment(unittest.TestCase):
    def test_first_moment_and_mutations(self):
        # Q=-1/2 so (n-k)Q - kQ = k-n/2; R=n/2.
        g=dict(kind="binomial_moment",variables=["k","n"],index="k",size="n",terms=[["1",[1,0]]])
        c=dict(kind="binomial_stein_identity",variables=["k","n"],index="k",size="n",
               quotient=[["-1/2",[0,0]]],remainder=[["1/2",[0,1]]])
        self.assertTrue(verify_packet(g,c)["accepted"])
        for d in ({"quotient":[]},{"remainder":[[1,[1,0]]]},{"size":"k"},
                  {"remainder":[["1/2",[0,1]],["1",[0,2]]]},{"kind":"candidate"}):
            self.assertFalse(verify_packet(g,c|d)["accepted"])

class Refutation(unittest.TestCase):
    def test_rejected_candidate_not_impossibility(self):
        from frontier.forge.proof import verify_counterexample
        g=dict(kind='polynomial_antidifference',variables=['k'],index='k',terms=[[1,[0]]])
        c=dict(kind='polynomial_difference_identity',variables=['k'],index='k',primitive=[[1,[2]]])
        w={'kind':'primitive_obstruction','failure':'difference','point':[0]}
        self.assertFalse(verify_counterexample(g,c,w))
        self.assertTrue(verify_counterexample(g,c,w|{'point':[1]}))
        c['primitive']=[[1,[0]],[1,[1]]]
        n=w|{'failure':'normalization'}
        self.assertTrue(verify_counterexample(g,c,n))
        self.assertFalse(verify_counterexample(g,c,n|{'point':[2]}))
        self.assertFalse(verify_counterexample(g,c,n|{'point':[True]}))

import copy
from fractions import Fraction
from unittest import TestCase
from logos.markov_gluing import solve,verify


def case():
    return dict(kind="finite_binary_markov_gluing",vertices=3,
        bags=[dict(variables=[0,1],mass=[[1,4],[1,4],[1,4],[1,4]]),
              dict(variables=[2,1],mass=[[1,2],[1,4],0,[1,4]])],tree=[[0,1]])


class MarkovGluing(TestCase):
    def test_two_bags_different_order(self):
        d=case()
        r=solve(d)
        self.assertEqual(r["certificate"]["joint"],[[1,4],0,[1,8],[1,8],[1,4],0,[1,8],[1,8]])
        self.assertEqual(verify(d,r["certificate"]),"proved")
        self.assertEqual(solve(d,r["work"]-1)["status"],"open")

    def test_three_bags_zero_separator_and_disjoint_separator(self):
        d=case()
        d["vertices"]=4
        d["tree"].append([1,2])
        d["bags"]=[dict(variables=[0,1],mass=[[1,2],0,[1,2],0]),
                   dict(variables=[1,2],mass=[[1,2],[1,2],0,0]),
                   dict(variables=[3],mass=[[1,4],[3,4]])]
        r=solve(d)
        good=r["certificate"]["joint"]
        self.assertTrue(all(good[i]==0 for i in range(16) if i&4))
        self.assertEqual(verify(d,r["certificate"]),"proved")
        self.assertEqual(sum(Fraction(*x) if type(x) is list else x for x in good),1)

    def test_incompatible_overlap_disconnected_and_non_running(self):
        d=case()
        d["bags"][1]["mass"]=[1,0,0,0]
        self.assertEqual(solve(d)["obstruction"]["kind"],"incompatible_overlap")
        d=case()
        d["tree"]=[]
        self.assertEqual(solve(d)["obstruction"]["kind"],"not_a_tree")
        d=case()
        d["bags"].append(dict(variables=[0],mass=[[1,2],[1,2]]))
        d["tree"].append([1,2])
        self.assertEqual(solve(d)["obstruction"]["kind"],"running_intersection_failure")

    def test_uniform_marginals_do_not_license_non_markov_joint(self):
        d=case()
        d["bags"][1]["mass"]=[[1,4]]*4
        c=solve(d)["certificate"]
        altered=copy.deepcopy(c)
        altered["joint"]=[[1,4],0,[1,4],0,0,[1,4],0,[1,4]]
        self.assertEqual(verify(d,altered),"rejected")
        self.assertEqual(verify(d,dict(c,scope_key="wrong")),"rejected")

    def test_uncovered_scope(self):
        d=case()
        d["vertices"]=4
        self.assertEqual(solve(d)["obstruction"]["kind"],"uncovered_variable")

import copy
import json
from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from logos.projector_transfer import solve,verify


def fixture():
    return dict(kind="hermitian_to_real_projection",
                source=dict(kind="complex_hilbert_kernel",dimension=2,
                            constraints=[[[1,0],[0,1]]]),
                target=dict(kind="real_euclidean_kernel",coordinates="interleaved",
                            claim="unique_nearest_feasible",
                            constraints=[[2,1,1,-2],[-1,3,3,1],[4,2,2,-4]]))


def rational(v):
    return F(*v) if type(v) is list else F(v)


class ProjectorTransfer(TestCase):
    def test_row_equivalent_complex_to_real_exact_known_operator(self):
        d=fixture()
        r=solve(d)
        self.assertEqual(r["status"],"proved")
        c=json.loads(json.dumps(r["certificate"]))
        h,neg=[1,2],[-1,2]
        self.assertEqual(c["target_projection"],[[h,0,0,h],[0,h,neg,0],[0,neg,h,0],[h,0,0,h]])
        self.assertEqual(c["source_projection"],[[[h,0],[0,neg]],[[0,h],[h,0]]])
        self.assertEqual(verify(d,c),"proved")

    def test_redundant_complex_constraints(self):
        d=fixture()
        base=solve(d)["certificate"]["target_projection"]
        d["source"]["constraints"].extend([[[0,1],[-1,0]],[[0,0],[0,0]],[[2,-3],[3,2]]])
        r=solve(d)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(r["certificate"]["target_projection"],base)
        self.assertEqual(verify(d,r["certificate"]),"proved")

    def test_zero_and_full_rank_extremes(self):
        d=fixture()
        d["source"]["constraints"]=[[[0,0],[0,0]]]
        d["target"]["constraints"]=[[0,0,0,0]]
        self.assertEqual(solve(d)["certificate"]["target_projection"],
                         [[int(i==j) for i in range(4)] for j in range(4)])
        d["source"]["constraints"]=[[[1,1],[0,0]],[[0,0],[0,1]]]
        d["target"]["constraints"]=[[int(i==j) for i in range(4)] for j in range(4)]
        self.assertEqual(solve(d)["certificate"]["target_projection"],[[0]*4 for _ in range(4)])

    def test_strict_real_subspace_obstruction(self):
        d=fixture()
        d["target"]["constraints"].append([1,0,0,0])
        r=solve(d)
        self.assertEqual(r["status"],"open")
        self.assertNotIn("certificate",r)
        self.assertEqual(r["obstruction"]["direction"],"complex_feasible_not_real_feasible")
        x,y,z,t=map(rational,r["obstruction"]["nullspace_vector"])
        self.assertEqual((x-t,y+z),(0,0))
        self.assertNotEqual(x,0)

    def test_strict_real_superspace_obstruction(self):
        d=fixture()
        d["target"]["constraints"]=[[1,0,0,-1]]
        r=solve(d)
        self.assertEqual(r["status"],"open")
        self.assertEqual(r["obstruction"]["direction"],"real_feasible_not_complex_feasible")
        x,y,z,t=map(rational,r["obstruction"]["nullspace_vector"])
        self.assertEqual(x-t,0)
        self.assertNotEqual(y+z,0)

    def test_hermitian_not_ordinary_transpose_and_scope(self):
        from logos.morphe import key
        d=fixture()
        c=solve(d)["certificate"]
        e=copy.deepcopy(d)
        e["target"]["constraints"][1]=[0,1,-1,0]
        self.assertEqual(verify(e,c),"rejected")
        self.assertEqual(verify(e,dict(c,scope_key=key(e))),"rejected")
        false=copy.deepcopy(c)
        false["source_projection"][0][1]=[0,[1,2]]
        self.assertEqual(verify(d,false),"rejected")
        false=copy.deepcopy(c)
        false["source_from_target"][0][0]=False
        self.assertEqual(verify(d,false),"rejected")
        false=copy.deepcopy(c)
        false["target_projection"]=[[0]*4 for _ in range(4)]
        self.assertEqual(verify(d,false),"rejected")

    def test_fractional_family_against_independent_rank_one_formula(self):
        for a,b in product(range(-3,4),repeat=2):
            d=fixture()
            d["source"]["constraints"]=[[[1,0],[[a,2],[b,3]]]]
            d["target"]["constraints"]=[[1,0,[a,2],[-b,3]],[0,1,[b,3],[a,2]]]
            c=solve(d)["certificate"]
            g2=F(a,2)**2+F(b,3)**2
            self.assertEqual(rational(c["target_projection"][0][0]),g2/(1+g2))
            self.assertEqual(rational(c["target_projection"][1][1]),g2/(1+g2))
            self.assertEqual(rational(c["target_projection"][2][2]),1/(1+g2))
            self.assertEqual(rational(c["target_projection"][3][3]),1/(1+g2))
            self.assertEqual(verify(d,c),"proved")

    def test_work_bounds_and_strict_types(self):
        d=fixture()
        r=solve(d)
        self.assertEqual(solve(d,r["work"])["certificate"],r["certificate"])
        self.assertEqual(solve(d,1)["status"],"open")
        with self.assertRaises(ValueError):
            solve(dict(d,goal=True))
        d["target"]["coordinates"]="grouped"
        with self.assertRaises(ValueError):
            solve(d)


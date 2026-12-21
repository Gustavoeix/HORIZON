import copy
import importlib.util
import unittest

from logos.core import parse
from logos.graph_policy import encode,scores
from logos.graph_rehearsal import candidate,gate
from logos.morphe import key
from logos.zetesis import run


def lessons():
    m={}
    rows=[]
    for family,c in (("a",2),("a",5),("a",9),("b",16),("b",17)):
        d=dict(goal=["eq",["add","x",c],["add","x",c]], objects={"x":"Z"},
               operators=["deduce"],graph_policy=True)
        e=run(d,m,"LEARNING",80,0)["events"][0]
        rows.append({"family":family,"event":e})
    return rows,m


class OptionalRehearsal(unittest.TestCase):
    def test_balanced_replay_nonmutating_and_gate(self):
        rows,m=lessons()
        before=key(m)
        fresh,picks=candidate(rows,per_family=1,total=2)
        self.assertEqual(picks,["a","b"])
        self.assertEqual(key(m),before)
        self.assertEqual(key(fresh),key(candidate(rows,per_family=1,total=2)[0]))
        r=lambda verified,work:dict(verified=verified,claimed=verified,budget=12,work=work)
        a={"retained":r(True,10),"new":r(False,12)}
        self.assertFalse(gate(a,{"retained":r(False,1),"new":r(True,2)})["eligible_for_review"])
        self.assertTrue(gate(a,{"retained":r(True,9),"new":r(False,12)})["eligible_for_review"])
        self.assertFalse(gate(a,copy.deepcopy(a))["eligible_for_review"])


class TensorParity(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional PyTorch unavailable")
    def test_actual_cpu_float64_tensor_inference(self):
        from logos.graph_tensor import scores as tensor_scores
        _,m=lessons()
        before=key(m)
        for d in [
            dict(goal=["eq",["sub","x",12],["sub","x",12]],objects={"x":"Z"}),
            dict(goal=["forall","q","Z",["exists","t","Z",["eq","q","t"]]]),
            dict(goal="q",context=["p"],objects={"p":"Bool","q":"Bool"}),
        ]:
            x=encode(parse(d),d,12)
            plain=scores(m,x,["deduce","unseen"])
            tensor=tensor_scores(m,x,["deduce","unseen"])
            self.assertEqual(set(plain),set(tensor))
            for a in plain:
                for i,j in zip(plain[a],tensor[a],strict=True):
                    self.assertAlmostEqual(i,j,places=12)
        self.assertEqual(before,key(m))

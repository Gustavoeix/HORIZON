import copy
from itertools import combinations, permutations, product
import json
import unittest

from logos.investigation import investigate,replay,verify

def case(missing=False):
    return dict(left=list("abcd"),right=list("wxyz"),edges=[
        [u,v] for u,vs in (("a","wx"),("b","wx"),
                           ("c","wxy" if missing else "wxyz"),
                           ("d","wxy" if missing else "wxyz")) for v in vs])

class GraphInvestigation(unittest.TestCase):
    def test_tight_set_replays_positive_and_nontrivial_negative_lift(self):
        for missing,want,m in ((False,"proved",4),(True,"refuted",3)):
            d=case(missing)
            r=investigate(d)
            self.assertEqual((r["status"],r["maximum"]),(want,m))
            e=json.loads(json.dumps(r["certificate"]))
            self.assertEqual(e["evidence"]["kind"],"tight_split")
            self.assertEqual(e["evidence"]["subset"],["a","b"])
            self.assertEqual(replay(d,e)["maximum"],m)
            self.assertEqual(len(r["strategies"]),4)
            if missing:
                a=replay(d,e)["obstruction"]
                self.assertEqual(a["subset"],list("abcd"))
                self.assertEqual(a["neighbors"],list("wxy"))

    def test_graph_binding_and_witness_tampering(self):
        d=case()
        r=investigate(d)
        bad=copy.deepcopy(r["certificate"])
        bad["evidence"]["subset"]=["a","c"]
        self.assertFalse(verify(d,bad))
        bad=copy.deepcopy(r["certificate"])
        bad["evidence"]["branches"][0]["matching"][0][1]="z"
        self.assertFalse(verify(d,bad))
        bad=copy.deepcopy(r["certificate"]);bad["maximum"]["size"]-=1
        self.assertFalse(verify(d,bad))
        self.assertFalse(verify(case(True),r["certificate"]))
        ref=copy.deepcopy(investigate(case(True))["certificate"])
        ref["evidence"]["branches"][1]["neighbors"]=[]
        self.assertFalse(verify(case(True),ref))

    def test_component_split_and_budget(self):
        d=dict(left=[0,1],right=[0,1],edges=[[0,0],[1,1]])
        self.assertEqual(investigate(d)["certificate"]["evidence"]["kind"],"components")
        r=investigate(case(),1)
        self.assertEqual(r["status"],"open")
        self.assertNotIn("certificate",r)
        self.assertLessEqual(r["spent"],1)
        self.assertTrue(all(x["spent"]<=x["granted"] for x in r["strategies"]))

    def test_exhaustive_3_by_3_independent_maximum_check(self):
        l=[0,1,2];r=[0,1,2];all_edges=list(product(l,r))
        for mask in range(512):
            edges={e for i,e in enumerate(all_edges) if mask>>i&1}
            optimum=max(k for k in range(4) if any(
                all(e in edges for e in zip(xs,ys,strict=True))
                for xs in combinations(l,k) for ys in permutations(r,k)))
            d=dict(left=l,right=r,edges=sorted(edges))
            out=investigate(d,1024)
            self.assertEqual(out["maximum"],optimum,mask)
            self.assertTrue(verify(d,out["certificate"]),mask)

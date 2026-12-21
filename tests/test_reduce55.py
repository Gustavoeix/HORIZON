from copy import deepcopy
from fractions import Fraction as F
from itertools import combinations
import unittest

from frontier.forge import reduce55 as m


def problem(v,t,es):
    return {"kind":m.KIND,"vertices":v,"terminals":t,"edges":es}


def reference(p,x):
    # Dense Dirichlet solution from original equations. No star--mesh, replay
    # or module internals. Tests use at least one interior vertex.
    v=p["vertices"]; terms=p["terminals"]; free=[a for a in v if a not in terms]
    L={a:{b:F(0) for b in v} for a in v}
    for a,b,w in p["edges"]:
        q=F(w); L[a][a]+=q; L[b][b]+=q; L[a][b]-=q; L[b][a]-=q
    A=[[L[a][b] for b in free]+[-sum(L[a][b]*F(x[j]) for j,b in enumerate(terms))] for a in free]
    for i in range(len(free)):
        z=A[i][i]
        if not z: raise ValueError("singular")
        A[i]=[a/z for a in A[i]]
        for j in range(len(free)):
            if j!=i:
                z=A[j][i]; A[j]=[a-z*b for a,b in zip(A[j],A[i])]
    U={a:F(y) for a,y in zip(terms,x)}|{a:row[-1] for a,row in zip(free,A)}
    flux=[sum(L[a][b]*U[b] for b in v) for a in terms]
    energy=sum(F(w)*(U[a]-U[b])**2 for a,b,w in p["edges"])
    return list(map(str,flux)),str(energy)


class Reduce55(unittest.TestCase):
    def setUp(self):
        self.p=problem(list("sxta"),list("st"),[["s","x",1],["x","t",2],["x","a","13/7"]])

    def test_series_and_dead_branch(self):
        r=m.discover(self.p); self.assertEqual(r["status"],"verified",r)
        self.assertEqual(r["insight"]["effective_edges"],[["s","t","2/3"]])
        f=m.compile_response(self.p,r["certificate"])
        r["certificate"]["reduced_edges"][0][2]="335"
        self.p["terminals"].reverse()
        self.assertEqual(f([3,0]),{"currents":["2","-2"],"minimum_energy":"6","edge_evaluations":1})
        self.assertEqual(f([0,0])["minimum_energy"],"0")

    def test_control_and_cost(self):
        leaves=[f"b{i}" for i in range(9)]
        vertices=["hub",*leaves,"s","t"]
        p=problem(vertices,["s","t"],[["hub",x,1] for x in vertices[1:]])
        fast=m.discover(p); ordinary=m.discover(p,ordering="input")
        self.assertEqual(fast["certificate"]["reduced_edges"],ordinary["certificate"]["reduced_edges"])
        self.assertEqual(fast["metrics"]["pair_updates"],1)
        self.assertGreater(ordinary["metrics"]["pair_updates"],fast["metrics"]["pair_updates"])
        self.assertGreater(ordinary["work"],fast["work"])
        self.assertEqual(sum(fast["work_breakdown"].values()),fast["work"])

    def test_exhaustive_graphs_four_vertices_held_boundary(self):
        v=list("pqrs"); es=list(combinations(v,2)); n=0
        for mask in range(64):
            p=problem(v,["p","s"],[[a,b,str(F(1+j,2+j))] for j,(a,b) in enumerate(es) if (1<<j)&mask])
            result=m.discover(p)
            # Every component must meet {p,s}; compare rejection with an
            # independent nonsingularity check, not with discover's own parser.
            try: curr,energy=reference(p,["-5/7","7/3"])
            except ValueError:
                self.assertEqual(result["status"],"open"); continue
            self.assertEqual(result["status"],"verified",result)
            fun=m.compile_response(p,result["certificate"])
            ans=fun(["-5/7","7/3"]); self.assertEqual(ans["currents"],curr)
            self.assertEqual(ans["minimum_energy"],energy); n+=1
        self.assertGreater(n,32)

    def test_wrong_certificate(self):
        c=m.discover(self.p)["certificate"]
        for field,change in (("contract",lambda d:d.__setitem__("contract","0")),
                            ("response",lambda d:d["reduced_edges"][0].__setitem__(2,"1/2")),
                            ("extension",lambda d:d["harmonic_extension"][1].__setitem__(0,"1")),
                            ("guard",lambda d:d.__setitem__("assume",True)),
                            ("edge",lambda d:d["reduced_edges"][0].__setitem__(0,"x"))):
            with self.subTest(field=field):
                d=deepcopy(c); change(d); self.assertFalse(m.verify(self.p,d)["accepted"])
                with self.assertRaises(ValueError): m.compile_response(self.p,d)
        for key,value in (("terminals",["s"]),("edges",[["x","t",1],["t","s",1],["x","a",2]])):
            p=deepcopy(self.p); p[key]=value
            self.assertFalse(m.verify(p,c)["accepted"])

    def test_limits_and_guards(self):
        for w in (0,-1,"1/0",True,0.333):
            p=deepcopy(self.p); p["edges"][0][2]=w
            self.assertEqual(m.discover(p)["status"],"open")
        self.assertEqual(m.discover(self.p,budget=1)["status"],"open")
        self.assertEqual(m.discover(problem(["s","a"],["s"],[]))["status"],"open")
        for t in (["s"],["s","t"]):
            p=problem(t,t,[])
            c=m.discover(p)["certificate"]
            self.assertTrue(m.verify(p,c)["accepted"])
            self.assertEqual(m.compile_response(p,c)([5]*len(t))["minimum_energy"],"0")
        p=deepcopy(self.p); p["question"]="second eigenvalue"
        self.assertEqual(m.discover(p)["status"],"open")


if __name__=="__main__":
    unittest.main()

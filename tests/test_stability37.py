import copy
import json
from itertools import combinations
from unittest import TestCase

from logos.stability37 import solve,verify


def graph(kind,n,E):
    return dict(kind=kind,vertices=n,edges=[list(e) for e in E])


def edge_set(rows):
    return {tuple(sorted(e)) for e in rows}


def triangle_ref(n,E):
    out=[]
    for i in range(n):
        for j in range(i+1,n):
            for k in range(j+1,n):
                if {(i,j),(i,k),(j,k)}<=E:
                    out.append((i,j,k))
    return out


def exact_removal(n,E):
    E=sorted(E)
    for number in range(len(E)+1):
        for D in combinations(E,number):
            if not triangle_ref(n,set(E)-set(D)):
                return number
    raise AssertionError("empty graph should be triangle-free")


class Stability37(TestCase):
    def test_mantel_equality_both_parities(self):
        for a,b in ((1,1),(2,3),(3,3),(5,6)):
            d=graph("mantel_stability",a+b,[(i,j) for i in range(a) for j in range(a,a+b)])
            r=solve(d)
            self.assertEqual(r["statistics"]["deficit"],0)
            self.assertEqual(r["statistics"]["edit_count"],0)
            self.assertEqual(verify(d,json.loads(json.dumps(r["certificate"]))),"proved")

    def test_five_cycle_attains_three_times_local_and_global_deficit(self):
        E={(0,1),(1,2),(2,3),(3,4),(0,4)}
        d=graph("mantel_stability",5,sorted(E))
        r=solve(d)
        s=r["statistics"]
        self.assertEqual((s["deficit"],s["local_deficit"],s["internal_edges"],s["missing_cross_edges"]),(1,1,1,2))
        self.assertEqual(s["edit_count"],3)
        costs=[]
        for j in range(1<<5):
            K={(a,b) for a,b in combinations(range(5),2) if ((j>>a)^(j>>b))&1}
            costs.append(len(K^E))
        self.assertEqual(min(costs),3)

    def test_exhaustive_five_vertex_mantel(self):
        U=list(combinations(range(5),2))
        for m in range(1<<len(U)):
            E={e for j,e in enumerate(U) if m>>j&1}
            T=triangle_ref(5,E)
            d=graph("mantel_stability",5,sorted(E))
            r=solve(d)
            if T:
                self.assertEqual(r["obstruction"]["kind"],"triangle_violates_hypothesis")
                self.assertIn(tuple(r["obstruction"]["vertices"]),T)
            else:
                s=r["statistics"]
                K={(x,y) for x,y in U if (x in s["left"])!=(y in s["left"])}
                modified=(E-edge_set(s["remove"]))|edge_set(s["add"])
                self.assertEqual(modified,K)
                self.assertLessEqual(len(K^E),3*(6-len(E)))
                self.assertEqual(verify(d,r["certificate"]),"proved")

    def test_pruned_packing_deletes_shared_triangle_edge(self):
        E={(0,1),(0,2),(1,2),(0,3),(1,3)}
        d=graph("triangle_removal",4,sorted(E))
        r=solve(d)
        s=r["statistics"]
        self.assertEqual((s["triangle_count"],s["packing_size"],s["lower_bound"],s["upper_bound"]),(2,1,1,1))
        self.assertEqual(r["certificate"]["detail"]["delete"],[[0,1]])
        self.assertEqual(verify(d,r["certificate"]),"proved")

    def test_incidence_bound_stronger_than_packing_for_K4(self):
        d=graph("triangle_removal",4,list(combinations(range(4),2)))
        s=solve(d)["statistics"]
        self.assertEqual((s["triangle_count"],s["max_triangle_load"],s["packing_size"]),(4,2,1))
        self.assertEqual(s["lower_bound"],2)
        self.assertEqual(exact_removal(4,edge_set(d["edges"])),2)

    def test_exhaustive_four_vertex_triangle_removal_optimization(self):
        U=list(combinations(range(4),2))
        for m in range(1<<len(U)):
            E={e for j,e in enumerate(U) if m>>j&1}
            d=graph("triangle_removal",4,sorted(E))
            r=solve(d)
            s=r["statistics"]
            D=edge_set(r["certificate"]["detail"]["delete"])
            optimum=exact_removal(4,E)
            self.assertEqual(s["triangle_count"],len(triangle_ref(4,E)))
            self.assertLessEqual(s["lower_bound"],optimum)
            self.assertLessEqual(optimum,s["upper_bound"])
            self.assertLessEqual(s["upper_bound"],3*s["packing_size"])
            self.assertFalse(triangle_ref(4,E-D))

    def test_adversarial_edits_scope_duplicate_packing_and_budget(self):
        d=graph("triangle_removal",4,list(combinations(range(4),2)))
        c=solve(d)["certificate"]
        for bad_detail in [dict(c["detail"],delete=[]),
                           dict(c["detail"],packing=c["detail"]["packing"]*2),
                           dict(c["detail"],statistics=dict(c["detail"]["statistics"],triangle_count=2))]:
            self.assertEqual(verify(d,dict(c,detail=bad_detail)),"rejected")
        self.assertEqual(verify(d,dict(c,scope_key="wrong")),"rejected")
        d=graph("mantel_stability",3,[(0,1),(0,2)])
        c=solve(d)["certificate"]
        self.assertEqual(verify(d,dict(c,detail=dict(c["detail"],max_degree_vertex=1))),"rejected")
        bad=copy.deepcopy(c)
        bad["detail"]["statistics"]["edit_count"]=99
        self.assertEqual(verify(d,bad),"rejected")
        self.assertEqual(solve(d,1)["status"],"open")
        with self.assertRaises(ValueError):
            solve(graph("triangle_removal",3,[(0,1),(1,0)]))

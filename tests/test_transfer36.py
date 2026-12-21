import copy
import json
from itertools import combinations
from unittest import TestCase
from logos.transfer36 import solve,verify


def complex_(n,E,F,queries=()):
    return dict(kind="simplicial_homology_f2",vertices=n,edges=[list(e) for e in E],
                faces=[list(f) for f in F],queries=[list(a) for a in queries])


def triangulation(n,faces):
    return complex_(n,sorted({tuple(sorted(e)) for t in faces for e in combinations(t,2)}),faces)


def independent_betti(d):
    def rank(vectors):
        span={0}
        for v in vectors:
            span|={x^v for x in span}
        return len(span).bit_length()-1
    E=[tuple(e) for e in d["edges"]]
    first=rank((1<<u)|(1<<v) for u,v in E)
    second=rank(sum(1<<E.index(e) for e in combinations(t,2)) for t in d["faces"])
    return [d["vertices"]-first,len(E)-first-second,len(d["faces"])-second]


class HomologyTransfer(TestCase):
    def test_one_triangle_cycle_versus_filling(self):
        E=[(0,1),(1,2),(0,2)]
        Q=[(0,1,2),(0,),()]
        d=complex_(3,E,[],Q)
        r=solve(d)
        self.assertEqual(r["betti"],[1,1,0])
        self.assertEqual([a["status"] for a in r["certificate"]["query_results"]],
                         ["nontrivial","not_cycle","bounds"])
        self.assertEqual(r["certificate"]["query_results"][1]["odd_vertices"],[0,1])
        d["faces"]=[[0,1,2]]
        r=solve(d)
        self.assertEqual(r["betti"],[1,0,0])
        self.assertEqual(r["certificate"]["query_results"][0],dict(status="bounds",faces=[0]))
        self.assertEqual(verify(d,r["certificate"]),"proved")

    def test_tetrahedron_boundary_h2(self):
        d=triangulation(4,list(combinations(range(4),3)))
        r=solve(d)
        self.assertEqual(r["betti"],[1,0,1])
        self.assertEqual(r["euler"],2)
        self.assertEqual(verify(d,json.loads(json.dumps(r["certificate"]))),"proved")

    def test_periodic_torus_nontrivial_horizontal_and_vertical_cycles(self):
        v=lambda x,y:(x%3)+3*(y%3)
        faces=[]
        for x in range(3):
            for y in range(3):
                a,b,c,e=v(x,y),v(x+1,y),v(x+1,y+1),v(x,y+1)
                faces.extend([(a,b,c),(a,c,e)])
        d=triangulation(9,faces)
        d["queries"]=[[d["edges"].index(sorted(pair)) for pair in pairs] for pairs in (
            [(v(x,0),v(x+1,0)) for x in range(3)],
            [(v(0,y),v(0,y+1)) for y in range(3)])]
        r=solve(d)
        self.assertEqual(r["betti"],[1,2,1])
        self.assertEqual(r["euler"],0)
        self.assertTrue(all(a["status"]=="nontrivial" for a in r["certificate"]["query_results"]))
        self.assertEqual(verify(d,r["certificate"]),"proved")

    def test_disconnected_graph_and_zero_boundaries(self):
        d=complex_(5,[(0,1),(2,3)],[],[()])
        self.assertEqual(solve(d)["betti"],[3,0,0])
        self.assertEqual(solve(complex_(3,[],[]))["betti"],[3,0,0])

    def test_exhaustive_four_vertex_complexes_against_direct_span(self):
        edges=list(combinations(range(4),2))
        tris=list(combinations(range(4),3))
        for m in range(1<<len(edges)):
            E=[e for i,e in enumerate(edges) if m>>i&1]
            T=[t for t in tris if set(combinations(t,2))<=set(E)]
            for j in range(1<<len(T)):
                d=complex_(4,E,[t for i,t in enumerate(T) if j>>i&1])
                r=solve(d)
                self.assertEqual(r["betti"],independent_betti(d))
                self.assertEqual(verify(d,r["certificate"]),"proved")

    def test_scope_and_orthogonality_are_checked_not_assumed(self):
        d=triangulation(4,list(combinations(range(4),3)))
        d["queries"]=[[d["edges"].index(list(e)) for e in combinations((0,1,2),2)]]
        c=solve(d)["certificate"]
        self.assertEqual(verify(d,dict(c,scope_key="forged")),"rejected")
        for k,replacement in [
            ("betti",[1,1,0]),("cycles",[0]*len(c["cycles"])),
            ("dual",[0]*len(c["dual"])),("query_results",[dict(status="nontrivial",cocycle=1)])
        ]:
            b=copy.deepcopy(c)
            b[k]=replacement
            self.assertEqual(verify(d,b),"rejected")
        self.assertEqual(solve(d,1)["status"],"open")

    def test_non_closed_or_duplicate_simplicial_input_rejected(self):
        with self.assertRaises(ValueError):
            solve(complex_(3,[(0,1),(1,2)],[(0,1,2)]))
        with self.assertRaises(ValueError):
            solve(complex_(3,[(0,1),(1,0)],[]))

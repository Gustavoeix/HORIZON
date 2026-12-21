import copy
import json
from itertools import product
from unittest import TestCase

from logos.methods35 import solve,verify


def square(policy="proper",q=3,quota=None):
    return dict(kind="graph_orbits",vertices=4,
                edges=[[0,1],[1,2],[2,3],[0,3]],policy=policy,colors=q,quota=quota,
                generators=[[1,2,3,0],[0,3,2,1]])


def repeated(weight):
    return dict(kind="weighted_second_moment_cover",universe_size=3,
                sets=[[0]]*10+[[1,2]],weights=[1]*10+[weight])


class Methods35(TestCase):
    def test_proper_colorings_graph_to_orbit_transfer(self):
        d=square()
        r=solve(d)
        c=json.loads(json.dumps(r["certificate"]))
        self.assertEqual(c["detail"]["orbit_count"],6)
        self.assertEqual(len(c["detail"]["action"]),8)
        self.assertEqual(c["detail"]["action"][0]["fixed"],18)
        self.assertEqual(verify(d,c),"proved")

    def test_independent_sets_use_weighted_cycle_sizes(self):
        d=square("independent",2,[2,2])
        c=solve(d)["certificate"]
        self.assertEqual(c["detail"]["orbit_count"],1)
        self.assertEqual(c["detail"]["action"][0]["fixed"],2)
        outcomes={tuple(g["permutation"]):g["fixed"] for g in c["detail"]["action"]}
        self.assertEqual(outcomes[(2,3,0,1)],2)
        self.assertEqual(outcomes[(1,2,3,0)],0)
        self.assertEqual(verify(d,c),"proved")

    def test_independent_orbits_against_explicit_rotation_canonicalization(self):
        for n in range(3,8):
            for s in range(1,n//2+1):
                E=sorted({tuple(sorted((a,(a+s)%n))) for a in range(n)})
                edges=[list(e) for e in E]
                for marks in range(n+1):
                    d=dict(kind="graph_orbits",vertices=n,edges=edges,policy="independent",
                           colors=2,quota=[n-marks,marks],generators=[list(range(1,n))+[0]])
                    reps={min(x[i:]+x[:i] for i in range(n)) for x in product(range(2),repeat=n)
                          if sum(x)==marks and not any(x[a]*x[b] for a,b in E)}
                    self.assertEqual(solve(d)["certificate"]["detail"]["orbit_count"],len(reps))

    def test_bad_automorphism_exhibits_an_edge_counterexample(self):
        d=square()
        d["generators"]=[[1,0,2,3]]
        r=solve(d)
        self.assertEqual(r["status"],"open")
        e=r["obstruction"]
        self.assertEqual(e["kind"],"generator_not_graph_automorphism")
        self.assertIn(e["edge"],d["edges"])
        self.assertNotIn(e["image"],d["edges"])
        self.assertNotIn("certificate",r)

    def test_large_group_returns_open_not_a_subgroup_count(self):
        d=dict(kind="graph_orbits",vertices=6,edges=[],policy="independent",colors=2,
               quota=None,generators=[[1,2,3,4,5,0],[1,0,2,3,4,5]])
        r=solve(d)
        self.assertEqual(r["status"],"open")
        self.assertIn("group cap",r["obligations"][0])

    def test_scope_forgery_lies_and_subgroups(self):
        d=square()
        c=solve(d)["certificate"]
        bad=copy.deepcopy(c)
        bad["detail"]["action"]=bad["detail"]["action"][:1]
        bad["detail"]["orbit_count"]=18
        self.assertEqual(verify(d,bad),"rejected")
        bad=copy.deepcopy(c)
        bad["detail"]["action"][0]["fixed"]+=8
        bad["detail"]["orbit_count"]+=1
        self.assertEqual(verify(d,bad),"rejected")
        self.assertEqual(verify(d,dict(c,scope_key="other")),"rejected")
        self.assertEqual(solve(d,1)["status"],"open")

    def test_second_moment_overlap_compiles_to_coverage(self):
        one,weighted=solve(repeated(1)),solve(repeated(10))
        self.assertEqual(one["certificate"]["detail"],dict(first_moment=12,second_moment=102,lower_bound=2))
        self.assertEqual(weighted["certificate"]["detail"],dict(first_moment=30,second_moment=300,lower_bound=3))
        self.assertEqual(verify(repeated(10),weighted["certificate"]),"proved")
        c=copy.deepcopy(weighted["certificate"])
        c["detail"]["lower_bound"]=4
        self.assertEqual(verify(repeated(10),c),"rejected")

    def test_zero_weight_or_empty_coverage(self):
        d=dict(kind="weighted_second_moment_cover",universe_size=3,sets=[[],[0,1]],weights=[1,0])
        r=solve(d)
        self.assertEqual(r["certificate"]["detail"]["lower_bound"],0)
        self.assertEqual(verify(d,r["certificate"]),"proved")

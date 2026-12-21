import copy
import json
from fractions import Fraction
from itertools import permutations
from unittest import TestCase

from logos.dirichlet_transfer import solve,verify


def model(n, edges, boundary, permutation, kind="resistor_network", target_boundary=None):
    a = [[0]*n for _ in range(n)]
    for u,v,w in edges:
        a[u][v] = a[v][u] = w
    # Self-loop probability differs from zero; it must drop out of conductance.
    m = [sum(row)+k+1 for k,row in enumerate(a)]
    P = [[[x if i!=j else i+1,m[i]] for j,x in enumerate(row)] for i,row in enumerate(a)]
    if target_boundary is None:
        target_boundary = [permutation[i] for i in boundary]
    return dict(kind="reversible_dirichlet_transport",
                source=dict(kind="reversible_chain",transition=P,measure=m,boundary=boundary),
                target=dict(kind=kind,claim="unique_boundary_extension",vertices=n,
                            edges=[[permutation[u],permutation[v],w] for u,v,w in edges],
                            boundary=target_boundary))


def path_case():
    return model(3,[(0,1,1),(1,2,3)],[0,2],[2,0,1],target_boundary=[1,2])


class DirichletTransfer(TestCase):
    def test_resistor_path_boundary_order_and_self_loops(self):
        d = path_case()
        r = solve(d)
        self.assertEqual(r["status"],"proved")
        c = json.loads(json.dumps(r["certificate"]))
        self.assertEqual(c["correspondence"],[2,0,1])
        self.assertEqual(c["operator"],[[[3,4],[1,4]],[1,0],[0,1]])
        self.assertEqual(verify(d,c),"proved")

    def test_spring_network_cyclic_branch_and_three_formal_inputs(self):
        d = model(5,[(0,1,2),(1,2,3),(0,3,1),(2,3,1),(3,4,4),(1,3,2)],
                  [0,2,4],[4,2,3,0,1],kind="spring_equilibrium",target_boundary=[1,4,3])
        c = solve(d)["certificate"]
        self.assertEqual(c["operator"][0],[[7,13],[11,52],[1,4]])
        self.assertEqual(c["operator"][2],[[2,13],[9,26],[1,2]])
        self.assertEqual(verify(d,c),"proved")

    def test_disconnected_but_all_components_anchored(self):
        d = model(5,[(0,1,2),(2,3,4)],[0,2,4],[4,0,2,1,3])
        c = solve(d)["certificate"]
        self.assertEqual(c["operator"],[[1,0,0],[0,1,0],[0,1,0],[0,0,1],[1,0,0]])
        self.assertEqual(verify(d,c),"proved")

    def test_reversible_claim_is_an_obligation_not_an_assumption(self):
        d = path_case()
        d["source"]["transition"][1] = [[1,12],[1,3],[7,12]]
        failure = solve(d)
        self.assertEqual(failure["status"],"open")
        self.assertIn("source satisfies detailed balance",failure["obligations"])
        self.assertNotIn("certificate",failure)

    def test_anchoring_is_necessary_for_requested_uniqueness(self):
        d = model(4,[(0,1,2),(2,3,4)],[0],[0,1,2,3])
        a = solve(d)
        self.assertEqual(a["status"],"open")
        self.assertIn("every target component touches the boundary",a["obligations"])

    def test_no_conductance_match_is_not_no_theorem(self):
        d = path_case()
        d["target"]["edges"][0][2] = 4
        failure = solve(d)
        self.assertEqual(failure["status"],"open")
        self.assertIn("correspondence",failure["obligations"][0])
        self.assertNotIn("certificate",failure)

    def test_independent_original_math_and_scope_checker(self):
        from logos.morphe import key
        d = path_case()
        c = solve(d)["certificate"]
        fake = copy.deepcopy(c)
        fake["operator"][0] = [[1,2],[1,2]]  # still normalized, but not harmonic.
        self.assertEqual(verify(d,fake),"rejected")
        self.assertEqual(verify(d,dict(c,correspondence=[True,0,2])),"rejected")
        self.assertEqual(verify(d,dict(c,correspondence=[1,0,2])),"rejected")
        e = copy.deepcopy(d)
        e["target"]["edges"][0][2] *= 2
        self.assertEqual(verify(e,c),"rejected")
        self.assertEqual(verify(e,dict(c,scope_key=key(e))),"rejected")

    def test_budget_returns_insufficient_obligation(self):
        d = path_case()
        a = solve(d)
        self.assertEqual(solve(d,a["work"])["certificate"],a["certificate"])
        self.assertEqual(solve(d,a["work"]-1)["status"],"open")
        self.assertEqual(solve(d,1)["status"],"open")

    def test_relabelings_exact_formula(self):
        for f in permutations(range(4)):
            for w in range(1,5):
                d = model(4,[(0,1,1),(1,2,2),(2,3,w)],[0,3],list(f))
                c = solve(d)["certificate"]
                row = c["operator"][f[1]]
                right_influence = Fraction(1)/(Fraction(1)+Fraction(1,2)+Fraction(1,w))
                got = Fraction(row[1]) if type(row[1]) is int else Fraction(*row[1])
                self.assertEqual(got,right_influence)
                self.assertEqual(verify(d,c),"proved")


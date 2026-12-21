"""Check discovery, direction of reduction, exact lifting and rejection of false evidence."""
import copy
from fractions import Fraction
from itertools import combinations
import unittest

from frontier.forge.reformulation import reformulate, verify_reformulation, lift_reformulation, verify_lift


def region():
    # 0 <= x <= k, k <= y <= n - 1; two redundant inequalities are
    # supplied deliberately before the tight ones.
    return {"kind":"lattice_slice_count","dimensions":["x","y"],"facets":[
        {"axis":"x","coeff":[1,0,-1,-1]}, {"axis":"x","coeff":[-1,0,0,0]},
        {"axis":"x","coeff":[1,-1,0,0]}, {"axis":"y","coeff":[-1,0,0,0]},
        {"axis":"y","coeff":[-1,1,0,0]}, {"axis":"y","coeff":[1,0,-1,-1]}]}


F = [["-1/3",[3,0]],["1/2",[2,1]],["1/2",[1,1]],["1/3",[1,0]]]


class LatticeReformulation(unittest.TestCase):
    def test_equal_objective_and_sufficient_witness(self):
        p=region()
        r=reformulate(p)
        self.assertTrue(verify_reformulation(p,r))
        self.assertEqual(r["relation"],"equivalence")
        self.assertEqual(r["target_relation"],"sufficient")
        self.assertEqual([x["upper"] for x in r["certificate"]["active"]],[2,5])
        g=lift_reformulation(p,r,F)
        self.assertTrue(verify_lift(p,r,g))
        for n in range(17):
            self.assertEqual(sum(Fraction(c)*n**j for c,(j,) in g["result"]["terms"]),
                             sum(1 for k in range(n) for x in range(k+1) for y in range(k,n)))
        self.assertEqual(g["result"]["terms"],[["1/3",[1]],["1/2",[2]],["1/6",[3]]])

    def test_tamper_fiber_target_and_final(self):
        p=region(); r=reformulate(p); g=lift_reformulation(p,r,F)
        for change in ("target","active","direction"):
            t=copy.deepcopy(r)
            if change=="target": t["target"]["terms"][0][0]="9"
            if change=="active": t["certificate"]["active"][0]["upper"]=0
            if change=="direction": t["target_relation"]="equivalence"
            self.assertFalse(verify_reformulation(p,t))
        self.assertFalse(verify_lift(dict(p,randomized=True),r,g))
        g["result"]["terms"][0][0]="2/3"
        self.assertFalse(verify_lift(p,r,g))
        self.assertEqual(lift_reformulation(p,r,F[1:])["status"],"open")

    def test_no_global_envelope_and_zero_width(self):
        p={"kind":"lattice_slice_count","dimensions":["z"],"facets":[
            {"axis":"z","coeff":[1,-1,0,0]}, {"axis":"z","coeff":[1,1,-1,0]},
            {"axis":"z","coeff":[-1,0,0,0]}]}
        self.assertEqual(reformulate(p)["status"],"open")
        p["facets"]=[{"axis":"z","coeff":[-1,0,0,0]},
                     {"axis":"z","coeff":[1,0,0,-1]}]
        r=reformulate(p)
        self.assertTrue(verify_reformulation(p,r))
        self.assertTrue(verify_lift(p,r,lift_reformulation(p,r,[])))
        p["facets"][1]["coeff"][-1]=-2
        self.assertEqual(reformulate(p)["status"],"open")

    def test_interpolation_degree_and_domain_are_checked(self):
        p=region(); r=reformulate(p)
        f=F+[["1",[0,10]]]
        self.assertEqual(lift_reformulation(p,r,f)["status"],"open")
        self.assertEqual(reformulate(dict(p,n_min=12))["status"],"open")
        self.assertEqual(reformulate(p,budget=0)["status"],"open")


class LineReformulation(unittest.TestCase):
    def test_discover_hidden_rook_structure_from_nonbinary_supports(self):
        # Distinct intersections for every pair of attacking rooks; the input
        # supports do not encode rows and columns as individual ground labels.
        pos=[(i,j) for i in range(4) for j in range(6)]
        rows=[[f"private-{i}"] for i in range(len(pos))]
        for i,j in combinations(range(len(pos)),2):
            if any(a==b for a,b in zip(pos[i],pos[j])):
                rows[i].append(f"{i}/{j}"); rows[j].append(f"{i}/{j}")
        p={"kind":"set_packing","sets":rows}
        r=reformulate(p)
        self.assertEqual(r["method"],"discovered_bipartite_line_graph")
        self.assertEqual(r["result"],{"lower":4,"upper":4})
        self.assertTrue(verify_reformulation(p,r))
        q=copy.deepcopy(r);q["certificate"]["incidence"][0]=q["certificate"]["incidence"][1]
        self.assertFalse(verify_reformulation(p,q))

    def test_exhaustive_crosscheck_through_five(self):
        for n in range(6):
            all_edges=list(combinations(range(n),2))
            for mask in range(1<<len(all_edges)):
                edges=[e for j,e in enumerate(all_edges) if mask>>j & 1]
                p={"kind":"independent_set","order":n,"edges":edges}
                r=reformulate(p)
                self.assertTrue(verify_reformulation(p,r),(p,r))
                opt=max(s.bit_count() for s in range(1<<n)
                        if all((s>>i & 1)==0 or (s>>j & 1)==0 for i,j in edges))
                self.assertLessEqual(r["result"]["lower"],opt)
                self.assertGreaterEqual(r["result"]["upper"],opt)
                if r["status"]=="verified": self.assertEqual(r["result"]["lower"],opt)

    def test_nonbipartite_root_not_promoted(self):
        c5={"kind":"independent_set","order":5,"edges":[[i,(i+1)%5] for i in range(5)]}
        r=reformulate(c5)
        self.assertEqual((r["status"],r["method"]),("bounds","clique_partition_bounds"))
        self.assertTrue(verify_reformulation(c5,r))
        r["status"]="verified";self.assertFalse(verify_reformulation(c5,r))
        self.assertEqual(reformulate(c5,budget=3)["status"],"open")

    def test_labels_empties_mutation(self):
        p={"kind":"set_packing","sets":[[],[],["a"],["b"],["a"]]}
        r=reformulate(p)
        self.assertTrue(verify_reformulation(p,r));self.assertEqual(r["result"]["lower"],4)
        r["certificate"]["classes"]=[[0,1,2,3,4]]
        self.assertFalse(verify_reformulation(p,r))
        for p in ({"kind":"independent_set","order":3,"edges":[[1,0],[0,1]]},
                  {"kind":"independent_set","order":True,"edges":[]},
                  {"kind":"set_packing","sets":[[1,1]]}):
            self.assertEqual(reformulate(p)["status"],"open")


class OrderReformulation(unittest.TestCase):
    def test_pivot_and_original_semantics(self):
        from frontier.forge.reformulation import reduce_poset, verify_poset
        from itertools import product
        # Neither element 0 nor the supplied edge set encodes a separator directly.
        p={"kind":"poset_order_count","order":5,"relations":[[0,2],[1,2],[2,3],[2,4],[0,3],[1,4]]}
        q=reduce_poset(p)
        self.assertTrue(verify_poset(p,q))
        self.assertEqual(q["certificate"]["pivot"],2)
        r=reformulate(q["target"])
        self.assertTrue(verify_reformulation(q["target"],r))
        for n in range(5):
            actual=sum(all(row[i]<=row[j] for i,j in p["relations"])
                       for row in product(range(n),repeat=5))
            self.assertEqual(actual,sum((k+1)**2*(n-k)**2 for k in range(n)))
        forged=copy.deepcopy(q);forged["target"]["facets"].pop()
        self.assertFalse(verify_poset(p,forged))
        forged=copy.deepcopy(q);forged["certificate"]["pivot"]=1
        self.assertFalse(verify_poset(p,forged))

    def test_no_star_or_strengthened_order(self):
        from frontier.forge.reformulation import reduce_poset, verify_poset
        p={"kind":"poset_order_count","order":4,"relations":[[0,2],[0,3],[1,2],[1,3]]}
        self.assertEqual(reduce_poset(p)["status"],"open")
        q={"kind":"poset_order_count","order":3,"relations":[]}
        qr=reduce_poset(q);self.assertTrue(verify_poset(q,qr))
        self.assertFalse(verify_poset(dict(q,relations=[[0,1]]),qr))
        self.assertEqual(reduce_poset(dict(q,relations=[[0,1],[1,0]]))["status"],"open")

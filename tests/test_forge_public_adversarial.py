"""Public proof boundary, nonsynthetic oracle checks (not host benchmarks)."""
import copy
from fractions import Fraction
from itertools import product
from math import comb, prod
from random import Random
import tempfile
import unittest

from frontier.harness import invoke
from frontier.forge.engine import research, verify
from frontier.forge.benchmark import _data


def eval_poly(rows, point):
    return sum((Fraction(c)*prod(x**i for x,i in zip(point,es)) for c,es in rows), Fraction())


class IndependentCrosschecks(unittest.TestCase):
    def test_weighted_moments_by_direct_sum(self):
        _,hold,_=_data()
        for family,_,g in hold:
            if family!="binomial_weighted_moment": continue
            r=research(g)
            self.assertEqual(r["status"],"verified")
            cert=r["certificate"]
            j,m=g["variables"].index("k"),g["variables"].index("n")
            for n,a in product(range(9),[-3,0,5]):
                x=[a]*len(g["variables"]); x[m]=n
                true=0
                for k in range(n+1):
                    x[j]=k
                    true+=comb(n,k)*eval_poly(g["terms"],x)
                self.assertEqual(true,2**n*eval_poly(cert["remainder"],x))
            for d in ("quotient","remainder"):
                forged=copy.deepcopy(cert)
                forged[d].append([1,[0]*len(g["variables"])])
                self.assertFalse(verify(g,forged)["accepted"])
    def test_lattice_counts_with_literal_inequalities(self):
        _,hold,_=_data()
        for family,_,g in hold:
            if family!="affine_fiber_count": continue
            r=research(g); self.assertEqual(r["status"],"verified")
            for n in range(7):
                count=0
                for k in range(n):
                    sub=1
                    for ax in g["dimensions"]:
                        fs=[f["coeff"] for f in g["facets"] if f["axis"]==ax]
                        # These fixtures have small integral endpoints. Derive an
                        # inclusive brute-force box from every affine boundary.
                        box=1+max(abs(d-b*k-c*n) for _,b,c,d in fs)
                        sub*=sum(all(a*x+b*k+c*n<=d for a,b,c,d in fs)
                                 for x in range(-box,box+1))
                    count+=sub
                self.assertEqual(eval_poly(r["result"]["terms"],[n]),count)
    def test_seeded_rational_forcings_and_corruptions(self):
        rng=Random(1397)
        for _ in range(40):
            g={"kind":"polynomial_antidifference","variables":["k","p"],"index":"k","terms":[
                [f'{rng.randrange(-8,9)}/{rng.randrange(1,6)}',[rng.randrange(0,5),rng.randrange(0,3)]] for _ in range(4)]}
            r=research(g); self.assertEqual(r["status"],"verified")
            c=r["certificate"]
            for p,k in ((-3,0),(3,5),(-2,9)):
                true=sum(eval_poly(g["terms"],[i,p]) for i in range(k))
                self.assertEqual(eval_poly(c["primitive"],[k,p]),true)
            mut=copy.deepcopy(c); mut["primitive"].append(["1",[1,0]])
            self.assertFalse(verify(g,mut)["accepted"])
    def test_public_packets_and_rejected_evaluation_learning(self):
        _,hold,_=_data(); g=hold[0][2]; g2=hold[1][2]
        with tempfile.TemporaryDirectory() as td:
            cmd=lambda name,p:invoke("FRONTIER "+name,p,root=td)
            r=cmd("RESEARCH",dict(forge=g,budget=5000,mission="check"))
            self.assertEqual(r["status"],"verified")
            self.assertTrue(cmd("VERIFY",dict(forge=g,certificate=r["certificate"]))["accepted"])
            self.assertFalse(cmd("VERIFY",dict(forge=g2,certificate=r["certificate"]))["accepted"])
            self.assertFalse(cmd("VERIFY",dict(forge=g,certificate={"status":"verified"}))["accepted"])
            with self.assertRaises((ValueError,PermissionError)):
                cmd("RESEARCH",dict(forge=g,learn=True,evaluation=True))
            x=cmd("RESEARCH",dict(forge=g,budget=1,evaluation=True,mission="held-out"))
            self.assertEqual(x["status"],"open")
            self.assertLessEqual(x["work"],1)
            self.assertEqual(cmd("STATUS",dict(engine="forge",mission="held-out"))["status"],"not_started")

class OrderMapControls(unittest.TestCase):
    def test_comparison_closure_and_lift(self):
        g={"kind":"poset_order_count","order":4,"relations":[[0,1],[2,1],[1,3],[0,3]]}
        r=research(g); self.assertEqual(r["status"],"verified")
        for n in range(5):
            exact=sum(all(row[i]<=row[j] for i,j in g["relations"]) for row in product(range(n),repeat=4))
            self.assertEqual(eval_poly(r["result"]["terms"],[n]),exact)
        c=copy.deepcopy(r["certificate"])
        c["reformulation"]["certificate"]["axes"].reverse()
        self.assertFalse(verify(g,c)["accepted"])
        # An added order relation is not a harmless change of vertex labels.
        self.assertFalse(verify({**g,"relations":[*g["relations"],[0,2]]},r["certificate"])["accepted"])
        # Disconnected cover components have no common star pivot.
        u={"kind":"poset_order_count","order":4,"relations":[[0,1],[2,3]]}
        self.assertEqual(research(u)["status"],"open")

class DenseGraphCommonNeighbors(unittest.TestCase):
    def test_original_parameter_audit(self):
        from frontier.forge.specialization import solve_specialized
        from frontier.forge.proof import verify_packet
        # Every simple graph above the edge threshold is checked, including
        # non-regular examples; no choice of a single graph can prove this.
        for a,b,m,r,k,u in ((3,3,7,2,2,2),(4,3,11,2,2,3),
                            (4,3,9,3,1,3),(2,2,0,2,2,2),(3,3,9,2,3,3)):
            g=dict(kind='bipartite_common_neighborhood',left=a,right=b,edges_at_least=m,
                   subset_arity=r,neighbors_at_least=k,target=u)
            c=solve_specialized(g,budget=1000)["certificate"]
            v=verify_packet(g,c)
            self.assertTrue(v["accepted"],v)
            self.assertEqual(v["qualifying_graphs_independently_tested"],sum(comb(a*b,j) for j in range(m,a*b+1)))
            self.assertFalse(verify_packet(g,c|{"lower":a+1})["accepted"])
    def test_large_uniform_result_is_lower_bound(self):
        from frontier.forge.specialization import solve_specialized
        from frontier.forge.proof import verify_packet
        g=dict(kind='bipartite_common_neighborhood',left=32,right=32,edges_at_least=900,
               subset_arity=2,neighbors_at_least=4,target=12)
        r=solve_specialized(g,budget=5000); c=r["certificate"]
        self.assertTrue(verify_packet(g,c)["accepted"])
        self.assertTrue(c["proves_target"]); self.assertLess(c["lower"],32)
        self.assertFalse(verify_packet(g|{"edges_at_least":400},c)["accepted"])

class FiniteOrderInventory(unittest.TestCase):
    def test_all_dag_edge_sets_on_four_topologically_ordered_points(self):
        from itertools import combinations
        # Positive results get an independent enumeration of maps for n<=4;
        # unsupported orders may be open and are *not* considered refuted.
        edges=list(combinations(range(4),2))
        accepted=0; opened=0
        for bits in range(1<<len(edges)):
            rel=[list(e) for i,e in enumerate(edges) if bits>>i&1]
            g=dict(kind="poset_order_count",order=4,relations=rel)
            r=research(g)
            if r["status"]=="open":
                opened+=1; continue
            self.assertEqual(r["status"],"verified")
            self.assertTrue(verify(g,r["certificate"])["accepted"])
            accepted+=1
            for n in range(5):
                true=sum(all(v[i]<=v[j] for i,j in rel) for v in product(range(n),repeat=4))
                self.assertEqual(eval_poly(r["result"]["terms"],[n]),true)
        self.assertGreater(accepted,0); self.assertGreater(opened,0)

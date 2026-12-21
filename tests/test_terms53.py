"""Checked proof-producing, non-linear term-algebra synthesis and transfer."""
import unittest
from copy import deepcopy
from itertools import product
from random import Random
from frontier.forge.terms53 import solve,verify,interpret_program


def op(k, t):
    return {"arity":k, "table":list(t)}


def nand_lift():
    # Decorated Boolean syntax: leaf values and an irrelevant size residue;
    # a NAND gate is nonlinear, asymmetric on the unused residue coordinate.
    def join(x,y):
        return 3*(1-(x//3)*(y//3))+(x+2*y+1)%3
    return {"states":6,"observe":["F"]*3+["T"]*3,
            "operations":{"p":op(0,[0]),"q":op(0,[3]),
                          "nand":op(2,[join(x,y) for x,y in product(range(6),repeat=2)])}}


def height():
    # Non-Boolean tree height, saturated at two. Observable is 'tall or not'.
    return {"states":3,"observe":["short","short","tall"],
            "operations":{"leaf":op(0,[0]),"fork":op(2,[min(2,1+max(i,j)) for i,j in product(range(3),repeat=2)])}}


def synthesis(a): return {"kind":"finite_term_synthesis","algebra":a}
def equality(a,b): return {"kind":"finite_term_equivalence","left":a,"right":b}


class TermAlgebras(unittest.TestCase):
    def test_nonlinear_syntax_minimized_and_transferred(self):
        a=nand_lift(); p=synthesis(a); r=solve(p)
        self.assertEqual(r["status"],"verified")
        c=r["certificate"]; self.assertEqual(c["program"]["states"],2)
        self.assertEqual(len(c["ground"]),6)
        self.assertEqual(verify(p,c),{"accepted":True,"polarity":"proof"})
        eq=equality(a,c["program"]); rr=solve(eq)
        self.assertEqual(rr["status"],"verified")
        self.assertTrue(verify(eq,rr["certificate"])["accepted"])
        # DAG with 2**500 occurrences as a fully expanded term. Not enumerated.
        nodes=[["q",[]]]+[["nand",[i,i]] for i in range(500)]
        self.assertEqual(interpret_program(c["program"],nodes),"T")
        self.assertEqual(interpret_program(a,nodes),interpret_program(c["program"],nodes))

    def test_minimality_is_not_just_output_partition(self):
        a=height(); p=synthesis(a); c=solve(p)["certificate"]
        self.assertEqual(c["program"]["states"],3)
        # If a sound but uncompressed 6-state NAND fold is submitted, reject it.
        a=nand_lift(); p=synthesis(a); c=solve(p)["certificate"]
        c["program"]=deepcopy(a); c["projection"]=list(range(6))
        fail=verify(p,c)
        self.assertFalse(fail["accepted"]); self.assertIn("not minimal",fail["reason"])

    def test_witness_requires_distinct_left_and_right_children(self):
        base={"states":3,"observe":["a","a","b"],"operations":{
            "x":op(0,[0]),"y":op(0,[1]),"f":op(2,[0,2,0,0,0,0,0,0,0])}}
        changed=deepcopy(base); changed["operations"]["f"]["table"][1]=0
        q=equality(base,changed); r=solve(q)
        self.assertEqual(r["status"],"refuted")
        c=r["certificate"]; self.assertEqual(verify(q,c)["polarity"],"refutation")
        self.assertEqual(interpret_program(base,c["nodes"],c["root"]),"b")
        self.assertEqual(interpret_program(changed,c["nodes"],c["root"]),"a")
        c["root"]=0
        self.assertFalse(verify(q,c)["accepted"])

    def test_reachability_is_from_closed_ground_terms(self):
        a={"states":4,"observe":["g","r","r","z"],
           "operations":{"unit":op(0,[2]),"next":op(1,[0,2,1,3])}}
        p=synthesis(a); c=solve(p)["certificate"]
        self.assertEqual(c["projection"],[None,0,0,None]); self.assertEqual(c["program"]["states"],1)
        c2=deepcopy(c); c2["ground"][1]=c2["ground"][0]
        self.assertFalse(verify(p,c2)["accepted"])
        c2=deepcopy(c); c2["projection"][1]=None; c2["ground"].pop()
        self.assertFalse(verify(p,c2)["accepted"])

    def test_tamper_observations_source_projection_and_relation(self):
        a=height(); p=synthesis(a); c=solve(p)["certificate"]
        for change in (lambda z:z.update(source="not-bound"),lambda z:z["program"]["observe"].__setitem__(0,"tall"),
                       lambda z:z["program"]["operations"]["fork"]["table"].__setitem__(0,0),
                       lambda z:z["projection"].__setitem__(0,True),lambda z:z["ground"].__setitem__(0,["leaf",[0]])):
            corrupt=deepcopy(c); change(corrupt)
            self.assertFalse(verify(p,corrupt)["accepted"])
        q=equality(a,deepcopy(a)); e=solve(q)["certificate"]; e["pairs"].pop()
        self.assertFalse(verify(q,e)["accepted"])

    def test_malformed_unsupported_budget_and_symbol_changes_are_open(self):
        a=height(); p=synthesis(a)
        for bad in (0,1,2):
            r=solve(p,budget=bad); self.assertEqual((r["status"],r["work"]),("open",bad))
            self.assertNotIn("certificate",r)
        for mutate in (lambda u:u.update(assume=True),lambda u:u["algebra"].update(states=True),
                lambda u:u["algebra"]["operations"]["fork"]["table"].append(0),lambda u:u["algebra"]["operations"].pop("leaf")):
            q=deepcopy(p); mutate(q); self.assertEqual(solve(q)["status"],"open")
        b=deepcopy(a); b["operations"]["terminal"]=b["operations"].pop("leaf")
        self.assertEqual(solve(equality(a,b))["status"],"open")
        self.assertFalse(verify(p,None)["accepted"])

    def test_property_random_branching_algebras_against_term_oracle(self):
        # Independent finite control: all terms spanning depth <= 3 via pair sets.
        rng=Random(70167)
        for _ in range(40):
            n=rng.randrange(2,6)
            a={"states":n,"observe":[str(rng.randrange(2)) for i in range(n)],
               "operations":{"u":op(0,[0]),"v":op(0,[1]),"f":op(2,[rng.randrange(n) for i in range(n*n)])}}
            p=synthesis(a); c=solve(p)["certificate"]; b=c["program"]
            seen={(0,b["operations"]["u"]["table"][0]),(1,b["operations"]["v"]["table"][0])}
            for depth in range(3):
                seen |= {(a["operations"]["f"]["table"][i*n+k],b["operations"]["f"]["table"][j*b["states"]+h])
                         for (i,j),(k,h) in product(seen,repeat=2)}
            self.assertTrue(all(a["observe"][i]==b["observe"][j] for i,j in seen))
            self.assertTrue(verify(p,c)["accepted"])
            # Independent canonical transfer vs an alternate machine whose table is perturbed.
            d=deepcopy(a); d["operations"]["f"]["table"][rng.randrange(n*n)] = rng.randrange(n)
            eq=equality(a,d); rr=solve(eq)
            self.assertIn(rr["status"],("verified","refuted")); self.assertTrue(verify(eq,rr["certificate"])["accepted"])
            if rr["status"]=="refuted":
                z=rr["certificate"]
                self.assertNotEqual(interpret_program(a,z["nodes"],z["root"]),interpret_program(d,z["nodes"],z["root"]))

class TransferBetweenTreeOptimizers(unittest.TestCase):
    def test_matching_and_cover_all_trees_at_three_and_external_brute_oracle(self):
        from examples.term53_tree_duality import tree_duality
        from functools import lru_cache
        eq=tree_duality(); r=solve(eq)
        self.assertEqual(r["status"],"verified")
        self.assertTrue(verify(eq,r["certificate"])["accepted"])
        left,right=eq["left"],eq["right"]
        for source in (left,right):
            tiny=solve(synthesis(source))["certificate"]["program"]
            self.assertLess(tiny["states"],source["states"])
            self.assertEqual(solve(equality(tiny,right))["status"],"verified")
        @lru_cache(None)
        def trees(n):
            if n==1: return ((),)
            unary=[(t,) for t in trees(n-1)]
            binary=[(u,v) for i in range(1,n-1) for u in trees(i) for v in trees(n-1-i)]
            return tuple(unary+binary)
        count=0
        for n in range(1,8):
            for t in trees(n):
                nodes=[]; edges=[]
                def visit(t):
                    children=[visit(c) for c in t]
                    i=len(nodes); nodes.append([("leaf","branch","fork")[len(t)],children])
                    edges.extend((j,i) for j in children)
                    return i
                visit(t)
                cover=min(mask.bit_count() for mask in range(1<<n)
                          if all(mask>>i&1 or mask>>j&1 for i,j in edges))
                match=0
                for mask in range(1<<len(edges)):
                    endpoints=[v for k,e in enumerate(edges) if mask>>k&1 for v in e]
                    if len(set(endpoints))==len(endpoints): match=max(match,len(endpoints)//2)
                self.assertEqual(interpret_program(left,nodes),str(min(match,3)))
                self.assertEqual(interpret_program(right,nodes),str(min(cover,3)))
                count+=1
        self.assertEqual(count,89)

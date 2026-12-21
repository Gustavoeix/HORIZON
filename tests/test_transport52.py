import copy
import unittest
from itertools import product
from fractions import Fraction as F
from random import Random
from frontier.forge.transport52 import discover_transport,verify_transport,transfer_equal,verify_equal,discover_actions,verify_actions


def trajectory(T,x,H,steps):
    for _ in range(steps):
        yield [sum(F(a)*b for a,b in zip(r,x)) for r in H]
        x=[sum(F(a)*b for a,b in zip(r,x)) for r in T]


def out(T,x,H):
    return dict(matrix=T,initial=x,observables=H)


def domino_strip():
    # Partial column masks: set bits were filled from the previous column.
    # Enumerate either a vertical domino or a horizontal domino into next column.
    a=[[0]*4 for i in range(4)]
    for old in range(4):
        def fill(mask,nxt):
            if mask==3: a[nxt][old]+=1; return
            bit=1 if not mask&1 else 2
            fill(mask|bit,nxt|bit)
            if not mask: fill(3,nxt)
        fill(old,0)
    return out(a,[1,0,0,0],[[1,0,0,0]])


def paired_words():
    # DFA reads a binary word; recognizes concatenations of 0 and 11.
    trans=[(0,1),(2,0),(2,2)]
    a=[[0]*3 for i in range(3)]
    for u,successors in enumerate(trans):
        for v in successors:a[v][u]+=1
    return out(a,[1,0,0],[[1,0,0]])


class TestTransport(unittest.TestCase):
    def test_minimal_signed_observation_and_replay(self):
        t=[[2,1,0],[0,2,0],[0,0,4]]; h=[[1,-1,0],[2,-2,0]]; x=[2,1,9]
        r=discover_transport(t,x,h)
        self.assertEqual((r["status"],r["quotient_dimension"]),("verified",2))
        c=r["certificate"]
        self.assertTrue(verify_transport(t,x,h,c))
        for a,b in zip(trajectory(t,x,h,9),trajectory(c["U"],list(map(F,c["y0"])),c["C"],9)):
            self.assertEqual(a,b)
        for bad in ["contract","P","U","C","y0","origins"]:
            d=copy.deepcopy(c);d[bad]=[] if bad!="contract" else "unrelated"
            self.assertFalse(verify_transport(t,x,h,d))
        d=copy.deepcopy(c);d["origins"][-1]=["advance",1] # self-justifying basis row
        self.assertFalse(verify_transport(t,x,h,d))
        self.assertFalse(verify_transport(t,[3,1,9],h,c))

    def test_minimality_not_just_a_simple_intertwiner(self):
        # The identity quotient is always an intertwiner, but an unobserved
        # coordinate cannot acquire independent Krylov provenance here.
        a=[[1,0],[0,7]];x=[1,3];h=[[1,0]]; c=discover_transport(a,x,h)["certificate"]
        c.update(P=[[1,0],[0,1]],U=a,C=h,y0=x,origins=[["observable",0],["advance",0]])
        self.assertFalse(verify_transport(a,x,h,c))

    def test_zero_budget_zero_observable_full_rank_and_exact_types(self):
        t=[[0,1],[1,0]];x=[1,2];f=discover_transport(t,x,[[0,0]])
        self.assertTrue(verify_transport(t,x,[[0,0]],f["certificate"]))
        self.assertEqual(f["quotient_dimension"],0)
        self.assertEqual(discover_transport(t,x,[[1,0]],budget=0)["status"],"open")
        self.assertEqual(discover_transport(t,x,[[1,0]])["strict_reduction"],False)
        for invalid in [1.5,True,"1/0","NaN",None]:
            self.assertEqual(discover_transport(t,x,[[1,invalid]])["status"],"open")

    def test_all_horizon_geometry_to_formal_language(self):
        left=domino_strip();right=paired_words()
        z=transfer_equal(left,right); self.assertEqual(z["status"],"verified")
        self.assertTrue(verify_equal(left,right,z["certificate"]))
        self.assertEqual(len(z["certificate"]["quotient"]["P"]),2)
        # Independent brute-force direct language oracle, not a spectral computation.
        sizes=[sum(''==s.replace('11','').replace('0','') for s in
                   (''.join(w) for w in product('01',repeat=n))) for n in range(9)]
        self.assertEqual(sizes,[1,1,2,3,5,8,13,21,34])
        different=copy.deepcopy(right);different["matrix"][0][1]=2
        m=transfer_equal(left,different)
        self.assertEqual(m["status"],"refuted")
        self.assertEqual(m["certificate"]["witness"],{"observable":0,"time":2,"difference":"-1"})
        self.assertTrue(verify_equal(left,different,m["certificate"]))
        self.assertFalse(verify_equal(left,different,z["certificate"]))
        forged=copy.deepcopy(m["certificate"]);forged["witness"]["time"]=7
        self.assertFalse(verify_equal(left,different,forged))

    def test_noncommuting_chronological_observations(self):
        # Switched register output = whether the last two letters are 'ab'.
        def dfa(rows):
            n=len(rows)
            return {s:[[int(rows[j][k]==i) for j in range(n)] for i in range(n)]
                    for k,s in enumerate(("a","b"))}
        actions=dfa([(1,0),(1,2),(1,0)])
        left={"operators":actions,"initial":[1,0,0],"observables":[[0,0,1]]}
        # Register [one,last_is_a,last_two_are_ab] evolves by linear maps.
        right={"operators":{"a":[[1,0,0],[1,0,0],[0,0,0]],
                            "b":[[1,0,0],[0,0,0],[0,1,0]]},
               "initial":[1,0,0],"observables":[[0,0,1]]}
        report=transfer_equal(left,right)
        self.assertEqual(report["status"],"verified")
        self.assertTrue(verify_equal(left,right,report["certificate"]))
        self.assertEqual(len(report["certificate"]["quotient"]["P"]),3)
        zero=copy.deepcopy(right)
        zero["operators"]["b"][2]=[0,0,0]
        err=transfer_equal(left,zero)
        self.assertEqual(err["status"],"refuted")
        self.assertEqual(err["certificate"]["witness"],{"observable":0,"word":["a","b"],"difference":"1"})
        self.assertTrue(verify_equal(left,zero,err["certificate"]))
        err["certificate"]["witness"]["word"].reverse()
        self.assertFalse(verify_equal(left,zero,err["certificate"]))
        self.assertEqual(transfer_equal(left,{"operators":{"a":actions["a"]},
                                 "initial":[1,0,0],"observables":[[0,0,1]]})["status"],"open")
        def calc(system,word):
            x=system["initial"]
            for k in word:x=[sum(a*b for a,b in zip(row,x)) for row in system["operators"][k]]
            return sum(a*b for a,b in zip(system["observables"][0],x))
        for n in range(6):
            for w in product('ab',repeat=n):
                self.assertEqual(calc(left,w),int(''.join(w).endswith('ab')))
                self.assertEqual(calc(left,w),calc(right,w))

    def test_exhaustive_reference_outputs_random_instances(self):
        rng=Random(9421)
        for _ in range(32):
            n=rng.randrange(2,6);T=[[rng.randrange(-2,3) for _ in range(n)] for _ in range(n)]
            x=[rng.randrange(-2,3) for _ in range(n)];H=[[rng.randrange(-2,3) for _ in range(n)]]
            z=discover_transport(T,x,H);self.assertEqual(z["status"],"verified")
            c=z["certificate"]
            self.assertEqual(list(trajectory(T,x,H,2*n+1)),
                             list(trajectory(c["U"],list(map(F,c["y0"])),c["C"],2*n+1)))
            # Change of coordinates by an invertible signed reversal.
            b=out([r[::-1] for r in T[::-1]],x[::-1],[H[0][::-1]])
            self.assertEqual(transfer_equal(out(T,x,H),b)["status"],"verified")


if __name__=="__main__":
    unittest.main()

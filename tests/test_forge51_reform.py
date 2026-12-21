import copy
from fractions import Fraction as F
from itertools import combinations
import json
import math
import unittest
from unittest.mock import patch
from frontier.forge import reform51 as R


def packet(states, relation, success, failure):
    return {"objects":{"S":{"type":"finite_carrier","states":states}},
            "relations":[{"on":"S",**relation}],
            "target":{"type":"first_hit_probability","on":"S","success":success,"failure":failure}}


def cube(d):
    # No coordinate structure or Hamming weights are given to the solver.
    names=[f"s{(37*i+11)%127}" for i in range(1<<d)]
    return names,packet(names,{"type":"weighted_arcs","arcs":[
        [names[i],names[i^(1<<j)],1] for i in range(1<<d) for j in range(d)]},
        [names[-1]],[names[0]])


def det(a):
    if not a:return 1
    return sum((-1)**j*t*det([r[:j]+r[j+1:] for r in a[1:]])
               for j,t in enumerate(a[0]))


class ReformTests(unittest.TestCase):
    def test_hand_solved_two_step(self):
        p=packet(["p","q","r","s"],
                 {"type":"incidence_blocks","blocks":[["p","q"],["q","r","s"]]},
                 ["s"],["p"])
        # First-step law: from q choose one of two incident blocks; from r
        # choose the second. 7q=2r+2, 2r=q+1, hence q=1/2 and r=3/4.
        z=R.discover(p)
        self.assertEqual(z["result"]["values"],{"p":"0","q":"1/2","r":"3/4","s":"1"})
        with patch.object(R,"_kernel",side_effect=AssertionError),patch.object(
            R,"_solve",side_effect=AssertionError),patch.object(R,"_partition",side_effect=AssertionError):
            self.assertTrue(R.verify_candidate(p,z["certificate"]))

    def test_blind_hypercube_by_birth_death_formula(self):
        for d in range(2,6):
            names,p=cube(d); rep=R.discover(p)
            self.assertTrue(rep["verified"])
            self.assertEqual(rep["unknowns_after"],d-1)
            self.assertEqual(rep["unknowns_before"],2**d-2)
            increments=[F(1,math.comb(d-1,j)) for j in range(d)]
            for i,s in enumerate(names):
                self.assertEqual(F(rep["certificate"]["values"][s]),
                                 sum(increments[:i.bit_count()])/sum(increments))
            plain=R.discover(p,ablate=["quotient_refinement"],budget=100000)
            self.assertEqual(plain["result"]["values"],rep["result"]["values"])
            if d==5:
                self.assertLess(rep["work_used"],plain["work_used"])

    def test_all_four_state_simple_graphs(self):
        S=list('abcd'); E=list(combinations(range(4),2))
        for mask in range(1<<len(E)):
            A=[[0]*4 for _ in S]
            for k,(i,j) in enumerate(E):
                if mask>>k & 1:A[i][j]=A[j][i]=1
            p=packet(S,{"type":"weighted_arcs","arcs":[[S[i],S[j],1] for i in range(4)
                     for j in range(4) if A[i][j]]},['d'],['a'])
            r=R.discover(p); M=[[sum(A[i])*(i==j)-A[i][j] for j in (1,2)] for i in (1,2)]
            D=det(M)
            self.assertEqual(bool(D),r['verified'],mask)
            if D:
                for k in (0,1):
                    M1=copy.deepcopy(M)
                    for i in (0,1):M1[i][k]=A[i+1][3]
                    self.assertEqual(F(det(M1),D),F(r["certificate"]["values"][S[k+1]]))

    def test_incidence_vs_unrolled_weighted_arcs(self):
        S=list("abcd"); blocks=[list(b) for m in (2,3,4) for b in combinations(S,m)]
        for mask in [0,3,7,9,12,21,33,56,97,110,240,512,1024,2047]:
            bs=[b for k,b in enumerate(blocks) if mask>>k&1]
            p=packet(S,{"type":"incidence_blocks","blocks":bs},['a'],['d'])
            p2=packet(S,{"type":"weighted_arcs","arcs":[[s,t,str(F(1,len(b)))]
                for b in bs for s in b for t in b]},['a'],['d'])
            # consolidate repeated arcs to obey intentionally finite input cap
            totals={}
            for s,t,w in p2["relations"][0]["arcs"]:
                totals[s,t]=totals.get((s,t),0)+F(w)
            p2["relations"][0]["arcs"]=[[s,t,str(v)] for (s,t),v in totals.items()]
            a,b=R.discover(p),R.discover(p2)
            self.assertEqual((a["verified"],a.get("result")),(b["verified"],b.get("result")))

    def test_corruption_and_target_binding(self):
        _,p=cube(3); rep=R.discover(p); cert=rep['certificate']
        for field in cert:
            altered=copy.deepcopy(cert);altered[field]=None
            self.assertFalse(R.verify_candidate(p,altered),field)
        altered=copy.deepcopy(cert); altered["scope"]["direction"]="equivalence of exact paths"
        self.assertFalse(R.verify_candidate(p,altered))
        altered=copy.deepcopy(cert); altered["values"][next(iter(cert["values"]))]="1/11"
        self.assertFalse(R.verify_candidate(p,altered))
        altered=copy.deepcopy(cert); altered['boundary_distance'][next(iter(cert['boundary_distance']))]=True
        self.assertFalse(R.verify_candidate(p,altered))
        altered=copy.deepcopy(cert);altered['quotient'][2]={'2':'1'}
        self.assertFalse(R.verify_candidate(p,altered))
        tgt=copy.deepcopy(p);tgt['target']['success'],tgt['target']['failure']=tgt['target']['failure'],tgt['target']['success']
        self.assertFalse(R.verify_candidate(tgt,cert))

    def test_nonabsorbing_budget_malformed_and_ablation(self):
        p=packet(['a','b','c'],{'type':'weighted_arcs','arcs':[['a','a',1]]},['b'],['c'])
        self.assertFalse(R.discover(p)['verified'])
        p["relations"][0]["arcs"]=[['a','b',1],['a','c',2]]
        used=R.discover(p)['work_used']
        for budget in range(used):
            res=R.discover(p,budget=budget);self.assertFalse(res["verified"])
            self.assertLessEqual(res["work_used"],budget)
        self.assertFalse(R.discover(p,ablate=['structural_transfer'])["verified"])
        for wt in (-1,True,1.25,{"frac":"2/3"},"1/0","nan"):
            q=copy.deepcopy(p);q["relations"][0]["arcs"][0][2]=wt
            self.assertFalse(R.discover(q)["verified"])
        q=copy.deepcopy(p);q["target"]["ignore_closed_classes"]=True
        self.assertFalse(R.discover(q)["verified"])
        q=copy.deepcopy(p);q["target"]["success"]+=q["target"]["failure"]
        self.assertFalse(R.discover(q)["verified"])
        q=copy.deepcopy(p);q["relations"].append(copy.deepcopy(q["relations"][0]))
        self.assertFalse(R.discover(q)["verified"])

    def test_nontransient_walk_but_all_states_boundary(self):
        p=packet(list('abcd'),{'type':'weighted_arcs','arcs':[['a','b',4]]},['a','c'],['b','d'])
        self.assertEqual(R.discover(p)["result"]["values"],dict(a="1",b="0",c="1",d="0"))

    def test_no_false_symmetry_from_degrees(self):
        # x and y have identical weighted degree but distinct boundary colors.
        S=list("abxy"); p=packet(S,{'type':'weighted_arcs','arcs':[['x','a',2],
            ['x','b',1],['y','a',1],['y','b',2]]},['a'],['b'])
        r=R.discover(p)
        self.assertEqual(r["unknowns_after"],2)
        self.assertNotEqual(r["result"]["values"]["x"],r["result"]["values"]["y"])



class AllHorizonsTests(unittest.TestCase):
    def test_synthesis_then_direct_evolution(self):
        for d in range(2,6):
            names,p=cube(d);p['target']['type']='first_hit_sequence'
            r=R.discover(p);self.assertTrue(r['verified']);c=r['certificate']
            a=list(map(F,c['coefficients']));k=len(a)
            seq={s:list(map(F,v)) for s,v in c['initial'].items()};N=len(names)
            direct=[F(i==N-1) for i in range(N)]
            for n in range(24):
                self.assertEqual(direct,[seq[s][n] for s in names])
                for s in names:seq[s].append(sum(x*y for x,y in zip(a,seq[s][-k:])))
                direct=[prev if i in (0,N-1) else sum(direct[i^(1<<j)] for j in range(d))/d
                        for i,prev in enumerate(direct)]
            # Never accept a guessed recurrence that only fits one start state.
            z=copy.deepcopy(c);z['coefficients'][0]=str(a[0]+1)
            self.assertFalse(R.verify_candidate(p,z))
            z=copy.deepcopy(c);z['initial'][names[0]][0]="1"
            self.assertFalse(R.verify_candidate(p,z))
            with patch.object(R,'_krylov',side_effect=AssertionError),patch.object(
                  R,'_kernel',side_effect=AssertionError):
                self.assertTrue(R.verify_candidate(p,c))

    def test_finite_horizons_allow_closed_recurrent_class(self):
        p=packet(list('abcde'),{'type':'weighted_arcs','arcs':[['b','a',3],['b','c',1],
             ['d','e',2],['e','d',5]]},['a'],['c'])
        self.assertFalse(R.discover(p)['verified'])
        p['target']['type']='first_hit_sequence';r=R.discover(p)
        self.assertTrue(r['verified'])
        c=r['certificate'];self.assertEqual(c['coefficients'],['0','1'])
        self.assertEqual(c['initial']['b'],['0','3/4'])
        self.assertEqual(c['initial']['d'],['0','0'])
        p['target']['type']='first_hit_probability';self.assertFalse(R.verify_candidate(p,c))

    def test_empty_success_and_malformed_negative_rationals(self):
        p=packet(['a','b'],{'type':'incidence_blocks','blocks':[['a','b']]},[],['a'])
        p['target']['type']='first_hit_sequence'
        r=R.discover(p);self.assertTrue(r['verified'])
        self.assertEqual(r['result']['coefficients'],['0'])
        for invalid in ('-0','--1','-1/0',True):
            c=copy.deepcopy(r['certificate']);c['coefficients']=[invalid]
            self.assertFalse(R.verify_candidate(p,c))

if __name__=="__main__":unittest.main()

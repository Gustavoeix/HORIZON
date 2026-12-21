"""Positive and negative controls for inference across exact discovery receipts."""
from copy import deepcopy
from itertools import product
from random import Random
import unittest

from frontier.forge.compose54 import KIND, discover, verify
from frontier.forge.explore_routes import solve


def goal(k,a,b,**kwargs):
    return dict(kind=k,left=a,right=b,**kwargs)


def evidence(p):
    r = solve(p,budget=100_000)
    assert r['certificate'] is not None, r
    return {'problem':p,'certificate':r['certificate']}


def bridge(p,*leaves):
    return {'kind':KIND,'goal':p,'evidence':list(leaves)}


def obs(a,b):
    return goal('observable_comparison',a,b)


def compressed_system(n,sgn,rate,seed):
    # H=(1,sgn,0,...) and HT=rate H. Both observed coordinates couple to
    # every hidden coordinate, but the signed aggregate cancels those inputs.
    w=[1,sgn]+[0]*(n-2)
    bottom=[i%5-2 for i in range(n)]
    top=[rate*x-sgn*y for x,y in zip(w,bottom)]
    matrix=[top,bottom]+[[((i*j+3)%5)-2 for j in range(n)] for i in range(2,n)]
    return dict(matrix=matrix,observables=[w],initial=[seed-3*sgn,3]+[1]*(n-2))


def apply(s,x):
    return [sum(a*b for a,b in zip(row,x)) for row in s['matrix']]


def term(n, hidden, flip=False):
    # all ground trees compute parity of the count of unit leaves
    states=n*2
    return {'states':states,'observe':[str((i//n) ^ flip) for i in range(states)],
            'operations':{'leaf':{'arity':0,'table':[n]},
                          'branch':{'arity':2,'table':[
                                n*((i//n)^(j//n))+(i+2*j+hidden)%n
                                for i,j in product(range(states),repeat=2)]}}}


class ReturnBridges(unittest.TestCase):
    def test_automatic_latent_bridge_works_where_block_diagonal_cap_fails(self):
        for rate,ls,rs in ((2,1,-1),(-3,-1,1)):
            a=compressed_system(17,ls,rate,5); b=compressed_system(18,rs,rate,5)
            p=bridge(obs(a,b))
            self.assertEqual(solve(p['goal'],budget=10000)['status'],'open')
            r=discover(p,budget=10000); self.assertEqual(r['status'],'verified')
            self.assertEqual(r['rule'],'quotient_span')
            self.assertEqual(verify(p,r['certificate'])['polarity'],'proof')
            q,rq=r['certificate']['quotients']
            self.assertEqual([len(q['receipt']['P']),len(rq['receipt']['P'])],[1,1])
            # Independent exact iteration is a sanity check, not the proof.
            for s in (a,b):
                x=s['initial']
                for t in range(7):
                    self.assertEqual(sum(u*v for u,v in zip(s['observables'][0],x)),5*rate**t)
                    x=apply(s,x)
            tamper=deepcopy(r['certificate']); tamper['quotients'].reverse()
            self.assertFalse(verify(p,tamper)['accepted'])

    def test_counterexample_lifts_after_same_initial_output(self):
        a=compressed_system(17,1,2,5); b=compressed_system(19,-1,3,5)
        p=bridge(obs(a,b)); result=discover(p)
        self.assertEqual(result['status'],'refuted')
        self.assertEqual(verify(p,result['certificate'])['polarity'],'refutation')
        self.assertIsNotNone(result['certificate']['reduced']['receipt']['witness'])
        c=deepcopy(result['certificate']); c['reduced']['receipt']['witness']=None
        self.assertFalse(verify(p,c)['accepted'])
        b['initial'][0]+=1
        self.assertFalse(verify(p,result['certificate'])['accepted'])

    def test_quotient_branching_algebras_and_unobservable_zero(self):
        for flipped in (False,True):
            p=bridge(goal('finite_term_equivalence',term(2,1),term(3,2,flipped)))
            r=discover(p); self.assertEqual(r['status'],'refuted' if flipped else 'verified')
            self.assertTrue(verify(p,r['certificate'])['accepted'])
        a=compressed_system(17,-1,5,7); b=compressed_system(19,1,2,4)
        for s in (a,b): s['observables']=[[0]*len(s['initial'])]
        p=bridge(obs(a,b)); r=discover(p)
        self.assertEqual(r['status'],'verified'); self.assertTrue(verify(p,r['certificate'])['accepted'])

    def test_signed_composition_real_leaf_only_and_lazy_replay(self):
        a,b,c=term(1,0),term(2,1),term(3,2,True)
        k='finite_term_equivalence'
        junk=evidence(goal(k,term(1,0,True),term(4,1,True)))
        p=bridge(goal(k,a,c),junk,evidence(goal(k,b,a)),evidence(goal(k,c,b)))
        r=discover(p); self.assertEqual(r['status'],'refuted')
        self.assertEqual(r['rule'],'countertransport')
        self.assertEqual(r['used_leaves'],2)
        self.assertEqual(r['replayed_leaves'],2)
        self.assertTrue(verify(p,r['certificate'])['accepted'])
        for bad in (True,9,-1):
            broken=deepcopy(r['certificate']); broken['witness'][0]=bad
            self.assertFalse(verify(p,broken)['accepted'])
        forged=deepcopy(p); forged['evidence'][2]['certificate']['receipt']['nodes']=[]
        self.assertEqual(discover(forged)['status'],'open')

    def test_does_not_chain_negative_premises_circular_claims_or_prose(self):
        k='finite_term_equivalence'; a,b,c=term(1,0),term(2,0,True),term(3,0)
        p=bridge(goal(k,a,c),evidence(goal(k,a,b)),evidence(goal(k,b,c)))
        self.assertEqual(discover(p)['status'],'open')  # ≠ followed by ≠
        self.assertEqual(discover(bridge(goal(k,a,c),{'problem':p,'certificate':{}}))['status'],'open')
        self.assertEqual(discover(bridge({'kind':'prose','original':'therefore equal'},*p['evidence']))['status'],'open')
        self.assertEqual(discover(p,budget=0)['work'],0)
        self.assertEqual(discover(p,budget=1)['work'],1)

    def test_equalities_two_directions_unsupported_reflexivity_and_rebinding(self):
        k='finite_term_equivalence'; a,b,c=term(1,0),term(2,1),term(3,2)
        leaves=(evidence(goal(k,a,b)),evidence(goal(k,b,c)))
        p=bridge(goal(k,a,c),*leaves); r=discover(p)
        self.assertEqual(r['rule'],'two_paths'); self.assertTrue(verify(p,r['certificate'])['accepted'])
        c2=deepcopy(r['certificate']); c2['routes'][1]=[]
        self.assertFalse(verify(p,c2)['accepted'])
        p['evidence'].reverse()
        self.assertFalse(verify(p,r['certificate'])['accepted'])
        x={'invented':1}; p=bridge(goal(k,x,x),*leaves)
        self.assertEqual(discover(p)['status'],'open')

    def test_alternative_after_foreign_receipt_rejected(self):
        k='finite_term_equivalence'; a,b,c=term(1,0),term(2,1),term(3,2)
        ea=evidence(goal(k,a,b)); eb=evidence(goal(k,b,c))
        forg={'problem':goal(k,a,c),'certificate':ea['certificate']}
        p=bridge(goal(k,a,c),forg,ea,eb); r=discover(p)
        self.assertEqual(r['status'],'verified'); self.assertEqual(r['rejected_hints'],1)
        self.assertEqual(r['used_leaves'],2); self.assertTrue(verify(p,r['certificate'])['accepted'])

    def test_relation_subset_direction_domain_and_unknown_are_exact(self):
        R={'ref':'r'}
        def f(name,*args): return dict(op=name,args=list(args))
        eq='universal_path_identity'; inc='universal_path_inclusion'
        space={'types':{'V':{'kind':'axis','labels':['a','b']},
                'Rel':{'kind':'relation','source':'V','target':'V'}},
                'objects':{'r':{'type':'Rel','value':[]}}}
        def law(k,a,b,scope=space): return goal(k,a,b,space=scope)
        r0=f('transpose',f('transpose',R)); rr=f('compose',f('compose',R,f('transpose',R)),R)
        leaves=[evidence(law(eq,r0,R)),evidence(law(inc,R,rr))]
        p=bridge(law(inc,r0,rr),*leaves)
        r=discover(p); self.assertEqual(r['status'],'verified')
        self.assertTrue(verify(p,r['certificate'])['accepted'])
        self.assertEqual(discover(bridge(law(eq,r0,rr),*leaves))['status'],'open')
        self.assertEqual(discover(bridge(law(inc,rr,r0),*leaves))['status'],'open')
        p=bridge(law(eq,r0,rr),leaves[0],evidence(law(inc,rr,R)))
        rr0=discover(p); self.assertEqual(rr0['status'],'refuted')
        self.assertTrue(verify(p,rr0['certificate'])['accepted'])
        p['goal']['space']=deepcopy(space);p['goal']['space']['types']['V']['labels'].append('z')
        self.assertEqual(discover(p)['status'],'open')
        m=f('indicator',R); m1=f('indicator',r0)
        self.assertEqual(discover(bridge(law(inc,m,m1),evidence(law(eq,m,m1))))['status'],'open')

    def test_finite_model_oracle_random_evidence_permutations(self):
        # All systems satisfy Hx(t)=s*3**t. A separate one-dimensional oracle
        # can therefore judge any positive or negative conclusion.
        rng=Random(3715); scales=[3,1,2,1,3,2,1,2]
        ss=[compressed_system(2+i%3,1 if i%2 else -1,3,s) for i,s in enumerate(scales)]
        pairs=[(i,j) for i in range(len(ss)) for j in range(i)]
        leaves={(i,j):evidence(obs(ss[i],ss[j])) for i,j in pairs}
        certified=0
        for _ in range(28):
            i,j=rng.choice(pairs); subset=rng.sample(pairs,8)
            p=bridge(obs(ss[i],ss[j]),*[leaves[x] for x in subset])
            r=discover(p)
            if r['status']!='open':
                self.assertEqual(r['status'],'verified' if scales[i]==scales[j] else 'refuted')
                self.assertTrue(verify(p,r['certificate'])['accepted']);certified+=1
        self.assertGreater(certified,3)

if __name__=='__main__':
    unittest.main()

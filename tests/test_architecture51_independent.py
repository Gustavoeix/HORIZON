"""Independent investigator's end-to-end controls; mathematical expectations fixed independently."""
from copy import deepcopy
from fractions import Fraction as Q
import json
import unittest
from pathlib import Path
from benchmarks.architecture51_independent import exact_outputs,locked,ROOT,call
from frontier.forge.ir import Obligation


def api(name,**payload): return call(ROOT,name,payload)[0]

def spec():
    r=locked()['cases'][0]
    return {'types':{'V':{'kind':'axis','labels':['a','b','c']},
          'Matrix':{'kind':'matrix','source':'V','target':'V'}},
          'objects':{'A':{'type':'Matrix','value':r['matrix']}},
          'goal':'Compare all triangular-graph walk totals from vertex a.'}

class IndependentArchitecture(unittest.TestCase):
    def test_frozen_mathematics(self):
        for r in locked()['cases']:
            with self.subTest(r['id']):
                d=exact_outputs(r)
                self.assertTrue(d['both_verified']);self.assertEqual(d['iteration_checks'],20)
                self.assertEqual((d['budget_declines'],d['tamper_rejections']),(2,4))

    def test_late_separation_is_not_positive_evidence(self):
        # H sees x2 only after two shifts, x1 after one; premature sample equality would pass.
        T=[[0,1,0],[0,0,1],[0,0,0]]; H=[[1,0,0]]
        pair={'kind':'observable_comparison','left':{'matrix':T,'initial':[0,0,1],'observables':H},
                'right':{'matrix':T,'initial':[0,0,0],'observables':H}}
        d=api('RESEARCH',forge=pair,evaluation=True,budget=10000)
        self.assertEqual(d['status'],'refuted',d);c=d['certificate'];raw=c['receipt']
        self.assertEqual(raw['witness']['time'],2)
        chk=api('VERIFY',forge=pair,certificate=c);self.assertTrue(chk['accepted'],chk)
        self.assertEqual(chk['polarity'],'refutation',chk)
        bad=deepcopy(c);bad['receipt']['witness']['time']=1
        self.assertFalse(api('VERIFY',forge=pair,certificate=bad)['accepted'])
        conj={'kind':'all_of','goals':[pair]}; pasted={'kind':'conjunction','children':{Obligation.parse(pair).key:c}}
        self.assertFalse(api('VERIFY',forge=conj,certificate=pasted)['accepted'])
        self.assertNotEqual(api('RESEARCH',forge=conj,evaluation=True,budget=10000)['status'],'verified')

    def test_subsequence_counter_without_oracle_from_candidate(self):
        # The fourth variable accumulates b's; it cannot affect counts of the subsequence a,b.
        # Unlike direct numeric matrix replay, the alternate oracle counts pairs of positions in a string.
        from itertools import product
        from frontier.forge import invent52 as inv
        from benchmarks.architecture51_independent import det
        A={'a':[[1,0,0,0],[0,1,1,0],[0,0,1,0],[0,0,0,1]],
           'b':[[1,1,0,0],[0,1,0,0],[0,0,1,0],[0,0,1,1]]}
        seed=[0,0,1,0]; h=[1,0,0,0]
        def pairs(w):return sum(c=='a' and e=='b' for i,c in enumerate(w) for e in w[i+1:])
        witness=[[pairs(u+v) for v in ('','b','ab')] for u in ('','a','ab')]
        self.assertEqual(abs(det(witness)),1)
        found=inv.discover_actions(A,seed,h,budget=10000)
        self.assertEqual(found['minimal_dimension'],3)
        self.assertTrue(inv.verify_actions(A,seed,h,found['certificate']))
        for n in range(8):
            for w in product('ab',repeat=n):self.assertEqual(Q(inv.execute_word(found['program'],list(w))),pairs(w))
        # Permute observable coordinates in an independent 3-state realization (count a,1,count ab).
        B={'a':[[1,1,0],[0,1,0],[0,0,1]],'b':[[1,0,0],[0,1,0],[1,0,1]]}
        packet={'kind':'word_procedure_transport','actions':B,'seed':[0,1,0],'observation':[0,0,1],'program':found['program']}
        r=api('RESEARCH',forge=packet,budget=10000,evaluation=True)
        self.assertEqual(r['status'],'verified',r);self.assertTrue(api('VERIFY',forge=packet,certificate=r['certificate'])['accepted'])
        wrong=deepcopy(packet);wrong['actions']['b'][2][0]=2
        r=api('RESEARCH',forge=wrong,budget=10000,evaluation=True)
        self.assertEqual(r['status'],'refuted',r);w=r['certificate']['receipt']['word']
        self.assertNotEqual(pairs(w),2*pairs(w));self.assertEqual(api('VERIFY',forge=wrong,certificate=r['certificate'])['polarity'],'refutation')

    def test_three_nested_counters_nontrivial_ranking(self):
        # Frozen in benchmarks/architecture51_stress_lock.json before running discovery.
        # S=b+a(a+1)/2 and V=a+S(S+1)/2+S+c is a predeclared witness NOT passed to discovery.
        from functools import lru_cache
        from itertools import product
        from frontier.forge import evolution52 as ev
        I=[[1,0,0],[0,1,0],[0,0,1]]; names=['A','B','C']; rules=[]
        for i in range(3):
            guard=[0]*3;guard[i]=1;delta=[0]*3;delta[i]=-1
            rule={'lower':guard,'matrix':I,'offset':delta}
            if i<2:rule['extra']=[{'axis':names[i+1],'coefficient':1,'powers':guard}]
            rules.append(rule)
        original={'kind':'guarded_polynomial_descent','variables':names,'transitions':rules}
        @lru_cache(None)
        def longest(a,b,c):
            ans=[0]
            if a:ans.append(1+longest(a-1,b+a,c))
            if b:ans.append(1+longest(a,b-1,c+b))
            if c:ans.append(1+longest(a,b,c-1))
            return max(ans)
        out=api('RESEARCH',forge=original,evaluation=True,budget=10000)
        self.assertEqual(out['status'],'verified',out)
        self.assertTrue(api('VERIFY',forge=original,certificate=out['certificate'])['accepted'])
        c=out['certificate']['receipt']
        def value(ast,q):
            if ast['op']=='axis':return q[names.index(ast['name'])]
            if ast['op']=='const':return ast['value']
            l,r=map(lambda k:value(k,q),ast['args']);return l+r if ast['op']=='add' else l*r
        for a,b,z in product(range(4),range(3),range(2)):
            s=b+a*(a+1)//2;v=a+s*(s+1)//2+s+z
            self.assertLessEqual(longest(a,b,z),v);self.assertGreaterEqual(value(c['program'],[a,b,z]),longest(a,b,z))
        altered=deepcopy(original);altered['transitions'][2]['offset']=[0,0,0]  # genuine nontermination
        self.assertFalse(api('VERIFY',forge=altered,certificate=out['certificate'])['accepted'])
        self.assertNotEqual(ev.check_program(altered,c['program'])['status'],'verified')

    def test_zero_observation_is_not_empty_source(self):
        from frontier.forge.transport52 import discover_transport,verify_transport
        T=[[7,1],[1,1]];h=[[0,0]];x=[1,-1]
        d=discover_transport(T,x,h);c=d['certificate'];self.assertIsNotNone(c)
        self.assertEqual(c['U'],[]);self.assertTrue(verify_transport(T,x,h,c))
        self.assertFalse(verify_transport(T,x,[[1,0]],c))

    def test_native_dialogue_depends_on_computed_quotient_then_program(self):
        # Three separate OS processes; second consumes an admitted coordinate system,
        # third executes a new recurrence for a not-yet-evaluated original-graph observable.
        s=spec(); q={'action':'transport','name':'Q','matrix':{'ref':'A'},'seed':[1,0,0],
                     'observables':[[1,1,1]]}
        a=api('FORGE EXPLORE',spec=s,proposal=q,budget=10000);self.assertEqual(a['status'],'admitted',a)
        self.assertEqual(a['feedback']['symbols']['Q']['dimension'],1)
        rec={'action':'invent','name':'Count','matrix':{'from':'Q','field':'U'},'seed':{'from':'Q','field':'y0'}}
        b=api('FORGE EXPLORE',spec=s,checkpoint=a['checkpoint'],proposal=rec,budget=10000)
        self.assertEqual(b['status'],'admitted',b)
        # Each walk has exactly two extensions at every step: predicts 2^7 without running the candidate.
        ask={'action':'iterate','procedure':'Count','name':'Walks7','at':7}
        answer=api('FORGE EXPLORE',spec=s,checkpoint=b['checkpoint'],proposal=ask,budget=10000)
        self.assertEqual(answer['status'],'admitted',answer)
        self.assertEqual(list(map(Q,answer['feedback']['symbols']['Walks7']['value'])),[128])
        self.assertIn('not a proof',answer['feedback']['scope']); self.assertIsNone(answer.get('host_tokens'))
        cp=answer['checkpoint'];self.assertTrue(api('FORGE EXPLORE VERIFY',spec=s,checkpoint=cp)['accepted'])
        bad=deepcopy(cp);bad['journal'][0]['evidence']['U'][0][0]='3'
        self.assertFalse(api('FORGE EXPLORE VERIFY',spec=s,checkpoint=bad)['accepted'])
        boiled=api('FORGE EXPLORE UNDO',spec=s,checkpoint=cp,keep=1); trimmed=boiled['checkpoint']
        self.assertEqual(set(boiled['feedback']['symbols']),{'Q'})
        rejected=api('FORGE EXPLORE',spec=s,checkpoint=trimmed,proposal=ask,budget=10000)
        self.assertEqual(rejected['status'],'rejected',rejected);self.assertEqual(rejected['checkpoint'],trimmed)
        changed=deepcopy(s);changed['objects']['A']['value'][0][2]=0
        self.assertFalse(api('FORGE EXPLORE VERIFY',spec=changed,checkpoint=cp)['accepted'])

    def test_distinct_carriers_cannot_be_iterated_despite_equal_numeric_dimensions(self):
        s=spec(); s['types']['W']={'kind':'axis','labels':['d','e','f']}
        s['types']['Matrix']['target']='W'
        p={'action':'invent','name':'NotEndo','matrix':{'ref':'A'},'seed':[1,0,0]}
        d=api('FORGE EXPLORE',spec=s,proposal=p,budget=10000)
        self.assertEqual(d['status'],'rejected',d);self.assertEqual(d['checkpoint']['journal'],[])

if __name__=='__main__':unittest.main()

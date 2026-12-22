"""Signature-agnostic conditional shortcuts and strictly negative replay controls."""
import copy
from itertools import product
import unittest
from frontier.forge.equational56 import discover, verify
from frontier.forge.ir import digest


def typed(i,o):
    return {'inputs':i,'output':o}


def route(a='turn',b='glue',c='paint'):
    # The vocabulary and equations, not any implementation of turns, gluing or
    # painting, determine what the engine can infer.
    return {'kind':'equational_shortcut','sorts':['Tile','Color'],
            'signature':{a:typed(['Tile'],'Tile'),b:typed(['Tile','Tile'],'Tile'),
                         c:typed(['Color','Tile'],'Tile')},
            'variables':{'x':'Tile','y':'Tile','t':'Color'},
            'laws':[{'name':'flip','variables':{'u':'Tile','v':'Tile'},
                     'left':[a,[b,'u','v']], 'right':[b,[a,'v'],[a,'u']]},
                    {'name':'transport','variables':{'h':'Color','z':'Tile'},
                     'left':[a,[c,'h','z']], 'right':[c,'h',[a,'z']]},
                    {'name':'involution','variables':{'w':'Tile'},
                     'left':[a,[a,'w']],'right':'w'}],
            'left':[a,[b,[c,'t','x'],[a,'y']]],
            'right':[b,'y',[c,'t',[a,'x']]]}


class TestEquations(unittest.TestCase):
    def test_transports_across_multisorted_fresh_vocabulary(self):
        counts = []
        for a,b,c in [('turn','glue','paint'),('q17','mulcat','obj345')]:
            p = route(a,b,c)
            r = discover(p)
            self.assertEqual(r['status'],'verified',r)
            self.assertTrue(verify(p,r['certificate'])['accepted'])
            self.assertEqual(set(r['insight']['assumptions_used']),{'flip','transport','involution'})
            counts.append((r['work'],r['insight']['checked_steps']))
            self.assertEqual(r['work'],r['search_work']+r['replay_work'])
        self.assertEqual(counts[0],counts[1])
        self.assertEqual(counts[0][1],3)

    def test_nested_retractions_induce_an_idempotent(self):
        # A different family: no binary operation, no involution, three sorts.
        # A -> B -> C with chosen sections. The composed retraction's
        # endomorphism on A is idempotent, for arbitrary carriers.
        def P(t):
            return ['s',['j',['k',['h',t]]]]
        p={'kind':'equational_shortcut','sorts':['A','B','C'],
           'signature':{'h':typed(['A'],'B'),'s':typed(['B'],'A'),
                        'k':typed(['B'],'C'),'j':typed(['C'],'B')},
           'variables':{'x':'A'},'laws':[
               {'name':'retract_B','variables':{'u':'B'},'left':['h',['s','u']],'right':'u'},
               {'name':'retract_C','variables':{'v':'C'},'left':['k',['j','v']],'right':'v'}],
           'left':P(P('x')),'right':P('x')}
        r=discover(p)
        self.assertEqual(r['status'],'verified')
        self.assertEqual(r['insight']['checked_steps'],2)
        self.assertEqual(set(r['insight']['assumptions_used']),{'retract_B','retract_C'})
        # Independent exhaustive table oracle for |A|=3, |B|=|C|=2.
        # Shows that both hypotheses really matter in these dimensions.
        seen=[0,0,0]
        for h,s,k,j in product(product(range(2),repeat=3),product(range(3),repeat=2),
                               product(range(2),repeat=2),product(range(2),repeat=2)):
            B=all(h[s[b]]==b for b in range(2))
            C=all(k[j[c]]==c for c in range(2))
            vals=[s[j[k[h[x]]]] for x in range(3)]
            good=all(vals[v]==v for v in vals)
            if B and C:
                self.assertTrue(good)
                seen[0]+=1
            elif B and not good:
                seen[1]+=1
            elif C and not good:
                seen[2]+=1
        self.assertTrue(all(seen))

    def test_declared_law_not_semantic_fact(self):
        p=route()
        c=discover(p)['certificate']
        p['laws'] = p['laws'][:1]
        self.assertFalse(verify(p,c)['accepted'])
        c['contract'] = digest(p)
        self.assertFalse(verify(p,c)['accepted'])
        self.assertEqual(discover(p,budget=120)['status'],'open')

    def test_conditional_result_against_independent_small_interpretations(self):
        # All 256 algebras on two Tiles with one Color: compare literal
        # operation tables, without using FORGE instantiation or matching.
        p=route()
        self.assertEqual(discover(p)['status'],'verified')
        valid, missing_flip_countermodels = 0, 0
        for turn in product(range(2),repeat=2):
            if any(turn[turn[x]]!=x for x in range(2)):
                continue
            for paint in product(range(2),repeat=2):
                if any(turn[paint[x]]!=paint[turn[x]] for x in range(2)):
                    continue
                for table in product(range(2),repeat=4):
                    glue=lambda x,y:table[2*x+y]
                    flip=all(turn[glue(x,y)]==glue(turn[y],turn[x])
                             for x,y in product(range(2),repeat=2))
                    goal=all(turn[glue(paint[x],turn[y])]==glue(y,paint[turn[x]])
                             for x,y in product(range(2),repeat=2))
                    if flip:
                        self.assertTrue(goal)
                        valid+=1
                    elif not goal:
                        missing_flip_countermodels+=1
        self.assertGreater(valid,0)
        self.assertGreater(missing_flip_countermodels,0)

    def test_tampered_positions_and_substitutions(self):
        p=route()
        c=discover(p)['certificate']
        for name, new in [('path',[True]),('path',[0,0,0,0,0]),('law','imagined'),('substitution',{})]:
            cc=copy.deepcopy(c)
            cc['steps'][0][name]=new
            self.assertFalse(verify(p,cc)['accepted'])
        cc=copy.deepcopy(c)
        st=cc['steps'][0]
        first=next(iter(st['substitution']))
        st['substitution'][first]=['undeclared']
        self.assertFalse(verify(p,cc)['accepted'])
        self.assertFalse(verify(p,dict(c,steps=c['steps'][:-1]))['accepted'])

    def test_reversed_erasure_replays_a_typed_witness(self):
        p={'kind':'equational_shortcut','sorts':['T'],'signature':{'drop':typed(['T','T'],'T')},
           'variables':{'x':'T','z':'T'},'laws':[{'name':'left_proj','variables':{'u':'T','v':'T'},
            'left':['drop','u','v'],'right':'u'}],'left':'x','right':['drop','x','z']}
        r=discover(p)
        self.assertEqual(r['status'],'verified')
        step=r['certificate']['steps'][0]
        self.assertEqual(step,{'law':'left_proj','direction':'rl','path':[],'substitution':{'u':'x','v':'z'}})
        del step['substitution']['v']
        self.assertFalse(verify(p,r['certificate'])['accepted'])

    def test_repeated_variables_are_not_wildcards(self):
        p={'kind':'equational_shortcut','sorts':['T'],'signature':{'pair':typed(['T','T'],'T'),'zero':typed([],'T')},
           'variables':{'x':'T','y':'T'},'laws':[{'name':'cancel','variables':{'u':'T'},
            'left':['pair','u','u'],'right':['zero']}],'left':['pair','x','y'],'right':['zero']}
        self.assertEqual(discover(p)['status'],'open')
        p['left']=['pair','x','x']
        self.assertEqual(discover(p)['status'],'verified')

    def test_budget_charges_replay_and_stays_inconclusive(self):
        p=route()
        live=discover(p)
        for n in [0,1,2,9,live['work']-1]:
            r=discover(p,budget=n)
            self.assertEqual(r['status'],'open')
            self.assertLessEqual(r['work'],n)
        self.assertEqual(discover(p,budget=live['work'])['status'],'verified')
        p['left']=p['right']
        self.assertEqual(discover(p,budget=1)['certificate']['steps'],[])
        self.assertEqual(discover(p,budget=0)['status'],'open')

    def test_illtyped_declarations_refuse(self):
        p=route()
        p['left']=['turn','t']
        self.assertEqual(discover(p)['status'],'open')
        p=route()
        p['laws'][0]['right'] = 'free'
        self.assertEqual(discover(p)['status'],'open')
        p=route()
        p['laws'][0]['variables']['unused']='Color'
        self.assertEqual(discover(p)['status'],'open')

    def test_two_empty_fronts_do_not_refute(self):
        p=route()
        p['laws']=[]
        r=discover(p)
        self.assertEqual(r['status'],'open')
        self.assertIsNone(r['certificate'])


if __name__=='__main__':
    unittest.main()

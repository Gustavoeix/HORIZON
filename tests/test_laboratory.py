from copy import deepcopy
from fractions import Fraction
from itertools import combinations, product
from random import Random
from unittest import TestCase, skipUnless
from unittest.mock import patch
from importlib.util import find_spec

from benchmarks.research_lock import systems, graph, motion, color
from frontier.forge import engine, envelopes
from frontier.forge.direction import run
from frontier.forge.laboratory import scout, Session
from horizon.harness import invoke


CASES = dict(systems())


def trial(p, **kw):
    r = engine.research(p,ablate=['native_probe'],**kw)
    assert r['certificate'] and engine.verify(p,r['certificate'])['accepted'],r
    return r['certificate']


def proof(c):
    return c['receipt']['derivation']


def grid():
    g = graph(6,[(i,3+j) for i in range(3) for j in range(3)])
    a = [[int(k in (0,3*i+j))-int(k in (j,3*i)) for k in range(9)]
         for i in (1,2) for j in (1,2)]
    return g,dict(kind='additive_density',equations=a)


class Laboratory(TestCase):
    def rejects(self,p,c):
        self.assertFalse(engine.verify(p,c)['accepted'])

    def test_interrupted_and_no_trust_in_labels(self):
        p = CASES['moves4']
        s = Session(p,500,['native_probe'])
        for step in (5,1,8,7,3,76,400):
            before = s.work
            s.advance(step)
            self.assertLessEqual(s.work,before+step)
        c = s.report()['certificate']
        self.assertTrue(engine.verify(p,c)['accepted'])
        with patch('frontier.forge.barriers._paths',side_effect=AssertionError):
            self.assertTrue(invoke('VERIFY',dict(prism=p,certificate=c))['accepted'])
        word = max(proof(c)['macros'],key=lambda m:len(m['word']))['word']
        word[0][1] = 1
        self.rejects(p,c)
        c['receipt']['polarity'] = 'proof'
        self.rejects(p,c)

    def test_charge_and_spurious_abstract_path(self):
        p = CASES['moves6']
        c = trial(p)
        self.assertEqual(proof(c)['rule'],'charge')
        proof(c)['weights'] = [0,0]
        self.rejects(p,c)
        p = motion([(2,0,-2,0),(3,0,-3,0),(0,1,0,-1)])
        r = engine.research(p)
        self.assertEqual(r['status'],'refuted')
        self.assertGreater(r['investigation']['blocked']['spurious_path'],0)
        c = r['certificate']
        self.assertEqual(proof(c)['rule'],'separator')
        proof(c)['caps'] = [1,1]
        self.rejects(p,c)

    def test_mass_bounded_oracle(self):
        # Independently close every possible orbit on the unit simplex.
        states = [(0,0),(1,0),(0,1)]
        rules = [(a,b,x-a,y-b) for a,b in states[1:] for x,y in states if (a,b)!=(x,y)]
        for n in range(1,len(rules)+1):
            for subset in combinations(rules,n):
                reach = {(0,0)}
                for _ in range(2):
                    reach |= {(a,b) for a,b,u,v in subset if (a+u,b+v) in reach}
                p = motion(subset)
                v = engine.verify(p,trial(p))
                self.assertEqual(v['polarity']=='proof',len(reach)==3)

    def test_kernel_reductions_and_attacks(self):
        p = graph(8,[(j+i,j+(i+1)%4) for i in range(4) for j in (0,4)]+[(3,4)])
        c = trial(p)
        tree = proof(c)['tree']
        self.assertEqual(tree['rule'],'join')
        tree['a'] = list(range(len(p['edges'])))
        self.rejects(p,c)
        p = CASES['sub4']
        c = trial(p)
        self.assertEqual(proof(c)['tree']['rule'],'integrate')
        proof(c)['tree']['child'] = {'rule':'one'}
        self.rejects(p,c)
        p = CASES['add9']
        c = trial(p)
        self.assertEqual(proof(c)['rule'],'fibers')
        proof(c)['inverse'][0][0] += 1
        self.rejects(p,c)
        p = CASES['add1']
        c = trial(p)
        proof(c)['blocks'][0].reverse()
        self.rejects(p,c)

    def test_finite_witness_enumeration(self):
        for name in ('add2','add3','add4'):
            p = CASES[name]
            c = trial(p)
            w = engine.verify(p,c)['counterexample']
            n,q = len(p['equations'][0]),w['order']
            sol = [x for x in product(range(q),repeat=n) if all(
                sum(a*b for a,b in zip(x,row))%q == 0 for row in p['equations'])]
            count = sum(set(x)<=set(w['subset']) for x in sol)
            self.assertEqual((count,len(sol)),(w['favorable'],w['total']))
            self.assertLess(Fraction(count,len(sol)),Fraction(len(w['subset']),q)**n)
            proof(c)['subset'] = [0]
            self.rejects(p,c)

    def test_window_upper_lower_do_not_substitute_for_each_other(self):
        p = CASES['packing4']
        c = trial(p)
        self.assertEqual(engine.verify(p,c)['density'],'17/35')
        for key in ('period','window'):
            bad = deepcopy(c)
            del proof(bad)[key]
            self.rejects(p,bad)
        proof(c)['window']['holes'] += 1
        self.rejects(p,c)
        for off in ('period_synthesis','local_bounds'):
            r = engine.research(p,ablate=['native_probe',off,'correlations'],budget=500)
            self.assertEqual(r['status'],'open')
        w = CASES['color4']
        c = trial(w)
        self.assertEqual(engine.verify(w,c)['polarity'],'refutation')
        self.rejects(dict(w,colors=3),c)

    @skipUnless(find_spec('scipy'),'optional numerical search')
    def test_optimizer_is_untrusted(self):
        p = CASES['packing8']
        c = trial(p)
        with patch('frontier.forge.correlations._proposal',side_effect=AssertionError):
            self.assertEqual(engine.verify(p,c)['density'],'33/50')
        proof(c)['cancellation'][0][-1] += 1
        self.rejects(p,c)

    def test_distance_graph_cycle_oracle(self):
        # Any interval of a+b coprime steps contains a cycle. Enumerate
        # its independent sets and check repeatability across the seam.
        for a,b in combinations(range(1,7),2):
            n = a+b
            shapes = [[0,a],[0,b]]
            legal = [w for w in product(range(2),repeat=n)
                     if all(not (w[i] and w[(i+a)%n]) for i in range(n))]
            best = max(map(sum,legal))
            p = dict(kind='avoidance_density',shapes=shapes)
            self.assertEqual(engine.verify(p,trial(p))['density'],str(Fraction(best,n)))
            u = color(2,shapes)
            self.assertEqual(engine.verify(u,trial(u))['polarity']=='proof',2*best==n)

    def test_scout_aliases_transfer_and_replay(self):
        g,p = grid()
        source = dict(problem=g,certificate=engine.research(g)['certificate'])
        q = dict(candidates=[dict(id='sum',problem=p)],budget=100)
        self.assertEqual(scout(q)['results']['sum']['status'],'open')
        r = invoke('SCOUT',dict(q,sources=[source]))
        c = r['results']['sum']['certificate']
        self.assertEqual(proof(c)['rule'],'transport')
        self.assertTrue(engine.verify(p,c)['accepted'])
        proof(c)['source']['certificate']['problem'] = 'unrelated'
        self.rejects(p,c)
        source['certificate']['problem'] = 'unrelated'
        with self.assertRaises(ValueError):
            scout(dict(q,sources=[source]))
        batch = [dict(id=str(i),problem=CASES['packing'+str(i)]) for i in (6,0,2,4)]
        r = scout(dict(candidates=batch,budget=450))
        self.assertEqual(r['aliases'],{'2':'0'})
        self.assertEqual(sum(row['work'] for row in r['results'].values()),r['work'])
        self.assertLessEqual(r['work'],450)
        self.assertEqual(r['text_status'],'open')
        self.assertTrue(any(row['certificate'] for row in r['results'].values()))

    def test_circular_reformulation_across_a_chain(self):
        spec = dict(statement='Find a bound',gaps=[dict(id='g',question='Does the inequality hold?')])
        ideas = [dict(action='approach',id='Q'+str(i),gap='g',test=CASES[name],idea=name,
                      discriminator='test consequence',bridge='compare') for i,name in enumerate(
                      ('packing0','add1','packing2','moves4'))]
        for i,row in enumerate(ideas):
            if i:
                row['via'] = ['Q'+str(i-1)]
        r = run(spec,ideas)
        self.assertEqual(r['direction']['blocked']['circular_reduction'],1)
        self.assertEqual(r['direction']['blocked']['missing_premise'],1)
        self.assertEqual(len(r['steps']),2)

    def test_envelopes_and_forged_uniformity(self):
        table,spent = envelopes.frontier(1000)
        self.assertLessEqual(spent,1000)
        with patch.object(envelopes,'threshold',side_effect=AssertionError):
            claims = envelopes.replay(table)['lower_bounds']
        self.assertIn(dict(even_q_at_least=48,four_times_copies_at_least='q-6'),claims)
        self.assertIn(dict(even_q_at_least=28,copies_per_q='1/6'),claims)
        for change in ({'threshold':2},{'split':2},{'axes':4}):
            with self.assertRaises(ValueError):
                envelopes.replay([table[0]|change])
        table[1]['chain'][0] = [1,1000000]
        with self.assertRaises(ValueError):
            envelopes.replay([table[1]])

    def test_graph_profile_against_direct_quadruple_counts(self):
        # Exercise the graph-to-inequality step independently of contraction.
        rng = Random(37)
        for q in (2,4,6):
            n = q*q+q+1
            edges = list(combinations(range(n),2))
            for _ in range(6):
                adj = [set() for i in range(n)]
                for u,v in rng.sample(edges,q*(q+1)**2//2+1):
                    adj[u].add(v)
                    adj[v].add(u)
                C = sum(v in adj[u] and w in adj[v] and z in adj[w] and u in adj[z]
                        for a,b,c,d in combinations(range(n),4)
                        for u,v,w,z in ((a,b,c,d),(a,c,b,d),(a,b,d,c)))
                delta = [max(q+1-len(a),0) for a in adj]
                high = {i for i,a in enumerate(adj) if len(a)>q+1}
                H = sum(len(adj[i])-q-1 for i in high)
                norm = sum(x*x for x in delta)
                y = [sum(delta[j] for j in a) for a in adj]
                self.assertEqual(sum(delta),H+q-1)
                self.assertLessEqual(norm,3*H+4*C-3)
                self.assertGreaterEqual(sum(y[i] for i in high),q*H-4*C)
                self.assertLessEqual(sum(x*x for x in y),sum(delta)**2+(q-1+2*C)*norm)

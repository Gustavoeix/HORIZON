"""Independent generated correctness controls, separate from the locked feature benchmark."""
import copy
import itertools
import random
import unittest
from frontier.forge import discovery_graph as graph
from frontier.forge.engine import verify as public_verify, research
from frontier.forge.evolve51 import discover, verify as word_verify


def valuations(atoms):
    for row in itertools.product((0,1),repeat=len(atoms)):
        yield {a for a,v in zip(atoms,row) if v}


def satisfies(p,t):
    if not set(p['facts']) <= t: return False
    for e in p['edges']:
        body=set(e['premises']) <= t
        if e['relation']=='incompatible':
            if body:return False
        elif e['relation']=='equivalent':
            if body != (e['conclusion'] in t):return False
        elif body and e['conclusion'] not in t:return False
    return True


def make(i):
    A=list('pqrst'); rng=random.Random(1215020+i)
    edges=[]
    for _ in range(i%10):
        e={'relation':rng.choice(['equivalent','implies','incompatible','sufficient']),
           'premises':rng.sample(A,rng.randrange(4))}
        if e['relation']!='incompatible':e['conclusion']=rng.choice(A)
        edges.append(e)
    return {'kind':'research_hypergraph','atoms':A,'goal':rng.choice(A),'facts':rng.sample(A,i%4),'edges':edges}


def has_length_four_cycle(rules):
    """Directed topological peeling over all words of lengths exactly 4 (chosen rules preserve length)."""
    pool=list(itertools.product('ab',repeat=4));adj={v:set() for v in pool}
    for w in pool:
        for u,v in rules:
            for j in range(1+len(w)-len(u)):
                if tuple(w[j:j+len(u)])==tuple(u):
                    adj[w].add(w[:j]+tuple(v)+w[j+len(u):])
    deg=dict.fromkeys(pool,0)
    for v in pool:
        for y in adj[v]:deg[y]+=1
    live=[v for v in pool if not deg[v]];popped=0
    while live:
        y=live.pop();popped+=1
        for z in adj[y]:
            deg[z]-=1
            if not deg[z]:live.append(z)
    return popped<len(pool)


class IndependentTruth(unittest.TestCase):
    def test_seeded_horn_against_all_assignments_and_changed_premises(self):
        for i in range(96):
            p=make(i)
            r=graph.run(p,budget=200)
            entails=all(p['goal'] in t or not satisfies(p,t) for t in valuations(p['atoms']))
            self.assertEqual(r['status'],'verified' if entails else 'refuted')
            self.assertTrue(graph.verify(p,r['certificate'])['accepted'])
            if p['facts']:
                q=copy.deepcopy(p);q['facts']=q['facts'][:-1]
                self.assertFalse(graph.verify(q,r['certificate'])['accepted'])
                z=graph.run(q,budget=200,checkpoint=r['graph_checkpoint'])
                self.assertEqual(z['status'],'verified' if all(q['goal'] in t or not satisfies(q,t) for t in valuations(q['atoms'])) else 'refuted')

    def test_refuted_horn_leaf_cannot_discharge_goal_or_conjunction(self):
        p={'kind':'research_hypergraph','atoms':['p'],'goal':'p','edges':[],'facts':[]}
        r=research(p,budget=32)
        self.assertEqual(r['status'],'refuted')
        self.assertTrue(public_verify(p,r['certificate'])['accepted'])
        q=copy.deepcopy(p);q['evidence']={'p':{'problem':p,'certificate':r['certificate']}}
        self.assertFalse(graph.verify(q,r['certificate'])['accepted'])
        together={'kind':'all_of','goals':[p]}
        from frontier.forge.ir import Obligation
        injected={'kind':'conjunction','children':{Obligation.parse(p).key:r['certificate']}}
        self.assertFalse(public_verify(together,injected)['accepted'])

    def test_exact_cycle_negative_controls(self):
        words=list(itertools.product('ab',repeat=2))
        individual=list(itertools.product(words,repeat=2))
        claimed=0; cyclic=0
        for rules in itertools.combinations(individual,2):
            p={'objects':{'W':{'type':'finite_alphabet','symbols':['a','b']}},
               'target':{'type':'termination','on':'W'},
               'relations':[{'type':'substring_rewrite_rules','on':'W','pairs':[{'lhs':list(u),'rhs':list(v)} for u,v in rules]}]}
            r=discover(p,budget=32)
            if r['certificate']:
                claimed+=1
                self.assertTrue(word_verify(p,r['certificate']))
            if has_length_four_cycle(rules):
                cyclic+=1;self.assertIsNone(r['certificate'])
        self.assertGreater(claimed,0);self.assertGreater(cyclic,0)
if __name__=='__main__': unittest.main()

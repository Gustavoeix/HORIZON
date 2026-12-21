import copy
import itertools
import unittest
from frontier.forge import ideas54 as i


def q(head, *atoms):
    return {'head':list(head), 'body':[a.split() for a in atoms]}


def graph_case():
    return {'kind':i.KIND,'signature':{'edge':2},'target':q('ae','edge a b','edge b c','edge c d','edge d e'),
            'views':{'pair':q('pr','edge p q','edge q r')},'max_atoms':2}


def run_query(query,db):
    vs=sorted(set(x for a in query['body'] for x in a[1:]))
    out=set()
    for row in itertools.product(range(2),repeat=len(vs)):
        e=dict(zip(vs,row))
        if all(tuple(e[x] for x in a[1:]) in db[a[0]] for a in query['body']):
            out.add(tuple(e[x] for x in query['head']))
    return out


class Ideas54(unittest.TestCase):
    def test_synthesized_plan_arbitrary_relations(self):
        p=graph_case()
        result=i.discover(p)
        self.assertEqual(result['status'],'verified')
        c=result['certificate']
        self.assertTrue(i.verify(p,c))
        self.assertEqual(c['plan']['body'],[['pair','a','c'],['pair','c','e']])
        # A genuinely separate semantic oracle, not replay's homomorphism code.
        for mask in range(16):
            edge={divmod(j,2) for j in range(4) if mask & 1<<j}
            db={'edge':edge}
            self.assertEqual(run_query(p['target'],db),run_query(c['plan'],{'pair':run_query(p['views']['pair'],db)}))

    def test_invents_unnamed_concept_from_target(self):
        p=graph_case();p['views']={}
        o=i.discover(p)
        self.assertEqual(o['method'],'repeated_concept_invention')
        c=o['certificate']
        self.assertTrue(i.verify(p,c)); self.assertEqual(len(c['concept']['body']),2)
        self.assertEqual({a[0] for a in c['plan']['body']},{'_invented'})
        for mask in range(16):
            edge={divmod(j,2) for j in range(4) if mask & 1<<j}
            db={'edge':edge,'_invented':set()}
            db['_invented']=run_query(c['concept'],db)
            self.assertEqual(run_query(c['plan'],db),run_query(p['target'],db))
        bad=copy.deepcopy(c);bad['concept']['body'][1][1]=bad['concept']['body'][0][1]
        self.assertFalse(i.verify(p,bad))

    def test_generalization_with_new_signature_and_redundant_witness(self):
        p={'kind':i.KIND,'signature':{'orders':2,'contains':2,'vegan':1},'max_atoms':2,
           'target':q('ak','orders a b','contains b k','vegan k'),
           'views':{'orderItem':q('xs','orders x d','contains d s','orders x e'),'approved':q('z','vegan z')}}
        c=i.discover(p)['certificate']
        self.assertTrue(i.verify(p,c))
        self.assertEqual(len(c['plan']['body']),2)
        self.assertEqual({a[0] for a in c['plan']['body']},{'approved','orderItem'})

    def test_hidden_join_is_not_implied(self):
        p={'kind':i.KIND,'signature':{'R':2,'S':2},'target':q('xz','R x y','S y z'),'views':{
          'left':q('x','R x y'),'right':q('z','S y z')},'max_atoms':2}
        result=i.discover(p)
        self.assertIsNone(result['certificate'])
        self.assertEqual(result['status'],'open');self.assertGreater(result['stats']['proposals_replayed'],0)
        db={'R':{(0,0)},'S':{(1,1)}}
        self.assertEqual(run_query(p['target'],db),set())
        self.assertEqual(run_query(q('xz','left x','right z'),{k:run_query(v,db) for k,v in p['views'].items()}),{(0,1)})

    def test_independent_replay_adversaries(self):
        p=graph_case();c=i.discover(p)['certificate']
        for mutation in ['wrong source','head swap','wrong shared witness','removed call','primitive leakage','forged concept']:
            b=copy.deepcopy(c)
            if mutation=='wrong source':b['source']='other'
            if mutation=='head swap':b['plan']['head'].reverse()
            if mutation=='wrong shared witness':b['forward']['a']='e'
            if mutation=='removed call':b['plan']['body'].pop()
            if mutation=='primitive leakage':b['plan']['body'][0][0]='edge'
            if mutation=='forged concept':b['concept']=q('a','edge a x')
            self.assertFalse(i.verify(p,b),mutation)

    def test_limits_and_unknown_semantics(self):
        p=graph_case()
        for n in (0,1,2):
            o=i.discover(p,budget=n)
            self.assertEqual((o['status'],o['work']),('open',n))
        p['max_atoms']=1;self.assertEqual(i.discover(p)['status'],'open')
        p['negated']=['edge']
        with self.assertRaises(ValueError):i.discover(p)
        p=graph_case();p['target']['head']=['ghost']
        with self.assertRaises(ValueError):i.discover(p)

    def test_alpha_renamed_boolean_and_asymmetric_hidden_witness(self):
        p={'kind':i.KIND,'signature':{'L':2,'N':1},'max_atoms':1,
           'target':q('','L u v','N v'),'views':{'markedNeighbour':q('r','L r s','N s')}}
        c=i.discover(p)['certificate']
        self.assertTrue(i.verify(p,c));self.assertEqual(c['plan']['head'],[])
        p['target']=q('','L first second','N second')
        self.assertFalse(i.verify(p,c));self.assertTrue(i.verify(p,i.discover(p)['certificate']))

    def test_indexed_construction_avoids_unrestricted_subset_search(self):
        # 23 eligible two-edge calls have 8,388,607 nonempty subsets. We do
        # not enumerate this space: the budget covers 129 observed work units.
        n=24; p=graph_case();p['max_atoms']=n//2;p['target']={
            'head':['p0','p24'],'body':[['edge',f'p{j}',f'p{j+1}'] for j in range(n)]}
        o=i.discover(p,budget=160)
        self.assertEqual(o['status'],'verified')
        self.assertEqual(o['stats']['canonical_calls'],23)
        self.assertEqual(o['stats']['proposals_replayed'],1)
        self.assertEqual(len(o['certificate']['plan']['body']),12)
        self.assertTrue(i.verify(p,o['certificate']))
        # Same length, no predeclared two-step view: discover an auxiliary
        # concept from the query itself, then check its semantics.
        p['views']={}
        c=i.discover(p,budget=2500)['certificate']
        self.assertTrue(i.verify(p,c));self.assertGreaterEqual(len(c['concept']['body']),2)

    def test_concept_mining_not_restricted_to_linear_paths(self):
        p={'kind':i.KIND,'signature':{'owns':2,'blue':1,'pair':2},'views':{},'max_atoms':3,
           'target':q('xy','owns x a','blue a','pair x y','owns y b','blue b')}
        c=i.discover(p)['certificate']
        self.assertTrue(i.verify(p,c))
        self.assertEqual({a[0] for a in c['concept']['body']},{'owns','blue'})
        self.assertEqual(len(c['concept']['head']),1)

    def test_cover_ablation_same_vocabulary_same_checker(self):
        p=graph_case();n=12;p['max_atoms']=6
        p['target']={'head':['p0','p12'],'body':[['edge',f'p{k}',f'p{k+1}'] for k in range(n)]}
        _,t,vs,cap=i.parse(p);m=i.Meter(20000)
        calls=sorted({(name,*(w[x] for x in h)) for name,(h,b) in vs.items()
                      for w in i.witnesses(b,t[1],{},m)})
        cert=None; submitted=0
        for k in range(1,cap+1):
            for sub in itertools.combinations(calls,k):
                m.pay()
                if not set(t[0]) <= i.vars_(sub):
                    continue
                submitted+=1
                cert=i.certification(p,t,(t[0],sub),vs,None,m)
                if cert:break
            if cert:break
        new=i.discover(p,budget=20000)
        self.assertTrue(i.verify(p,cert) and i.verify(p,new['certificate']))
        self.assertEqual((submitted,new['stats']['proposals_replayed']),(207,1))
        self.assertEqual((m.n,new['work']),(1833,63))

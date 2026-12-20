"""Synthetic engineering regressions; no open-problem solve-rate benchmark."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import random
from fractions import Fraction
import proofsearch as S
import abstraction49 as A
import analysis49 as N
import theorem49 as T
import research49 as R
import discovery4 as D
import aion,hermes

def clone(x):return json.loads(S.canonical(x))
def atom(x,*t):return ['atom',x,*t]
def imp(x,y):return ['imp',x,y]
def prob(a,g,**kw):return dict(assumptions=a,goal=g,**kw)
def route(i,kind,task,depends=(),**kw):return dict(id=i,engine=dict(kind=kind,task=task,**kw),translation='synthetic exact encoding',lift='synthetic exact lift',depends_on=list(depends))
def sq():return {'variables':['x','y'],'maps':[[[[1,[1,0]],[1,[0,0]]],[[1,[0,1]],[2,[1,0]],[1,[0,0]]]]],'initial':[[0,0]],'degree':2,'goal':[[1,[2,0]],[-1,[0,1]]]}
def box(p):return {'variables':['x'],'poly':p,'box':[[0,1]]}
def lemma():
 a,b,c=map(atom,'ABC');p=prob([imp(a,b),imp(b,c)],imp(a,c),logic='intuitionistic');r=S.run(p);return clone(T.pack(p,r['certificate'],'synthetic fixture','checked logical replay',['logic']))
def chain(n=8):
 a=[atom('p'+str(i)) for i in range(n+1)];return prob([a[0]]+[imp(x,y) for x,y in zip(a,a[1:])],a[-1])

class Abstraction(unittest.TestCase):
 def test_discover_square(self):
  p=sq();r=A.search(p);self.assertEqual(r['status'],'proved');self.assertTrue(A.verify(p,clone(r['certificate']))['goal_proved'])
 def test_no_goal(self):
  p=sq();p.pop('goal');r=A.search(p);self.assertEqual(r['status'],'invariants');self.assertTrue(A.verify(p,r['certificate'])['valid'])
 def test_non_inductive_false_goal(self):
  p=sq();p['goal']=[[1,[1,0]]];r=A.search(p);self.assertNotEqual(r['status'],'proved');self.assertEqual(A.witness(p)['status'],'refuted')
 def test_tampered_base(self):
  p=sq();r=A.search(p);c=clone(r['certificate']);c['basis'][0].append([1,[0,0]]);self.assertFalse(A.verify(p,c)['valid'])
 def test_tampered_transition(self):
  p=sq();c=clone(A.search(p)['certificate']);c['pullbacks'][0][0][0]='2';self.assertFalse(A.verify(p,c)['valid'])
 def test_tampered_lift(self):
  p=sq();c=clone(A.search(p)['certificate']);c['goal_certificate']['evidence']=['0'];self.assertFalse(A.verify(p,c)['valid'])
 def test_task_binding(self):
  p=sq();c=A.search(p)['certificate'];p['initial']=[[1,0]];self.assertFalse(A.verify(p,c)['valid'])
 def test_two_branches(self):
  p={'variables':['x','y'],'maps':[[[[1,[1,0]],[1,[0,0]]],[[1,[0,1]],[1,[0,0]]]],[[[2,[1,0]]],[[2,[0,1]]]]],'initial':[[0,0],[1,1]],'degree':1,'goal':[[1,[1,0]],[-1,[0,1]]]};r=A.search(p);self.assertEqual(r['status'],'proved');self.assertEqual(len(r['certificate']['pullbacks']),2)
 def test_second_branch_invalidates(self):
  p=sq();p['maps'].append([[[1,[1,0]],[1,[0,0]]],[[1,[0,1]]]]);self.assertNotEqual(A.search(p)['status'],'proved');self.assertEqual(A.witness(p)['status'],'refuted')
 def test_nonlinear_map(self):
  p={'variables':['x','y'],'maps':[[[[1,[2,0]]],[[1,[0,2]]]]],'initial':[[2,2]],'degree':2,'goal':[[1,[1,0]],[-1,[0,1]]]};r=A.search(p);self.assertNotEqual(r['status'],'refuted') # bounded-degree closed subspace may miss nonlinear ideal invariants
 def test_many_invariants(self):
  p={'variables':['x','y'],'maps':[[[[1,[1,0]]],[[1,[0,1]]]]],'initial':[[0,0]],'degree':5,'goal':[[1,[5,0]]]};r=A.search(p);self.assertEqual(r['status'],'proved');self.assertGreater(r['verification']['invariants'],12)
 def test_witness_replay(self):
  p=sq();p['goal']=[[1,[1,0]]];r=A.witness(p);self.assertTrue(A.verify_witness(p,r['certificate'])['valid']);c=dict(r['certificate'],final=['0','0']);self.assertFalse(A.verify_witness(p,c)['valid'])
 def test_bound_unknown(self):
  r=A.search(sq(),work=100);self.assertEqual(r['status'],'unknown')
 def test_bad_dimensions(self):
  p=sq();p['maps'][0].pop();self.assertRaises(ValueError,A.search,p)

class Analysis(unittest.TestCase):
 def test_sum_cubes(self):
  p={'poly':[[1,[3]]]};r=N.summation(p);self.assertTrue(N.sum_verify(p,r['certificate'])['valid']);self.assertEqual(r['certificate']['antidifference'],[['1/4',[4]],['-1/2',[3]],['1/4',[2]]])
 def test_sum_start(self):
  p={'poly':[[1,[1]]],'start':3};r=N.summation(p);self.assertTrue(N.sum_verify(p,r['certificate'])['valid'])
 def test_sum_zero(self):
  p={'poly':[]};r=N.summation(p);self.assertEqual(r['certificate']['antidifference'],[])
 def test_sum_tamper(self):
  p={'poly':[[1,[1]]]};c=N.summation(p)['certificate'];c['antidifference'].append([1,[0]]);self.assertFalse(N.sum_verify(p,c)['valid'])
 def test_sum_generated(self):
  rng=random.Random(49)
  for _ in range(24):
   cs=[rng.randrange(-7,8) for _ in range(6)];a=rng.randrange(-3,4);p={'poly':[[c,[i]] for i,c in enumerate(cs)],'start':a};r=N.summation(p);self.assertEqual(r['status'],'proved');q=r['certificate']['antidifference']
   for n in range(a,a+7):self.assertEqual(sum(Fraction(c)*n**e[0] for c,e in q),sum(sum(c*k**i for i,c in enumerate(cs)) for k in range(a,n)))
 def test_box_subdivide(self):
  p=box([[1,[2]],[-1,[1]],['1/4',[0]]]);r=N.box_search(p);self.assertEqual(r['status'],'proved');self.assertGreater(r['nodes'],1);self.assertTrue(N.box_verify(p,r['certificate'])['valid'])
 def test_box_negative(self):
  p=box([[1,[2]],[-1,[1]],['1/8',[0]]]);r=N.box_search(p);self.assertEqual(r['status'],'refuted');self.assertTrue(N.box_verify(p,r['certificate'])['valid'])
 def test_box_wrong_witness(self):
  p=box([[1,[2]],[-1,[1]],['1/8',[0]]]);c=N.box_search(p)['certificate'];c['evidence']=['0'];self.assertFalse(N.box_verify(p,c)['valid'])
 def test_box_fake_leaf(self):
  p=box([[1,[2]],[-1,[1]],['1/4',[0]]]);c=N.box_search(p)['certificate'];c['evidence']=['leaf'];self.assertFalse(N.box_verify(p,c)['valid'])
 def test_box_unknown_at_depth_zero(self):
  p=box([[1,[2]],[-1,[1]],['1/4',[0]]]);self.assertEqual(N.box_search(p,depth=0)['status'],'unknown')
 def test_box_multivariate(self):
  p={'variables':['x','y'],'poly':[[1,[2,0]],[1,[0,2]],[1,[0,0]]],'box':[[-1,1],[-2,2]]};r=N.box_search(p);self.assertEqual(r['status'],'proved');self.assertTrue(N.box_verify(p,r['certificate'])['valid'])
 def test_box_singleton(self):
  p=box([[1,[2]]]);p['box']=[[2,2]];self.assertEqual(N.box_search(p)['status'],'proved')
 def test_box_reversed(self):
  p=box([]);p['box']=[[2,1]];self.assertRaises(ValueError,N.box_search,p)

class Theorem(unittest.TestCase):
 def test_retrieve_multi_premise(self):
  x,y,z=map(atom,'XYZ');r=T.candidates(prob([imp(x,y),imp(y,z)],imp(x,z)),[lemma()]);self.assertEqual(r[0]['matched_premises'],2);self.assertEqual(r[0]['mapping'],{'atom:0:A':'X','atom:0:B':'Y','atom:0:C':'Z'})
 def test_quantified_match(self):
  p=prob([['all','x',atom('P',['v','x'])]],atom('P',['c','a']));r=S.run(p);rec=clone(T.pack(p,r['certificate'],'fixture','checked'));q=prob([['all','y',atom('Q',['v','y'])]],atom('Q',['c','b']));rank=T.candidates(q,[rec]);self.assertEqual(rank[0]['matched_premises'],1);self.assertEqual(rank[0]['mapping']['atom:1:P'],'Q')
 def test_record_tamper(self):
  r=lemma();r['source']='changed';self.assertRaises(ValueError,T.validate,r)
 def test_library_duplicate(self):
  r=lemma();self.assertRaises(ValueError,T.library,[r,r])
 def test_library_save_reload_cas(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'library.json';r=lemma();h=T.save(p,[r]);self.assertEqual(T.load(p),[r]);self.assertRaises(ValueError,T.save,p,[],None);T.save(p,[],h);self.assertEqual(T.load(p),[])
 def test_application_replay(self):
  rec=lemma();m={'atom:0:A':'X','atom:0:B':'Y','atom:0:C':'Z'};x,y,z=map(atom,'XYZ');p=prob([imp(x,y),imp(y,z)],imp(x,z));aug=T.augmented(p,[T.check_mapping(rec,m)]);c=dict(problem=S.digest(p),imports=[dict(record=rec,mapping=m)],proof=S.run(aug)['certificate']);self.assertTrue(T.verify_application(p,clone(c))['valid']);c['imports'][0]['mapping']['atom:0:A']='W';self.assertFalse(T.verify_application(p,c)['valid'])
 def test_cannot_remove_premise(self):
  rec=lemma();p=prob([],imp(atom('A'),atom('C')));q=T.augmented(p,[T.rule(rec['problem'])]);self.assertEqual(S.run(q)['status'],'unknown')
 def test_classical_not_intuitionistic(self):
  a=atom('A');p=prob([],[ 'or',a,['not',a]]);r=S.run(p);rec=T.pack(p,r['certificate'],'fixture','checked');q=prob([],p['goal'],logic='intuitionistic');self.assertEqual(T.candidates(q,[rec]),[])
 def test_extract(self):
  p=chain(5);r=S.run(p);rows=T.extract(p,r['certificate'],'fixture','checked');self.assertGreaterEqual(len(rows),2);self.assertTrue(all(T.validate(x)==x for x in rows))
 def test_exact_leaves_not_portable(self):
  p=prob([],['exact','L'],exact_tasks={'L':dict(kind='quadratic',variables=['x'],poly=[[1,[2]]])});r=S.run(p);self.assertEqual(r['status'],'proved');self.assertRaises(ValueError,T.pack,p,r['certificate'],'fixture','checked')
 def test_unknown_symbol_map(self):
  self.assertRaises(ValueError,T.check_mapping,lemma(),{'atom:0:M':'X'})
 def test_search(self):
  p=chain(6);r=T.search(p,[lemma()],steps=100);self.assertEqual(r['status'],'proved');self.assertTrue(T.verify_application(p,r['certificate'])['valid'])
 def test_knowledge_leads_not_proof(self):
  r=T.knowledge('sumset small doubling Erdős','combinatorics');self.assertTrue(r);self.assertTrue(all('literature lead' in x['status'] and x['source'].startswith('https://') for x in r))

class Portfolio(unittest.TestCase):
 def test_resume_logic(self):
  p=dict(routes=[route('a','logic',chain(8),steps=30)],slice=2,expansions=30,actions=20);r=R.advance(p,actions=1);self.assertEqual(r['routes']['a']['status'],'open');self.assertEqual(r['accounting']['expansions'],2)
  while r['routes']['a']['status']=='open':r=R.advance(p,clone(r['snapshot']),actions=1)
  self.assertEqual(r['routes']['a']['status'],'proved');self.assertGreater(r['accounting']['expansions'],2)
 def test_dependency(self):
  p=dict(routes=[route('b','logic',prob([atom('A')],atom('A')),depends=['a']),route('a','summation',{'poly':[[1,[1]]]})]);r=R.advance(p,actions=2);self.assertEqual([x['id'] for x in r['reports']],['a','b']);self.assertEqual(r['routes']['b']['status'],'proved')
 def test_unknown_dependency_blocked(self):
  p=dict(routes=[route('a','logic',prob([],atom('A'))),route('b','summation',{'poly':[[1,[1]]]},depends=['a'])]);r=R.advance(p,actions=8);self.assertEqual(r['routes']['a']['status'],'unknown');self.assertEqual(r['routes']['b']['status'],'pending')
 def test_cycle(self):
  p=dict(routes=[route('a','logic',chain(),depends=['b']),route('b','logic',chain(),depends=['a'])]);self.assertRaises(ValueError,R.start,p)
 def test_cap(self):
  p=dict(routes=[route('a','summation',{'poly':[[1,[3]]]},work=100),route('b','summation',{'poly':[[1,[3]]]},work=100)],work=100);r=R.advance(p,actions=8);self.assertEqual(r['accounting']['work'],100);self.assertEqual(r['routes']['b']['status'],'pending')
 def test_seal(self):
  p=dict(routes=[route('a','summation',{'poly':[[1,[2]]]})]);r=R.advance(p);s=clone(r['snapshot']);s['data']['journal'][0]['work']=0;self.assertRaises(ValueError,R.replay,p,s)
 def test_resealed_fake_status(self):
  p=dict(routes=[route('a','summation',{'poly':[[1,[2]]]})]);r=R.advance(p);s=clone(r['snapshot']);s['data']['journal'][0]['certificate']['antidifference']=[];s['sha256']=S.digest(s['data']);self.assertRaises(ValueError,R.replay,p,s)
 def test_unknown_invariant_no_cert(self):
  p=dict(routes=[route('a','invariant',{'variables':['x'],'maps':[[[[1,[1]],[1,[0]]]]],'initial':[[0]],'degree':1})]);r=R.advance(p);self.assertEqual(r['routes']['a']['status'],'unknown')
 def test_isolated_pilot(self):
  r=D.hybrid(dict(kind='research49',engine={'kind':'summation','task':{'poly':[[1,[2]]]}}));self.assertEqual(r['status'],'proved')
 def test_library_import_binding(self):
  rec=lemma();p=prob(rec['problem']['assumptions'],rec['problem']['goal']);aug=T.augmented(p,[T.rule(rec['problem'])]);c=dict(problem=S.digest(p),imports=[dict(record=rec,mapping={})],proof=S.run(aug)['certificate']);self.assertFalse(R.verify({'kind':'theorem','task':p,'library':[]},c,'proved')['valid'])
 def test_active_and_maieutica(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);case=root/'case.json';state=root/'adaptive';journal=root/'journal';journal.mkdir();original=dict(original='Synthetic invariant fixture.',assumptions=['x=0,y=0 initially'],obstacle='derive invariant',sufficient='square identity');packet=hermes.start(original);aion.control(case,original,packet=packet,checkpoints=4,tokens=100)
   p=dict(routes=[route('a','invariant',sq())]);before=case.read_bytes();r=R.active(case,original,packet['sha256'],p);self.assertEqual(case.read_bytes(),before);self.assertEqual(r['routes']['a']['status'],'proved')
   proposal=dict(id='route',mechanism='polynomial invariant',method='direct',evidence='hypothesis',cost=1,residual=2,obligation='derive y=x^2',lift='encoded recurrence is the fixture',pilot='inductive invariant',falsifier='reachable violation',track='deductive',convergence=dict(kind='close_obligation',scope='universal',goals=['target'],remaining='derive invariant',bridge='induction'))
   row=dict(parent=packet['sha256'],proposal_id='route',engine=p['routes'][0]['engine'],claim='proved',certificate=r['snapshot']['data']['journal'][0]['certificate'],translation='exact fixture',lift='base and all transitions')
   req=dict(domain='algebra',proposals=[proposal],adaptive45=dict(state_dir=str(state)),convergence=dict(target_scope='universal',recent=[]),graph=dict(nodes={'target':1},routes=[]),maieutica=dict(state_dir=str(state),mission='synthetic'),research49_evidence=[row],research49_knowledge={'query':'sumset'})
   plan=D.plan_case(case,original,req);self.assertTrue(plan['maieutica']['research_data']['research49_evidence'][0]['verification']['valid']);self.assertEqual(plan['selected']['evidence'],'hypothesis');self.assertEqual(before,case.read_bytes());self.assertEqual(plan['maieutica'],D.plan_case(case,original,req)['maieutica']);self.assertRaises(ValueError,D.plan_case,case,original,dict(req,research49_evidence=[dict(row,parent='bad')]))
   event=dict(parent=packet['sha256'],method='direct',action='proof',argument='Base and step identities establish the encoded invariant.',depends=[],observed_tokens=2)
   doc=D.commit(case,original,req,event,journal,plan['maieutica']['selected']['id']);self.assertEqual(doc['data']['actions'],1);self.assertEqual(doc['data']['packet']['state']['phase'],'CANDIDATE');self.assertRaises(ValueError,R.active,case,original,packet['sha256'],p)
 def test_frontier(self):
  p=dict(routes=[route('a','logic',chain(8))],slice=1);r=R.advance(p);rows=[dict(parent='live',proposal_id='route',portfolio=p,snapshot=r['snapshot'],translation='fixture',lift='fixture')];self.assertEqual(R.review_frontiers(rows,'live',{'route'})[0]['routes']['a'],'open');self.assertRaises(ValueError,R.review_frontiers,rows,'stale',{'route'})

if __name__=='__main__':
 import sys
 suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]);r=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite)
 if not r.wasSuccessful():sys.exit(1)
 print(json.dumps(dict(passed=r.testsRun,total=r.testsRun,generated_summation_cases=24,scope='engineering regression only; no research performance claim')))

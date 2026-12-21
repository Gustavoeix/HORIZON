import json,tempfile,unittest,sys,hashlib
from pathlib import Path
import intelligence45 as i
import autogenesis45 as a
import evolution as e
import hermes
from copy import deepcopy

class Test(unittest.TestCase):
 def test_history(self):
  h=i.history();self.assertEqual(len(h['feedback']),43);self.assertEqual(len(h['experience']),34);self.assertEqual(len(h['retrospective_audit']),19)
 def test_family(self):self.assertIn('modular',i.tags('finite modular orbits'))
 def test_transfer(self):self.assertGreater(i.estimate(i.history()['feedback'],'arithmetic','modular residue period',i.DEFAULT)['matches'],0)
 def test_prior(self):self.assertEqual(i.estimate([],'arithmetic','unknown',i.DEFAULT)['mean'],.5)
 def test_memory(self):self.assertTrue(i.anamnesis('arithmetic','modular period','periodic residues'));self.assertIn('required',i.anamnesis('arithmetic','modular period','periodic residues')[0])
 def test_newton(self):self.assertEqual(i.hephaestus([0,1,4,9,16])['next_prediction'],25)
 def test_interpolation_not_proof(self):self.assertIn('candidate only',i.hephaestus([1,2,3])['status'])
 def test_identity(self):self.assertTrue(i.identity(['1/2',2,0],['2/4',2])['equal']);self.assertFalse(i.identity([1,2],[1,3])['equal'])
 def test_no_eval(self):
  with self.assertRaises(ValueError):i.identity(['__import__("os")'],[1])
 def test_oracle(self):
  x=i.oracle({'target':1,'a':3,'b':5},[{'goal':'target','needs':['a','b'],'lift':'combined'}]);self.assertEqual(x['critical'][0]['obligation'],'b')
 def test_cycles(self):
  with self.assertRaises(ValueError):i.oracle({'target':1,'a':3},[{'goal':'target','needs':['a'],'lift':'x'},{'goal':'a','needs':['target'],'lift':'y'}])
 def proposal(self,n,mechanism='modular period',track='structural',cost=1):return dict(id=n,mechanism=mechanism,track=track,method='direct',obligation='a',lift='sufficient lift',pilot='pilot',falsifier='false',evidence='exact_pilot',cost=cost,residual=1)
 def test_budget(self):self.assertEqual(i.dialectica([self.proposal('a')],1)['portfolio'],[])
 def test_block(self):self.assertEqual(i.dialectica([self.proposal('a')],3,['modular period'])['portfolio'],[])
 def test_diversity(self):self.assertEqual(len(i.dialectica([self.proposal('a'),self.proposal('b','residue period'),self.proposal('c','invariant','generative')],5)['portfolio']),2)
 def test_no_reuse(self):
  h=i.history()['feedback'];self.assertIn('blocked',i.evaluate(h,h)['status'])
 def test_no_fresh(self):self.assertIn('insufficient',i.evaluate(i.history()['feedback'],[])['status'])
 def test_post_trial(self):
  with tempfile.TemporaryDirectory() as t:
   r=dict(i.history()['feedback'][0]);r.pop('id');r.update(mission='fresh',frontier='f',mechanism='modular period',review='test fixture');defect={k:'fixture' for k in ('component','reproduction','expected','observed','evidence')};x=a.post_trial(t,r,True,defect);self.assertEqual(len(x['maintenance']),1);self.assertFalse(x['learning']['applied']);self.assertEqual(len(a.post_trial(t,r,True,defect)['maintenance']),1)
 def test_qualitative_post_trial(self):
  with tempfile.TemporaryDirectory() as t:
   r=dict(i.history()['feedback'][0]);r.pop('id');r.update(mission='fresh',frontier='same',review='test fixture',outcome='reviewed_success',progress=0,tokens=10)
   for n in range(3):x=a.post_trial(t,dict(r,mechanism='lemma '+str(n)))
   self.assertEqual(x['diagnostic']['issues'],[]);self.assertFalse(x['diagnostic']['literature_trigger'])
 def test_same_frontier_stagnation_after_earlier_success(self):
  with tempfile.TemporaryDirectory() as t:
   r=dict(i.history()['feedback'][0]);r.pop('id');r.update(mission='fresh',frontier='same',review='test fixture',progress=0,tokens=10)
   a.post_trial(t,dict(r,mechanism='lemma',outcome='reviewed_success'))
   for n in range(3):
    a.post_trial(t,dict(r,mechanism='f '+str(n),outcome='inconclusive'))
    if n<2:a.post_trial(t,dict(r,frontier='different',mechanism='success '+str(n),outcome='reviewed_success'))
   x=a.post_trial(t,dict(r,mechanism='f 2',outcome='inconclusive'))
   self.assertIn('frontier stagnation: change mathematical representation, not proof gates',x['diagnostic']['issues']);self.assertTrue(x['diagnostic']['literature_trigger']);self.assertTrue(x['diagnostic']['insights'])
   x=a.post_trial(t,dict(r,mechanism='new lemma',outcome='reviewed_success'))
   self.assertFalse(any('frontier stagnation' in q for q in x['diagnostic']['issues']))
 def test_no_stage_without_evidence(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaises(ValueError):a.stage_policy(t,str(Path(t)/'p.zip'),'release')
 def test_version(self):self.assertEqual(a.version_next('4.5.0'),'4.5.1')
 def test_integrated(self):
  x=i.hypernoesis('arithmetic','modular obstruction',[self.proposal('a')],3,{'target':1},[]);self.assertEqual(x['portfolio']['selected']['id'],'a');self.assertIn('advisory',x['scope'])

class ConvergenceTest(unittest.TestCase):
 proposal=Test.proposal
 def sample(self,name,kind,scope='universal',evidence='hypothesis',goals=None):
  x=self.proposal(name,mechanism=name,track='deductive');x['evidence']=evidence;x['convergence']=dict(kind=kind,scope=scope,goals=goals or [],remaining='open target',bridge='explicit test fixture lift');return x
 def context(self,*recent,scope='universal'):return dict(target_scope=scope,recent=[dict(kind=k,effect=e) for k,e in recent])
 def test_closure_preferred_to_evidence(self):
  f=self.sample('filter','necessary_filter','finite','reviewed_lemma');c=self.sample('closure','close_obligation',goals=['a']);self.assertEqual(i.dialectica([f,c],4)['selected']['id'],'filter');self.assertEqual(i.dialectica([f,c],4,convergence=self.context())['selected']['id'],'closure')
 def test_two_local_trials_require_pivot(self):
  f=self.sample('filter','necessary_filter','finite','reviewed_lemma');r=i.dialectica([f],4,convergence=self.context(('necessary_filter','none'),('finite_pilot','none')));self.assertIsNone(r['selected']);self.assertEqual(r['convergence']['deferred'],['filter']);self.assertTrue(r['convergence']['pivot_required'])
 def test_pivot_selects_exact_witness(self):
  f=self.sample('filter','necessary_filter','finite','reviewed_lemma');c=self.sample('witness','counterexample','exact_witness');r=i.dialectica([f,c],4,convergence=self.context(('necessary_filter','none'),('necessary_filter','none')));self.assertEqual(r['selected']['id'],'witness')
 def test_finite_problem_keeps_finite_search(self):
  f=self.sample('filter','finite_pilot','finite','reviewed_lemma');r=i.dialectica([f],4,convergence=self.context(('finite_pilot','none'),('finite_pilot','none'),scope='finite'));self.assertEqual(r['selected']['id'],'filter')
 def test_real_reduction_resets_pivot(self):
  f=self.sample('filter','necessary_filter','finite');r=i.dialectica([f],4,convergence=self.context(('necessary_filter','none'),('necessary_filter','reduced')));self.assertEqual(r['selected']['id'],'filter')
 def test_finite_proof_not_universal(self):
  f=self.sample('filter','complete_proof','finite');self.assertRaises(ValueError,i.dialectica,[f],4,convergence=self.context())
 def test_finite_proof_allowed_for_finite_target(self):
  f=self.sample('proof','complete_proof','finite');self.assertEqual(i.dialectica([f],4,convergence=self.context(scope='finite'))['selected']['id'],'proof')
 def test_graph_conditional_gain(self):
  a=self.sample('a','close_obligation',goals=['a']);b=self.sample('b','close_obligation',goals=['b']);g=dict(nodes={'target':1,'a':1,'b':4},routes=[dict(goal='target',needs=['a','b'],lift='fixture')]);r=i.dialectica([a,b],4,convergence=self.context(),graph=g);self.assertEqual(r['selected']['id'],'b');self.assertEqual(r['convergence']['conditional_gain'],{'a':1,'b':4});self.assertNotIn('established',g)
 def test_no_unknown_goals(self):
  a=self.sample('a','close_obligation',goals=['unknown']);g=dict(nodes={'target':1},routes=[]);self.assertRaises(ValueError,i.dialectica,[a],4,convergence=self.context(),graph=g)
 def test_proof_gates_and_audit_budget_unchanged(self):
  a=self.sample('a','complete_proof');self.assertIsNone(i.dialectica([a],1,convergence=self.context())['selected']);self.assertIsNone(i.dialectica([a],4,blocked=['direct'],convergence=self.context())['selected'])
 def test_missing_annotation_rejected_when_enabled(self):
  self.assertRaises(ValueError,i.dialectica,[self.proposal('a')],4,convergence=self.context())
 def test_legacy_unchanged(self):
  a=self.proposal('a');r=i.dialectica([a],4);self.assertEqual(r['selected'],a);self.assertIn('legacy',r['convergence']['status'])
 def test_integrated_graph(self):
  a=self.sample('a','close_obligation',goals=['target']);r=i.hypernoesis('arithmetic','obstacle',[a],4,{'target':1},[],convergence=self.context());self.assertEqual(r['portfolio']['selected']['id'],'a')

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]);r=unittest.TextTestRunner(stream=sys.stderr).run(suite);print(json.dumps({'passed':r.testsRun-len(r.failures)-len(r.errors),'total':r.testsRun,'scope':'synthetic regression and archival integrity; not research performance'}));sys.exit(not r.wasSuccessful())

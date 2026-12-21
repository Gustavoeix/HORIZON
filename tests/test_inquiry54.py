"""No known domain/contract is required to start; mathematical status needs replay."""
from copy import deepcopy
from unittest import TestCase, mock
from frontier.forge.inquiry54 import step, replay
from frontier.forge import engine

SPEC={'statement':'Do two local update rules produce the same observable at every step?',
      'gaps':[{'id':'intertwiner','question':'Does an exact intertwiner exist?'},
              {'id':'boundary','question':'Can the difference survive the boundary projection?'}]}
def obs(a): return {'matrix':[[a]],'initial':[1],'observables':[[1]]}
def cmp(a,b): return {'kind':'observable_comparison','left':obs(a),'right':obs(b)}
def via(i, test=None, expect='proof', gap='intertwiner'):
    z={'action':'approach','id':i,'gap':gap,'idea':f'Construction {i}',
       'bridge':'If the two representations agree, their terminal observables could agree.',
       'discriminator':'Compare the outputs at all time indices.'}
    if test is not None:z.update(test=test,expect=expect)
    return z
def add(p,cp=None,s=SPEC):
    z=step(s,p,cp)
    assert z['status']=='recorded_conjectural_approach',z
    return z['checkpoint']

class Workbench(TestCase):
    def test_starts_without_named_problem_no_prose_promotion(self):
        s={'statement':'Which partitions explain this phenomenon?', 'gaps':[{'id':'g','question':'Is there a canonical boundary?'}]}
        out=step(s);self.assertEqual(out['work'],0);self.assertEqual(out['feedback']['text_status'],'open')
        self.assertEqual(out['feedback']['typed_goal_status'],'not_supplied')
        cp=add(via('untyped',gap='g'),s=s)
        for p in ({'action':'test','route':'untyped'},{'action':'check_goal'}, {'action':'proof','theorem':True}):
            z=step(s,p,cp);self.assertEqual(z['status'],'rejected');self.assertEqual(z['checkpoint'],cp)
        self.assertTrue(replay(s,cp)['accepted'])
    def test_discriminating_test_selects_informative_route_and_refutes_only_its_own_condition(self):
        cp=None
        for p in [via('weak',cmp(2,2)),via('direct',cmp(2,3)),via('obstruct',cmp(2,3),'refutation'),
                  via('boundary',cmp(2,3),gap='boundary')]: cp=add(p,cp)
        pre=step(SPEC,checkpoint=cp)['feedback']['next_tests'];self.assertEqual(pre[0]['separates_pairs'],1)
        with mock.patch.object(engine,'research',wraps=engine.research) as run:
            z=step(SPEC,{'action':'test','route':pre[0]['route']},cp,budget=5000);self.assertEqual(z['status'],'checked_refutation',z)
            q=step(SPEC,{'action':'test','route':'obstruct'},z['checkpoint'])
            self.assertEqual(q['status'],'reused_checked_test');self.assertEqual(run.call_count,1)
        f=q['feedback'];self.assertEqual(f['text_status'],'open')
        self.assertEqual(f['routes']['weak']['status'],'untested')
        self.assertEqual(f['routes']['direct']['status'],'blocked_on_declared_test')
        self.assertEqual(f['routes']['obstruct']['status'],'condition_met')
        self.assertNotIn('direct',f['gaps'][0]['active_routes'])
        self.assertEqual(f['gaps'][1]['request'],'propose_a_rival')
        with mock.patch.object(engine,'research',side_effect=AssertionError('replay searched')):
            self.assertEqual(replay(SPEC,q['checkpoint'])['feedback'],q['feedback'])
    def test_binding_to_question_target_guards_and_mutations(self):
        s={**SPEC,'goal':cmp(2,2)};cp=add(via('different',cmp(2,3)),s=s)
        z=step(s,{'action':'test','route':'different'},cp)
        self.assertEqual(z['feedback']['typed_goal_status'],'open')
        c=z['checkpoint']['events'][-1]['certificate']
        self.assertEqual(step(s,{'action':'check_goal','certificate':c},z['checkpoint'])['status'],'rejected')
        ok=step(s,{'action':'check_goal'},z['checkpoint']);self.assertEqual(ok['feedback']['typed_goal_status'],'proof')
        self.assertEqual(ok['feedback']['text_status'],'open')
        for tamper in ('spec','native','tag','add_status'):
            d=deepcopy(ok['checkpoint']);other=deepcopy(s)
            if tamper=='spec':other['gaps'][0]['question']+=' Under a stronger assumption?'
            if tamper=='native':d['events'][-1]['certificate']['receipt']={}
            if tamper=='tag':d['events'][-1]['action']='proved'
            if tamper=='add_status':d['events'][-1]['accepted']=True
            self.assertFalse(replay(other,d)['accepted'],tamper)
    def test_partial_and_inconclusive_are_not_proofs(self):
        # A replayable lower bound is not an exact extremum.
        original={'kind':'restricted_linear_image','domains':[[0,2,5]],'weights':[1],'avoid':[]}
        r=step({**SPEC,'goal':original},{'action':'check_goal'})
        self.assertIn(r['feedback']['typed_goal_status'],('partial','open'),r)
        raw={'kind':'unknown_open_fragment','extension':42}
        cp=add(via('not_known',raw))
        with mock.patch.object(engine,'research',wraps=engine.research) as run:
            for budget in (20,20,15):
                w=step(SPEC,{'action':'test','route':'not_known'},cp,budget=budget)
                self.assertEqual(w['status'],'open');cp=w['checkpoint'];self.assertLessEqual(w['work'],budget)
            self.assertEqual(run.call_count,1)
            step(SPEC,{'action':'test','route':'not_known'},cp,budget=21);self.assertEqual(run.call_count,2)
        self.assertEqual(w['feedback']['routes']['not_known']['status'],'inconclusive')
    def test_duplicate_validation_immutable_and_budget(self):
        p=via('first',cmp(3,4));cp=add(p);frozen=deepcopy(cp)
        p['idea']='changed'; self.assertEqual(frozen,cp)
        dup=deepcopy(frozen['events'][0]);dup['id']='second';dup['idea']='  '+dup['idea'].upper()
        self.assertEqual(step(SPEC,dup,cp)['status'],'rejected')
        self.assertEqual(step(SPEC,via('x'),cp,budget=0)['status'],'budget_exhausted')
        self.assertEqual(step(SPEC,via('x'),cp,budget=True)['status'],'rejected')
        self.assertFalse(replay(SPEC,None)['accepted'])
        self.assertEqual(step(SPEC,{'action':'approach','id':2},cp)['checkpoint'],cp)

    def test_checked_contact_with_original_by_two_intermediate_designs(self):
        from frontier.forge.inquiry54 import batch
        def model(scale,rate=2):
            return {'matrix':[[rate]],'initial':[scale],'observables':[[f'1/{scale}']]}
        def rel(x,y): return dict(kind='observable_comparison',left=x,right=y)
        a,b,c=model(1),model(2),model(3)
        for end,expected in [(c,'proof'),(model(3,rate=3),'refutation')]:
            goal=rel(a,end); queue=[{'action':'formalize','goal':goal,'interpretation':'Use three one-coordinate readouts.',
                                     'unverified_assumptions':['The actual process obeys a linear time evolution.']},
                 via('AB',rel(a,b)),via('BC',rel(b,end)),
                 {'action':'test','route':'AB'},{'action':'test','route':'BC'},
                 {'action':'compose_goal','routes':['AB','BC']}]
            out=batch(SPEC,queue,budget=8000)
            self.assertEqual(out['steps'][-1]['status'],'composed_'+expected,out)
            self.assertEqual(out['feedback']['typed_goal_status'],expected)
            self.assertEqual(out['feedback']['typed_goal_source'],'host_proposed_interpretation_not_verified')
            self.assertEqual(out['feedback']['text_status'],'open')
            self.assertEqual(sum(x['work'] for x in out['steps']),out['work'])
            with mock.patch.object(engine,'research',side_effect=AssertionError('replayed by research')):
                self.assertTrue(replay(SPEC,out['checkpoint'])['accepted'])
            forged=deepcopy(out['checkpoint']);forged['events'][-1]['keys'].pop()
            self.assertFalse(replay(SPEC,forged)['accepted'])
            forged=deepcopy(out['checkpoint']);forged['events'][0]['goal']['left']['initial']=[12]
            self.assertFalse(replay(SPEC,forged)['accepted'])
    def test_batch_restore_once_stop_at_failure_and_budget(self):
        from frontier.forge.inquiry54 import batch
        cp=add(via('prior',cmp(2,2)));cp=step(SPEC,{'action':'test','route':'prior'},cp)['checkpoint']
        with mock.patch.object(engine,'verify',wraps=engine.verify) as check:
            out=batch(SPEC,[via('a'),via('b'),via('c')],cp,budget=2)
        self.assertEqual(check.call_count,1)
        self.assertEqual((out['status'],out['work']),('budget_exhausted',2))
        self.assertEqual(set(out['feedback']['routes']),{'prior','a','b'})
        q=batch(SPEC,[via('x'),{'action':'impossible'},via('y')],cp)
        self.assertEqual((q['status'],set(q['feedback']['routes'])),('rejected',{'prior','x'}))
    def test_size_bounds_keep_last_replayable_prefix(self):
        from frontier.forge.inquiry54 import MAX_BYTES,MAX_SPEC,batch
        from frontier.forge.ir import wire
        huge=[{**via('r'+str(i)), 'idea':'i'*3790+str(i),'bridge':'b'*3700,'discriminator':'d'*3800} for i in range(8)]
        first=batch(SPEC,huge); self.assertEqual(first['status'],'batch_complete',first.get('reason'))
        more=[dict(p,id='x'+str(i),idea='j'+p['idea']) for i,p in enumerate(huge)]
        q=batch(SPEC,more,first['checkpoint'])
        self.assertEqual(q['status'],'rejected');self.assertTrue(replay(SPEC,q['checkpoint'])['accepted'])
        self.assertLessEqual(len(wire(q['checkpoint'])),MAX_BYTES)
        self.assertLess(MAX_BYTES+MAX_SPEC,250000)
    def test_automatic_bridge_only_by_explicit_request(self):
        s={**SPEC,'goal':cmp(2,3)}
        skipped=step(s,{'action':'compose_goal'});self.assertEqual(skipped['status'],'open')
        result=step(s,{'action':'compose_goal','routes':[]})
        self.assertEqual(result['status'],'composed_refutation',result)
        self.assertTrue(replay(s,result['checkpoint'])['accepted'])
        forged=deepcopy(result['checkpoint']);forged['events'][0]['certificate']['receipt']['rule']='path'
        self.assertFalse(replay(s,forged)['accepted'])

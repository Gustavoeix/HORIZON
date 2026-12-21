import copy
from unittest import TestCase, mock
from frontier.forge.dialogue52 import step,drive,check_knowledge,rollback
from examples.forge51_host_feedback import SPEC,proposals
from frontier.harness import invoke

def op(s,*xs):return {'op':s,'args':list(xs)}
def ref(n):return {'ref':n}
S={'types':{'V':{'kind':'axis','labels':['a','b']},'T':{'kind':'matrix','source':'V','target':'V'}},
   'objects':{'M':{'type':'T','value':[[1,1],[1,0]]}}}

class DialogueTests(TestCase):
    def test_counterexample_redirects_and_no_resynthesis_on_restore(self):
        r=drive(SPEC,proposals)
        self.assertEqual(r['host_callbacks'],5)
        self.assertEqual([e['status'] for e in r['events']],['refuted_proposal']+['admitted']*3)
        self.assertEqual(r['events'][1]['summary']['dimension'],2)
        self.assertEqual(r['events'][2]['summary']['coefficients'],['1','1'])
        self.assertEqual(r['events'][3]['summary']['value'][0],'34')
        cp=r['checkpoint']
        with mock.patch('frontier.forge.invent52.discover',side_effect=AssertionError),mock.patch('frontier.forge.transport52.discover_transport',side_effect=AssertionError):
            self.assertTrue(check_knowledge(SPEC,cp)['accepted'])
        bad=copy.deepcopy(cp);bad['journal'][0]['evidence']['residual']='0'
        self.assertFalse(check_knowledge(SPEC,bad)['accepted'])
        bad=copy.deepcopy(cp);bad['journal'][2]['evidence']['coefficients'][0]='9'
        self.assertFalse(check_knowledge(SPEC,bad)['accepted'])
        self.assertFalse(check_knowledge(S,cp)['accepted'])
        b=rollback(SPEC,cp,2);self.assertEqual(set(b['feedback']['symbols']),{'observed'})
    def test_live_new_type_parameterized_operator_and_composition(self):
        cp=None
        for p in [dict(action='declare',name='Box',schema={'kind':'record','fields':{'state':'T'}},
                       objects={'box':{'state':[[1,1],[1,0]]}}),
                  dict(action='operator',name='square',params=['u'],body=op('compose',{'param':'u'},{'param':'u'}),
                       witnesses=[ref('M')]),
                  dict(action='define',name='step2',expr=op('square',{'op':'field','arg':ref('box'),'name':'state'})),
                  dict(action='invent',name='steps',matrix=ref('step2'),seed=[1,0]),
                  dict(action='iterate',name='at4',procedure='steps',at=4)]:
            out=step(S,p,cp);self.assertEqual(out['status'],'admitted',out);cp=out['checkpoint']
        self.assertEqual(out['summary']['value'],['34','21'])
        self.assertTrue(check_knowledge(S,cp)['accepted'])
        self.assertEqual(step(S,p|{'name':'alias'},cp)['status'],'duplicate')
        self.assertEqual(step(S,dict(action='define',name='other',expr=op('compose',ref('M'),ref('M'))),cp)['status'],'duplicate')
        self.assertEqual(step(S,dict(action='define',name='compose',expr=ref('M')),cp)['status'],'rejected')
        self.assertEqual(step(S,dict(action='declare',name='Q',schema={'kind':'rational'},objects={'M':0}),cp)['status'],'rejected')
    def test_polynomial_descent_transfer_needs_target_replay(self):
        a={'kind':'guarded_polynomial_descent','variables':['x'],
           'transitions':[{'lower':[1],'matrix':[[1]],'offset':[-1]}]}
        p={'action':'evolve','name':'rank','problem':a}
        r=step(S,p);self.assertEqual(r['status'],'admitted',r)
        z=step(S,{'action':'transfer_program','name':'other','source':'rank','problem':a|{'transitions':[{'lower':[4],'matrix':[[1]],'offset':[-2]}]}},r['checkpoint'])
        self.assertEqual(z['status'],'admitted',z)
        q=step(S,{'action':'transfer_program','name':'fail','source':'rank','problem':a|{'transitions':[{'lower':[0],'matrix':[[1]],'offset':[1]}]}},z['checkpoint'])
        self.assertEqual(q['status'],'open',q);self.assertTrue(check_knowledge(S,q['checkpoint'])['accepted'])
    def test_nominal_axes_and_bounded_program(self):
        s=copy.deepcopy(S)
        s['types'].update(W={'kind':'axis','labels':['a','b']},Q={'kind':'matrix','source':'V','target':'W'},
                          Z={'kind':'matrix','source':'W','target':'W'})
        s['objects'].update(N={'type':'Q','value':[[1,0],[0,1]]},L={'type':'Z','value':[[1,0],[0,1]]})
        bad={'action':'invent','name':'x','matrix':ref('N'),'seed':[1,0]}
        self.assertEqual(step(s,bad)['status'],'rejected')
        bad={'action':'invent_actions','name':'mixed','actions':{'a':ref('M'),'b':ref('L')},
             'seed':[1,0],'observation':[1,0]}
        self.assertEqual(step(s,bad)['status'],'rejected')
        want=dict(action='define',name='power',expr=op('compose',ref('M'),ref('M')))
        self.assertEqual(step(S,want,budget=1)['status'],'rejected')
        self.assertEqual(step(S,{'action':'eval','name':'unsupported'})['status'],'rejected')
    def test_quotients_have_distinct_nominal_carriers(self):
        a=step(S,dict(action='transport',name='q',matrix=ref('M'),seed=[1,0],observables=[[1,0]]))
        self.assertEqual(a['status'],'admitted',a)
        b=step(S,dict(action='invent',name='mixed',matrix=ref('M'),seed={'from':'q','field':'y0'}),a['checkpoint'])
        self.assertEqual(b['status'],'rejected',b)
    def test_word_protocol_original_matrix_result(self):
        s=copy.deepcopy(S);s['objects']['N']={'type':'T','value':[[1,1],[0,1]]}
        p=dict(action='invent_actions',name='machine',actions={'a':ref('M'),'b':ref('N')},seed=[1,0],observation=[1,0])
        a=step(s,p);self.assertEqual(a['status'],'admitted',a)
        b=step(s,dict(action='run_actions',name='output',procedure='machine',word=['a','b','a']),a['checkpoint'])
        self.assertEqual(b['summary']['value'],'3',b)
        self.assertTrue(check_knowledge(s,b['checkpoint'])['accepted'])
    def test_parametric_law_versus_matched_single_example(self):
        s=copy.deepcopy(S);s['types']['Rel']={'kind':'relation','source':'V','target':'V'}
        s['objects']['R']={'type':'Rel','value':[['a','b']]}
        t=op('transpose',ref('R'))
        a=step(s,dict(action='identity_law',name='double',left=op('transpose',t),right=ref('R')))
        self.assertEqual(a['status'],'admitted',a)
        self.assertTrue(check_knowledge(s,a['checkpoint'])['accepted'])
        # These agree for this particular symmetric relation but the normal form
        # must not turn that finite coincidence into an unrestricted equality.
        s['objects']['R']['value']=[['a','a']]
        b=step(s,dict(action='identity_law',name='sym',left=t,right=ref('R')))
        self.assertEqual(b['status'],'open',b)
    def test_public_explore_rollback_and_replay(self):
        p=dict(action='invent',name='steps',matrix=ref('M'),seed=[1,0])
        out=invoke('FORGE EXPLORE',{'spec':S,'proposal':p})
        self.assertEqual(out['status'],'admitted',out)
        req={'spec':S,'checkpoint':out['checkpoint']}
        self.assertTrue(invoke('FORGE EXPLORE VERIFY',req)['accepted'])
        empty=invoke('FORGE EXPLORE UNDO',req|{'keep':0})
        self.assertFalse(empty['feedback']['symbols'])
    def test_optional_drive_failures_not_fabricated_agents(self):
        p=dict(action='absent',name='fail')
        out=drive(S,lambda _:p,max_turns=10)
        self.assertEqual(out['host_callbacks'],2)
        self.assertEqual(out['feedback']['symbols'],{})
        self.assertIsNone(out['host_tokens'])

"""End-to-end negative and positive controls for artifact-driven follow-ups."""
from copy import deepcopy
from fractions import Fraction
from unittest import TestCase, mock
from frontier.forge import dialogue52 as dl
from frontier.harness import invoke

SPEC={'types':{},'objects':{},'goal':'study these dynamics (description only)'}
def P(*pairs):
    return [[c,list(e)] for c,e in pairs]
X=P((1,(1,0))); Y=P((1,(0,1))); ONE=P((1,(0,0)))
D={'variables':['t','area'],'maps':{'tick':[X+ONE,Y+P((2,(1,0)))+ONE]}}
# Different step, different names, different coordinate order. Law is a-b²;
# without permuting coordinates the law learned above does not hold here.
E={'variables':['acc','offset'],'maps':{'jump':[X+P((4,(0,1)),(4,(0,0))),Y+P((2,(0,0)))]}}
A={'states':2,'observe':['zero','one'],'operations':{'z':{'arity':0,'table':[0]},
   's':{'arity':1,'table':[1,0]},'b':{'arity':2,'table':[0,1,1,0]}}}
def auto(name,d,cap=2):
    return dict(action='autonomous',name=name,dynamics=d,max_degree=cap)
def checked(cp):
    return dl.check_knowledge(SPEC,cp)['accepted']

class LiveDiscovery(TestCase):
    def test_transfer_first_without_host_or_target_synthesis(self):
        a=dl.step(SPEC,auto('quadratic',D),budget=5000)
        self.assertEqual(a['status'],'admitted',a)
        ev=a['checkpoint']['journal'][0]['evidence']
        self.assertEqual((ev['degree'],ev['method']),(2,'degree_search'))
        self.assertEqual(a['host_calls'],0)
        b=auto('new_system',E|{'separate':{'initial':[0,0],'target':[0,1]}})
        with mock.patch('frontier.forge.invariants53.discover',side_effect=AssertionError('unnecessary resynthesis')):
            out=dl.step(SPEC,b,a['checkpoint'],budget=5000)
            self.assertEqual(out['status'],'admitted',out)
            self.assertTrue(checked(out['checkpoint']))
        q=out['checkpoint']['journal'][1]['evidence']
        self.assertEqual((q['source'],q['permutation']),('quadratic',[1,0]))
        self.assertEqual(q['certificate']['receipt']['claim'],'unreachable')
        for field,value in [('permutation',[0,1]),('source','absent'),('method','degree_search')]:
            bad=deepcopy(out['checkpoint']);bad['journal'][1]['evidence'][field]=value
            self.assertFalse(checked(bad))
        cut=dl.rollback(SPEC,out['checkpoint'],1)
        self.assertEqual(list(cut['feedback']['symbols']),['quadratic'])
    def test_transfer_refuses_nonseparation_and_wrong_dynamics(self):
        a=dl.step(SPEC,auto('quadratic',D),budget=5000)
        deriv={'action':'derive','name':'candidate','rule':'transport_law','source':'quadratic','max_degree':2}
        for new in (E|{'separate':{'initial':[0,0],'target':[4,2]}},
                    {'variables':['a','b'],'maps':{'bad':[X+ONE,Y+ONE]}}):
            z=dl.step(SPEC,deriv|{'dynamics':new},a['checkpoint'])
            self.assertEqual(z['status'],'open',z)
            self.assertEqual(z['checkpoint'],a['checkpoint'])
        z=dl.step(SPEC,auto('fallback',{'variables':['a','b'],'maps':{'bad':[X+ONE,Y+ONE]}}),a['checkpoint'])
        self.assertEqual(z['status'],'admitted',z)
        self.assertEqual(z['summary']['derivation'],'degree_search')
        self.assertEqual(z['checkpoint']['journal'][-1]['evidence']['degree'],1)
    def test_finite_term_fold_and_refutation_not_admitted_as_program(self):
        def cli(p,cp=None):
            return invoke('FORGE EXPLORE',{'spec':SPEC,'proposal':p,'checkpoint':cp,'budget':10000})
        q=cli(dict(action='investigate',name='fold',problem={'kind':'finite_term_synthesis','algebra':A}))
        self.assertEqual(q['status'],'admitted',q)
        d=cli(dict(action='derive',name='application',rule='evaluate_term',source='fold',
                   nodes=[['z',[]],['s',[0]],['b',[0,1]]]),q['checkpoint'])
        self.assertEqual(d['summary']['observation'],'one')
        mod=deepcopy(A);mod['operations']['s']['table']=[0,1]
        badp=dict(action='investigate',name='false_claim',problem={'kind':'finite_term_equivalence','left':A,'right':mod})
        r=cli(badp,d['checkpoint']);self.assertEqual(r['status'],'refuted_proposal',r)
        self.assertNotIn('false_claim',r['feedback']['symbols'])
        with mock.patch('frontier.forge.explore_routes.solve',side_effect=AssertionError('replay attempted search')):
            self.assertTrue(checked(r['checkpoint']))
        wrong=deepcopy(r['checkpoint']);wrong['journal'][-1]['status']='admitted'
        self.assertFalse(checked(wrong))
        wrong=deepcopy(r['checkpoint']);wrong['journal'][1]['evidence']['observation']='zero'
        self.assertFalse(checked(wrong))
        for replacement in (None, [], "bad", {'polarity':'refutation','certificate':None}):
            wrong=deepcopy(r['checkpoint']);wrong['journal'][-1]['evidence']=replacement
            self.assertFalse(checked(wrong))
    def test_replay_observations_against_original_full_state(self):
        obs={'kind':'polynomial_observation_model','variables':['x','y'],'maps':{'flip':[Y,X]},
             'degree':1,'max_features':2,'observables':[X]}
        x=dl.step(SPEC,dict(action='investigate',name='observer',problem=obs))
        self.assertEqual(x['status'],'admitted',x)
        deriv=dict(action='derive',name='fresh',source='observer',rule='observe_word',initial=['2/3',-8],word=['flip']*3)
        ans=dl.step(SPEC,deriv,x['checkpoint'])
        self.assertEqual(ans['summary']['observations'],['-8'])
        self.assertTrue(checked(ans['checkpoint']))
        self.assertEqual(dl.step(SPEC,deriv|{'word':['bogus']},x['checkpoint'])['status'],'rejected')
        low=dl.step(SPEC,auto('short',D),budget=1);self.assertEqual(low['status'],'open')
        self.assertLessEqual(low['work'],1)

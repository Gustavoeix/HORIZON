"""Engineering regressions only. No open conjectures and no production learning."""
import copy
import json
import random
import tempfile
import unittest
from fractions import Fraction as Q
from pathlib import Path
import domains491 as D
import research49 as R
import theorem491 as T
import theorem49 as T0
import strategy491 as G
import maintenance491 as M
import proofsearch as S
import discovery4 as C
import aion,hermes,autogenesis45,evolution

def clone(x):return json.loads(json.dumps(x))
def atom(x):return ['atom',x]
def poly(*xs):return [[c,[i]] for i,c in enumerate(xs) if c]
def engine(p):return dict(kind='advanced',task=p)
def route(id,p,dep=()):return dict(id=id,engine=engine(p),translation='Exact synthetic encoding.',lift='Checked fixture theorem only.',depends_on=list(dep))
def graph():return dict(nodes={'target':1,'a':3,'b':4,'c':2,'d':1},routes=[dict(goal='target',needs=['a','b'],lift='A and B suffice'),dict(goal='target',needs=['c','d'],lift='C and D suffice'),dict(goal='a',needs=['c'],lift='C suffices')])
def rec():return dict(kind='linear_recurrence',matrix=[[1,1],[0,1]],initial=[[1,0]],functional=[0,1])
def cn():return dict(kind='nullstellensatz',variables=['x','y'],poly=[[1,[1,0]],[-1,[0,1]]],sets=[[0,1],[0]],exponents=[1,0])
def boolean():return dict(kind='conditional_expectation',variables=['x','y'],terms=[[1,[0]],[1,[1]],[-2,[0,1]]],probabilities=['1/2','1/2'],bound='1/2')
def euler():
    z=[[1,[0,0]]];fac=dict(numerator=z,denominator=z+[[-1,[0,1]]]);return dict(kind='euler_identity',factors=[fac,fac],target=dict(numerator=z,denominator=z+[[-2,[0,1]],[1,[0,2]]]))
def rouche():return dict(kind='rouche',coefficients=[[1,0],[0,0],[3,0]],radius=1)
def tele():return dict(kind='hypergeometric',ratio_num=poly(2),ratio_den=poly(1),weight=poly(1),degree=2)
def energy():return dict(kind='energy',transition=[['1/2',0],[0,'1/3']],energy=[[1,0],[0,1]],factor='1/4')
def guard():return dict(kind='guarded_invariant',variables=['x','y'],initial=[[0,0]],branches=[dict(map=[[[1,[1,0]]],[[1,[0,1]],[1,[1,0]]]],equalities=[[[1,[1,0]]]],nonzero=[])],goal=[[1,[0,1]]])
def sturm():return dict(kind='sturm_positive',poly=[1,-4,4],interval=[0,1])
def tail():return dict(kind='geometric_tail',ratio_num=poly(1,1),ratio_den=poly(4,2),start=0,initial_abs=1,ratio_bound='1/2')
def chain():return dict(kind='homology',dimensions=[2,2,1],boundaries=[[[1,-1],[-1,1]],[[1],[1]]])
def decision():return dict(kind='decision_tree',variables=3,truth_table=[i.bit_count()%2 for i in range(8)])
def clique():return dict(kind='clique_cover',vertices=3,edges=[[0,1],[1,2],[0,2]],bound=1)
def lyap():return dict(kind='lyapunov_synthesis',transition=[['1/2',1],[0,'1/3']])
def guarded_discovery():
    p=guard();p['kind']='guarded_discovery';p['degree']=2;return p
FIXTURES=[rec,cn,boolean,euler,rouche,tele,energy,guard,sturm,tail,chain,decision,clique,lyap,guarded_discovery]

class Domains(unittest.TestCase):
    def test_linear_reachable_refutation(self):
        p=rec();p['initial']=[[0,1]];r=D.search(p);self.assertEqual(r['status'],'refuted');self.assertTrue(D.verify(p,r['certificate'])['valid'])
    def test_linear_reachable_late(self):
        p=dict(kind='linear_recurrence',matrix=[[0,1,0],[0,0,1],[0,0,0]],initial=[[0,0,1]],functional=[1,0,0]);r=D.search(p);self.assertEqual(r['certificate']['evidence']['step'],2)
    def test_linear_zero_basis(self):
        p=rec();p['initial']=[[0,0]];self.assertEqual(D.search(p)['status'],'proved')
    def test_cn_prime(self):
        p=cn();p['prime']=3;self.assertEqual(D.search(p)['status'],'proved')
    def test_cn_not_field(self):
        p=cn();p['prime']=4;self.assertRaises(ValueError,D.search,p)
    def test_cn_duplicates_mod_prime(self):
        p=cn();p['prime']=3;p['sets'][0]=[0,3];self.assertRaises(ValueError,D.search,p)
    def test_cn_degree(self):
        p=cn();p['poly'].append([1,[2,0]]);self.assertEqual(D.search(p)['status'],'unknown')
    def test_cn_coeff_zero_mod(self):
        p=cn();p['prime']=3;p['poly'][0][0]=3;self.assertEqual(D.search(p)['status'],'unknown')
    def test_conditional_expectation_cut(self):
        p=boolean();self.assertEqual(D.search(p)['certificate']['evidence']['value'],'1')
    def test_expectation_unknown(self):
        p=boolean();p['bound']=1;self.assertEqual(D.search(p)['status'],'unknown')
    def test_euler_wrong_factor(self):
        p=euler();p['target']['denominator'][1][0]=-3;self.assertEqual(D.search(p)['status'],'unknown')
    def test_euler_denominator(self):
        p=euler();p['factors'][0]['denominator']=[[1,[1,0]]];self.assertRaises(ValueError,D.search,p)
    def test_rouche_boundary(self):
        p=rouche();p['coefficients']=[[1,0],[1,0]];self.assertEqual(D.search(p)['status'],'unknown')
    def test_rouche_complex(self):
        p=rouche();p['coefficients']=[[0,1],[3,4],[1,1]];self.assertEqual(D.search(p)['certificate']['evidence']['zeros'],1)
    def test_tele_no_multiplier(self):
        p=tele();p['ratio_num']=p['ratio_den'];p['degree']=0;self.assertEqual(D.search(p)['status'],'unknown')
    def test_energy_indefinite(self):
        p=energy();p['energy'][1][1]=-1;self.assertEqual(D.search(p)['status'],'unknown')
    def test_energy_not_contraction(self):
        p=energy();p['factor']='1/8';self.assertEqual(D.search(p)['status'],'unknown')
    def test_guard_necessary(self):
        p=guard();p['branches'][0]['equalities']=[];self.assertEqual(D.search(p)['status'],'unknown')
    def test_guard_discovery_auxiliary(self):
        p=guarded_discovery();p['branches'][0]['equalities']=[];r=D.search(p);self.assertEqual(r['status'],'proved');self.assertGreater(len(r['certificate']['evidence']['candidates']),1)
    def test_guard_initial_failure(self):
        p=guard();p['initial']=[[0,1]];self.assertRaises(ValueError,D.search,p)
    def test_sturm_odd_roots(self):
        p=sturm();p['poly']=[-1,2];self.assertEqual(D.search(p)['status'],'unknown')
    def test_sturm_endpoint_odd(self):
        p=sturm();p['poly']=[0,1,-1];self.assertEqual(D.search(p)['status'],'proved')
    def test_sturm_negative_even(self):
        p=sturm();p['poly']=[-1,4,-4];self.assertEqual(D.search(p)['status'],'unknown')
    def test_sturm_zero(self):
        p=sturm();p['poly']=[0];self.assertEqual(D.search(p)['status'],'proved')
    def test_sturm_singleton(self):
        p=sturm();p['poly']=[-1,2];p['interval']=[1,1];self.assertEqual(D.search(p)['status'],'proved')
    def test_sturm_generated_square(self):
        rng=random.Random(491)
        for _ in range(64):
            x=[rng.randrange(-4,5) for i in range(4)];p=[sum(x[i]*x[j] for i in range(4) for j in range(4) if i+j==k) for k in range(7)];t=dict(kind='sturm_positive',poly=p,interval=[-3,3]);self.assertEqual(D.search(t)['status'],'proved',t)
    def test_sturm_generated_sign_changes(self):
        for i in range(-8,9):
            p=dict(kind='sturm_positive',poly=[-i,1],interval=[i-1,i+1]);self.assertEqual(D.search(p)['status'],'unknown')
    def test_tail_uniform(self):
        p=tail();self.assertEqual(D.search(p)['certificate']['evidence']['absolute_tail_upper'],'2')
    def test_tail_bad_ratio(self):
        p=tail();p['ratio_bound']='1/4';self.assertEqual(D.search(p)['status'],'unknown')
    def test_homology_rank(self):self.assertEqual(D.search(chain())['certificate']['evidence']['betti'],[1,0,0])
    def test_homology_noncomplex(self):
        p=chain();p['boundaries'][1][0][0]=2;self.assertRaises(ValueError,D.search,p)
    def test_decision_parity(self):self.assertEqual(D.search(decision())['certificate']['evidence']['depth'],3)
    def test_decision_constant(self):
        p=decision();p['truth_table']=[0]*8;self.assertEqual(D.search(p)['certificate']['evidence']['depth'],0)
    def test_decision_and(self):
        p=decision();p['truth_table']=[0]*7+[1];self.assertEqual(D.search(p)['certificate']['evidence']['depth'],3)
    def test_clique_false_cover(self):
        p=clique();p['edges'].pop();p['cliques']=[['1',[0,1,2]]];self.assertEqual(D.search(p)['status'],'unknown')
    def test_clique_fractional(self):
        p=clique();p['cliques']=[['1/2',[0,1]],['1/2',[1,2]],['1/2',[0,2]]];p['bound']='3/2';self.assertEqual(D.search(p)['status'],'proved')
    def test_lyap_unstable(self):
        p=lyap();p['transition']=[[2,0],[0,2]];self.assertEqual(D.search(p)['status'],'unknown')
    def test_lyap_singular_equation(self):
        p=lyap();p['transition']=[[1,0],[0,1]];self.assertEqual(D.search(p)['status'],'unknown')
    def test_budget(self):
        p=decision();p['variables']=7;p['truth_table']=[i.bit_count()%2 for i in range(128)];self.assertEqual(D.search(p,100)['status'],'unknown')

# Separate success/replay and hostile certificate tests for every engine.
def make_success(f):
    def test(self):
        p=f();r=D.search(p);self.assertEqual(r['status'],'proved',r);self.assertTrue(D.verify(p,clone(r['certificate']))['valid']);self.assertTrue(R.verify(engine(p),r['certificate'],'proved')['valid'])
    return test
def make_tamper(f):
    def test(self):
        p=f();r=D.search(p);c=clone(r['certificate']);c['evidence']={};self.assertFalse(D.verify(p,c)['valid']);c=clone(r['certificate']);c['task']='stale';self.assertFalse(D.verify(p,c)['valid'])
    return test
for f in FIXTURES:
    setattr(Domains,'test_success_'+f.__name__,make_success(f));setattr(Domains,'test_tamper_'+f.__name__,make_tamper(f))

class Strategy(unittest.TestCase):
    def test_graph_shared(self):
        g=graph();r=G.deep_graph(g);self.assertEqual(r['residual'],4);self.assertIn('c',r['common']);self.assertFalse(r['truncated'])
    def test_graph_cycle(self):
        g=graph();g['routes'].append(dict(goal='c',needs=['target'],lift='cycle'));self.assertRaises(ValueError,G.deep_graph,g)
    def test_graph_established(self):
        g=graph();g['established']=['c','d'];self.assertEqual(G.deep_graph(g)['residual'],1)
    def test_graph_large(self):
        g=dict(nodes={'target':1,**{f'x{i}':1 for i in range(40)}},routes=[dict(goal='target',needs=[f'x{i}'],lift='alternative') for i in range(40)]);r=G.deep_graph(g);self.assertEqual(r['retained_options'],40)
    def test_portfolio_critical(self):
        opts=[dict(route('a',rec()),obligation='c'),dict(route('b',sturm()),obligation='b')];r=G.portfolio(graph(),opts);self.assertGreater(r['portfolio']['routes'][0]['priority'],r['portfolio']['routes'][1]['priority'])
    def test_portfolio_resume(self):
        p=dict(routes=[route('a',rec()),route('b',sturm(),['a'])],work=360000);r=R.advance(p,actions=1);r=R.advance(p,clone(r['snapshot']),actions=1);self.assertEqual(r['routes']['b']['status'],'proved');self.assertEqual(r['accounting']['work'],360000)
    def test_portfolio_resealed_tamper(self):
        p=dict(routes=[route('a',rec())]);r=R.advance(p);s=clone(r['snapshot']);s['data']['journal'][0]['certificate']['evidence']={};s['sha256']=S.digest(s['data']);self.assertRaises(ValueError,R.replay,p,s)
    def test_theorem_chain(self):
        a,b=atom('A'),atom('B');p=dict(assumptions=[a,['imp',a,b]],goal=b);rec=T0.pack(p,S.run(p)['certificate'],'synthetic','checked');r=T.search(p,[rec],steps=40);self.assertEqual(r['status'],'proved');self.assertTrue(T0.verify_application(p,r['certificate'])['valid']);self.assertLessEqual(r['expansions'],40)
    def test_theorem_chain_no_assumption(self):
        a,b=atom('A'),atom('B');p=dict(assumptions=[a,['imp',a,b]],goal=b);rec=T0.pack(p,S.run(p)['certificate'],'synthetic','checked');r=T.search(dict(assumptions=[],goal=b),[rec],steps=60);self.assertEqual(r['status'],'unknown')
    def test_knowledge_graph(self):
        r=T.knowledge_graph('additive energy sumset',depth=2);self.assertTrue(r);self.assertTrue(all('not an executable theorem' in x['status'] for x in r))
    def test_diagnostic_local(self):
        rows=[dict(mission='m',effect='none',families=['algebraic']) for _ in range(3)];r=G.diagnose(rows,'m');self.assertEqual(r['trailing_without_sufficient_effect'],3);self.assertEqual(r['repeated_families'],['algebraic'])
    def test_calibration_empty(self):
        with tempfile.TemporaryDirectory() as td:self.assertEqual(G.calibration(td)['held_out_missions'],0)
    def test_maintenance_replay(self):
        spec=dict(operation='advanced',input={'task':sturm()},expected_subset={'status':'proved','verification':{'valid':True}});self.assertTrue(M.run_regression(spec)['matches'])
    def test_maintenance_no_defect(self):
        with tempfile.TemporaryDirectory() as td:
            spec=dict(operation='advanced',input={'task':sturm()},expected_subset={'status':'proved'});r=M.reproduce(td,spec,'synthetic fixture','engineering only');self.assertEqual(r['status'],'no defect reproduced');self.assertEqual(M.queue(td),[])
    def test_maintenance_queue(self):
        with tempfile.TemporaryDirectory() as td:
            spec=dict(operation='graph',input={'graph':graph()},expected_subset={'residual':999});r=M.reproduce(td,spec,'graph','deliberately wrong synthetic expectation; not real defect');self.assertEqual(r['status'],'reproduced mismatch');M.reproduce(td,spec,'graph','deliberately wrong synthetic expectation; not real defect');self.assertEqual(len(M.queue(td)),1)
    def test_maintenance_invalid_op(self):
        self.assertRaises(ValueError,M.evaluate,dict(operation='exec',input={},expected_subset={'ok':True}))
    def test_advanced_logical_leaf(self):
        p=dict(assumptions=[],goal=['and',['exact','P'],['exact','Q']],exact_tasks={'P':engine(sturm()),'Q':engine(rec())});r=S.run(p,steps=30);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(p,r['certificate'])['valid']);self.assertLessEqual(r['statistics']['exact_search_work'],r['statistics']['limits']['exact_work'])
    def test_advanced_leaf_rejects_computed_result(self):
        p=dict(assumptions=[],goal=['exact','P'],exact_tasks={'P':engine(rouche())});self.assertRaises(ValueError,S.run,p)
    def test_advanced_logical_tamper(self):
        p=dict(assumptions=[],goal=['exact','P'],exact_tasks={'P':engine(sturm())});r=S.run(p);c=clone(r['certificate']);c['nodes'][-1]['arg']['evidence']['left_sign']=-1;self.assertFalse(S.verify(p,c)['valid'])
    def test_active_full_bridge(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);case=root/'case.json';journal=root/'journal';journal.mkdir();state=root/'adaptive';original=dict(original='Synthetic linear invariant',assumptions=['Exact rational fixture'],obstacle='linear recurrence',sufficient='functional vanishes');packet=hermes.start(original);aion.control(case,original,packet=packet,checkpoints=4)
            p=dict(routes=[route('a',rec())]);before=case.read_bytes();r=R.active(case,original,packet['sha256'],p);self.assertEqual(case.read_bytes(),before);self.assertEqual(r['routes']['a']['status'],'proved')
            prop=dict(id='route',mechanism='linear recurrence invariant',method='direct',evidence='hypothesis',cost=1,residual=2,obligation='functional vanishes',lift='encoded fixture',pilot='Krylov span',falsifier='reachable violation',track='deductive',convergence=dict(kind='close_obligation',scope='universal',goals=['target'],remaining='linear identity',bridge='induction'))
            row=dict(parent=packet['sha256'],proposal_id='route',engine=p['routes'][0]['engine'],claim='proved',certificate=r['snapshot']['data']['journal'][0]['certificate'],translation='exact fixture',lift='inductive closure')
            req=dict(domain='algebra',proposals=[prop],adaptive45=dict(state_dir=str(state)),convergence=dict(target_scope='universal',recent=[]),graph=dict(nodes={'target':1},routes=[]),maieutica=dict(state_dir=str(state),mission='synthetic491'),research49_evidence=[row],research491={})
            plan=C.plan_case(case,original,req);self.assertEqual(plan['research491']['action'],'compose checked sublemma');self.assertFalse(plan['research491']['ranking_review']['changed']);self.assertEqual(plan['maieutica'],C.plan_case(case,original,req)['maieutica']);self.assertIn('MAIEUTICA 2.0',plan['maieutica']['instruction']);self.assertEqual(plan['selected']['evidence'],'hypothesis')
            ev=dict(parent=packet['sha256'],method='direct',action='proof',argument='Synthetic invariant by closed Krylov span.',depends=[]);doc=C.commit(case,original,req,ev,journal,plan['maieutica']['selected']['id']);self.assertEqual(doc['data']['actions'],1);self.assertEqual(doc['data']['packet']['state']['phase'],'CANDIDATE');self.assertRaises(ValueError,R.active,case,original,packet['sha256'],p)
            entry=dict(mission='synthetic491',frontier='target:route',domain='algebra',mechanism=prop['mechanism'],hypotheses='fixture',source='synthetic',review='synthetic sequential review',outcome='reviewed_success',obstacle='linear recurrence',cost=1,tokens=0,progress=0,elapsed_ms=0)
            m=autogenesis45.post_trial(state,entry,prompt_review=dict(receipt=plan['maieutica']['selected'],effect='reduced',justification='synthetic engineering trial'),research491=True);self.assertEqual(m['research491']['diagnostic']['reduced'],1);self.assertEqual(G.calibration(state)['closed_missions'],0)
            m=autogenesis45.post_trial(state,entry,mission_closed=True,prompt_review=dict(receipt=plan['maieutica']['selected'],effect='reduced',justification='synthetic engineering trial'),research491=True);self.assertEqual(G.calibration(state)['closed_missions'],1)

if __name__=='__main__':
    import sys
    suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]);r=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite)
    if not r.wasSuccessful():sys.exit(1)
    print(json.dumps(dict(passed=r.testsRun,total=r.testsRun,generated_sturm_cases=81,scope='synthetic engineering only; no conjecture solve-rate measurement')))

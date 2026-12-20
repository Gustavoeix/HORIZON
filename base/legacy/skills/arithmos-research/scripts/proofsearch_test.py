"""Engineering regressions only; these are synthetic logical fixtures, not research missions."""
import copy
import itertools
import json
from pathlib import Path
import random
import tempfile
import unittest

import proofsearch as S
import aion
import hermes
import discovery4 as D


def a(n,*ts):return ['atom',n,*ts]
def v(n):return ['v',n]
def c(n):return ['c',n]
def f(n,*ts):return ['f',n,*ts]
def AND(p,q):return ['and',p,q]
def OR(p,q):return ['or',p,q]
def IMP(p,q):return ['imp',p,q]
def NOT(p):return ['not',p]
def ALL(x,p):return ['all',x,p]
def EX(x,p):return ['ex',x,p]
def EQ(p,q):return ['eq',p,q]
A,B,C,Dd=map(a,'ABCD')
x,y,z=map(v,'xyz');u,w=map(c,['u','w'])


def problem(assumptions,goal,**kw):return dict(assumptions=assumptions,goal=goal,**kw)

def fixture_exact():
    return dict(kind='algebra',variables=['x','y'],domain='Q',equalities=[[[1,[1,1]]]],
                nonzero=[[[1,[1,0]]]],goal=dict(relation='eq',poly=[[1,[0,1]]]))


def jsoncopy(x):return json.loads(S.canonical(x))


class Logic(unittest.TestCase):
    def prove(self,p,**kw):
        r=S.run(p,**kw);self.assertEqual(r['status'],'proved',r['statistics']);self.assertTrue(r['verification']['valid']);self.assertTrue(S.verify(p,jsoncopy(r['certificate']))['valid']);return r
    def unknown(self,p,**kw):
        r=S.run(p,**kw);self.assertEqual(r['status'],'unknown');self.assertIsNone(r['certificate']);return r
    def test_identity(self):self.prove(problem([A],A))
    def test_truth(self):self.prove(problem([],['true']))
    def test_ex_falso(self):self.prove(problem([['false']],A))
    def test_implication_intro(self):self.prove(problem([],IMP(A,A),logic='intuitionistic'))
    def test_and_intro(self):self.prove(problem([A,B],AND(A,B)))
    def test_and_elim(self):self.prove(problem([AND(A,B)],B))
    def test_or_intro(self):self.prove(problem([B],OR(A,B)))
    def test_or_elim(self):self.prove(problem([OR(A,B),IMP(A,C),IMP(B,C)],C,logic='intuitionistic'))
    def test_long_chain(self):
        atoms=[a('p'+str(i)) for i in range(31)];r=self.prove(problem([atoms[0]]+[IMP(i,j) for i,j in zip(atoms,atoms[1:])],atoms[-1]));self.assertGreaterEqual(r['verification']['steps'],30)
    def test_branching_horn(self):self.prove(problem([A,B,IMP(A,IMP(B,C))],C))
    def test_goal_directed_quantified_horn(self):
        p=problem([ALL('x',IMP(a('P',x),a('P',f('F',x)))),a('P',u)],a('P',f('F',f('F',u))))
        r=self.prove(p);self.assertTrue(any(row['rule']=='horn' for row in r['certificate']['nodes']))
    def test_multi_quantified_horn(self):
        self.prove(problem([ALL('x',ALL('y',IMP(a('R',x,y),a('R',y,x)))),a('R',u,w)],a('R',w,u)))
    def test_horn_repeated_variable(self):
        p=problem([ALL('x',a('R',x,x))],a('R',u,w),logic='intuitionistic');self.unknown(p);self.assertEqual(S.search_model(p)['status'],'refuted')
    def test_universal_instantiation(self):self.prove(problem([ALL('x',a('P',x))],a('P',u)))
    def test_universal_intro(self):self.prove(problem([],ALL('x',IMP(a('P',x),a('P',x)))))
    def test_alpha_equivalence(self):self.prove(problem([ALL('x',a('P',x))],ALL('y',a('P',y))))
    def test_shadowing(self):self.prove(problem([ALL('x',ALL('x',a('P',x)))],ALL('y',a('P',y))))
    def test_ex_intro(self):self.prove(problem([a('P',u)],EX('x',a('P',x))))
    def test_ex_elim(self):self.prove(problem([EX('x',a('P',x)),ALL('x',IMP(a('P',x),B))],B))
    def test_nonempty_domain(self):self.prove(problem([],EX('x',EQ(x,x))))
    def test_no_eigen_leak(self):
        p=problem([EX('x',a('P',x))],ALL('x',a('P',x)),logic='intuitionistic',limits={'nodes':100,'expansions':80});self.unknown(p);self.assertEqual(S.search_model(p)['status'],'refuted')
    def test_no_generalization_of_constant(self):
        p=problem([a('P',u)],ALL('x',a('P',x)),logic='intuitionistic');self.unknown(p);self.assertEqual(S.search_model(p)['status'],'refuted')
    def test_equality_reflexivity(self):self.prove(problem([],EQ(u,u)))
    def test_equality_symmetry(self):self.prove(problem([EQ(u,w)],EQ(w,u)))
    def test_equality_transitivity(self):self.prove(problem([EQ(u,w),EQ(w,c('t'))],EQ(u,c('t'))))
    def test_equality_congruence(self):self.prove(problem([EQ(u,w)],EQ(f('F',u),f('F',w))))
    def test_equality_predicate_substitution(self):self.prove(problem([EQ(u,w),a('P',u)],a('P',w)))
    def test_classical(self):self.prove(problem([],OR(A,NOT(A))))
    def test_intuitionistic_no_lem(self):self.unknown(problem([],OR(A,NOT(A)),logic='intuitionistic'))
    def test_peirce(self):self.prove(problem([],IMP(IMP(IMP(A,B),A),A)))
    def test_no_self_support(self):
        p=problem([IMP(A,B),IMP(B,A)],A,logic='intuitionistic');r=self.unknown(p);self.assertFalse(r['statistics']['root_viable_in_graph']);self.assertGreater(r['statistics']['exhausted_routes'],0)
    def test_shared_subproof(self):
        r=self.prove(problem([A],AND(A,A)));self.assertEqual(r['verification']['steps'],2);self.assertGreater(r['statistics']['transposition_hits'],0)
    def test_alternative_route(self):
        r=self.prove(problem([IMP(A,C),IMP(B,C),B],C));self.assertTrue(r['verification']['valid'])
    def test_invalid_syntax(self):
        for p in [problem([],a('P',x)),problem([],a('$e0')),problem([],EQ(c('$e0'),u)),problem([a('P',u)],a('P')),problem([],['exact','absent'])]:
            with self.subTest(p=p),self.assertRaises(ValueError):S.run(p)
    def test_no_float_budget(self):
        with self.assertRaises(ValueError):S.run(problem([],A,limits={'nodes':10.0}))
    def test_node_cap(self):
        r=self.unknown(problem([],AND(A,B),limits={'nodes':1,'expansions':1}));self.assertEqual(r['statistics']['nodes'],1);self.assertIn('node/edge cap',r['statistics']['limited'])
    def test_attempt_cap(self):
        r=self.unknown(problem([IMP(A,B),IMP(C,B)],B,limits={'attempts':1}));self.assertEqual(r['statistics']['inference_attempts'],1)
    def test_exact_leaf(self):
        p=problem([IMP(['exact','L'],A)],A,exact_tasks={'L':fixture_exact()});r=self.prove(p);self.assertEqual(r['statistics']['exact_calls'],1);self.assertGreater(r['statistics']['exact_search_work'],0)
    def test_exact_leaf_reuse(self):
        p=problem([],AND(['exact','L'],['exact','L']),exact_tasks={'L':fixture_exact()});r=self.prove(p);self.assertEqual(r['statistics']['exact_calls'],1)
    def test_exact_leaf_disabled(self):self.unknown(problem([],['exact','L'],exact_tasks={'L':fixture_exact()},limits={'exact_calls':0}))
    def test_refuted_exact_leaf_not_proof(self):
        t=fixture_exact();t['nonzero']=[];self.unknown(problem([],['exact','L'],exact_tasks={'L':t},logic='intuitionistic'))
    def test_certificate_tamper(self):
        p=problem([A],AND(A,A));r=self.prove(p);cert=jsoncopy(r['certificate']);cert['nodes'][-1]['premises']=[0];self.assertFalse(S.verify(p,cert)['valid'])
    def test_certificate_cycle(self):
        p=problem([A],AND(A,A));cert=jsoncopy(self.prove(p)['certificate']);cert['nodes'][-1]['premises'][0]=cert['root'];self.assertFalse(S.verify(p,cert)['valid'])
    def test_certificate_statement_lock(self):
        p=problem([A],A);cert=self.prove(p)['certificate'];self.assertFalse(S.verify(problem([A],B),cert)['valid'])
    def test_forged_logos_leaf(self):
        p=problem([],['exact','L'],exact_tasks={'L':fixture_exact()});cert=jsoncopy(self.prove(p)['certificate']);cert['nodes'][-1]['arg']['statement']='bad';self.assertFalse(S.verify(p,cert)['valid'])
    def test_forged_weaken(self):
        p=problem([A],A);cert=dict(version=1,problem=S.digest(p),root=1,nodes=[dict(sequent=problem([B],B),rule='identity',arg=None,premises=[]),dict(sequent=p,rule='weaken',arg=problem([B],B),premises=[0])]);self.assertFalse(S.verify(p,cert)['valid'])
    def test_forged_quantifier_instantiation(self):
        p=problem([ALL('x',a('P',x))],a('P',u));cert=jsoncopy(self.prove(p)['certificate']);row=cert['nodes'][-1];row['rule']='horn';row['arg']=[0,[['c','$e0']]];self.assertFalse(S.verify(p,cert)['valid'])
    def test_classical_certificate_in_intuitionistic_mode(self):
        p=problem([],OR(A,NOT(A)));cert=jsoncopy(self.prove(p)['certificate']);p['logic']='intuitionistic';cert['problem']=S.digest(p);self.assertFalse(S.verify(p,cert)['valid'])
    def test_snapshot_resume_exact(self):
        p=problem([A,IMP(A,B),IMP(B,C)],C);first=S.run(p,steps=2);self.assertEqual(first['status'],'unknown');res=S.run(p,snapshot=jsoncopy(first['snapshot']));self.assertEqual(S.canonical(res),S.canonical(S.run(p)))
    def test_snapshot_exact_budget(self):
        p=problem([],AND(['exact','L'],A),exact_tasks={'L':fixture_exact()},logic='intuitionistic');one=S.run(p,steps=2);two=S.run(p,snapshot=jsoncopy(one['snapshot']));self.assertEqual(S.canonical(two),S.canonical(S.run(p)));self.assertEqual(two['statistics']['exact_calls'],1)
    def test_snapshot_tamper(self):
        p=problem([A],A);snap=jsoncopy(S.run(p,steps=0)['snapshot']);snap['data']['expanded']=['bad'];snap['sha256']=S.digest(snap['data']);self.assertRaises(ValueError,S.restore,p,snap)
    def test_snapshot_changed_limits(self):
        p=problem([A],A);snap=S.run(p,steps=0)['snapshot'];self.assertRaises(ValueError,S.restore,dict(p,limits={'nodes':2000}),snap)
    def test_atomic_cas(self):
        with tempfile.TemporaryDirectory() as td:
            p=problem([A,IMP(A,B)],B);path=Path(td)/'search.json';r=S.advance_file(p,path,1);old=r['snapshot']['sha256'];self.assertRaises(ValueError,S.advance_file,p,path,1);s=S.advance_file(p,path,10,old);self.assertEqual(s['status'],'proved');self.assertRaises(ValueError,S.advance_file,p,path,1,old)
    def test_frontier_distinguishes_open(self):
        p=problem([],AND(A,B));r=S.run(p,steps=1);self.assertEqual({tuple(x['sequent']['goal']) for x in r['frontier'] if x['route']=='preferred'},{tuple(A),tuple(B)})
    def test_model_quantifier(self):
        p=problem([EX('x',a('P',x))],ALL('x',a('P',x)));r=S.search_model(p);self.assertEqual(r['status'],'refuted');self.assertEqual(r['certificate']['model']['size'],2);self.assertTrue(S.verify_model(p,r['certificate'])['valid'])
    def test_model_function(self):
        p=problem([],EQ(f('F',u),u));r=S.search_model(p);self.assertEqual(r['status'],'refuted');self.assertTrue(S.verify_model(p,r['certificate'])['valid'])
    def test_model_tamper(self):
        p=problem([],A);r=S.search_model(p);cert=jsoncopy(r['certificate']);cert['model']['predicates']['A']=[True];self.assertFalse(S.verify_model(p,cert)['valid'])
    def test_model_not_proof(self):self.assertEqual(S.search_model(problem([],IMP(A,A)))['status'],'unknown')
    def test_model_cap(self):self.assertEqual(S.search_model(problem([],A,limits={'model_trials':0}))['trials'],0)
    def test_model_exact_atoms_fixed(self):self.assertEqual(S.search_model(problem([],['exact','L'],exact_tasks={'L':fixture_exact()}))['status'],'unknown')
    def test_generated_propositional_crosscheck(self):
        # Independent Boolean truth table, rather than reusing the model evaluator.
        rng=random.Random(480);atoms=[A,B,C]
        def gen(depth):
            if not depth or rng.random()<.3:return rng.choice(atoms)
            if rng.random()<.2:return NOT(gen(depth-1))
            return [rng.choice(['and','or','imp']),gen(depth-1),gen(depth-1)]
        def value(g,env):
            k=g[0]
            if k=='atom':return env[g[1]]
            if k=='not':return not value(g[1],env)
            l,r=value(g[1],env),value(g[2],env)
            return {'and':l and r,'or':l or r,'imp':not l or r}[k]
        for _ in range(100):
            p=problem([gen(2) for _ in range(rng.randrange(3))],gen(3),limits={'nodes':160,'expansions':90,'attempts':1200})
            valid=all(not all(value(a,dict(zip('ABC',row))) for a in p['assumptions']) or value(p['goal'],dict(zip('ABC',row))) for row in itertools.product((False,True),repeat=3))
            r=S.run(p);model=S.search_model(p,max_domain=1)
            if r['status']=='proved':self.assertTrue(valid)
            self.assertEqual(model['status']=='refuted',not valid)


class Integration(unittest.TestCase):
    def setup_case(self,td):
        root=Path(td);case=root/'case.json';state=root/'adaptive';journal=root/'journal';journal.mkdir()
        original=dict(original='Synthetic implication fixture.',assumptions=['A and A implies B'],obstacle='deduce B',sufficient='derive B')
        packet=hermes.start(original);aion.control(case,original,packet=packet,checkpoints=4,tokens=100)
        p=dict(id='route',mechanism='deductive chain',method='direct',evidence='hypothesis',cost=1,residual=2,obligation='deduce B',lift='encoded fixture is the target',pilot='search sequent',falsifier='countermodel',track='deductive',convergence=dict(kind='close_obligation',scope='universal',goals=['target'],remaining='prove B',bridge='deduce B'))
        req=dict(domain='algebra',proposals=[p],adaptive45=dict(state_dir=str(state)),convergence=dict(target_scope='universal',recent=[]),graph=dict(nodes={'target':1},routes=[]),maieutica=dict(state_dir=str(state),mission='synthetic'))
        return case,original,packet,req,journal
    def test_pilot_isolated(self):
        p=problem([A],A);r=D.hybrid(dict(kind='proofsearch',problem=p));self.assertEqual(r['status'],'proved');self.assertTrue(r['verification']['valid'])
    def test_model_pilot(self):self.assertEqual(D.hybrid(dict(kind='proofmodel',problem=problem([],A)))['status'],'refuted')
    def test_live_proof_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            case,original,packet,req,journal=self.setup_case(td);p=problem([A,IMP(A,B)],B);r=S.run(p);row=dict(parent=packet['sha256'],proposal_id='route',problem=p,certificate=r['certificate'],translation='synthetic fixture',lift='B is the encoded goal');req['proof_search_evidence']=[row]
            before=case.read_bytes();plan=D.plan_case(case,original,req);self.assertEqual(case.read_bytes(),before);self.assertEqual(plan['maieutica']['research_data']['proof_search_evidence'],plan['proof_search_evidence']);self.assertEqual(plan['selected']['evidence'],'hypothesis');self.assertEqual(plan['maieutica'],D.plan_case(case,original,req)['maieutica'])
            with self.assertRaises(ValueError):D.plan_case(case,original,dict(req,proof_search_evidence=[dict(row,parent='stale')]))
            with self.assertRaises(ValueError):D.plan_case(case,original,dict(req,proof_search_evidence=[dict(row,proposal_id='other')]))
            forged=dict(row,certificate=dict(row['certificate'],problem='bad'))
            with self.assertRaises(ValueError):D.plan_case(case,original,dict(req,proof_search_evidence=[forged]))
            event=dict(parent=packet['sha256'],method='direct',action='proof',argument='From the assumptions infer B by modus ponens.',depends=[],observed_tokens=2)
            with self.assertRaises(ValueError):D.commit(case,original,req,event,journal,'bad')
            out=D.commit(case,original,req,event,journal,plan['maieutica']['selected']['id']);self.assertEqual(out['data']['actions'],1);self.assertEqual(out['data']['packet']['state']['phase'],'CANDIDATE')
            self.assertEqual(aion.replay(packet,original,journal,out['data']['journal']),out['data']['packet'])
    def test_frontier_binding(self):
        with tempfile.TemporaryDirectory() as td:
            case,original,packet,req,journal=self.setup_case(td);p=problem([A,IMP(A,B)],B);r=S.run(p,steps=1);row=dict(parent=packet['sha256'],proposal_id='route',problem=p,snapshot=r['snapshot'],translation='fixture',lift='encoded B');req['proof_search_frontiers']=[row];plan=D.plan_case(case,original,req);self.assertTrue(plan['maieutica']['research_data']['proof_search_frontiers'][0]['frontier'])
    def test_model_binding(self):
        with tempfile.TemporaryDirectory() as td:
            case,original,packet,req,journal=self.setup_case(td);p=problem([],A);r=S.search_model(p);req['proof_search_models']=[dict(parent=packet['sha256'],proposal_id='route',problem=p,certificate=r['certificate'],translation='fixture',lift='auxiliary only')];plan=D.plan_case(case,original,req);self.assertTrue(plan['maieutica']['research_data']['proof_search_models'][0]['verification']['valid']);self.assertEqual(plan['selected']['evidence'],'hypothesis')
    def test_active_resume_no_charge(self):
        with tempfile.TemporaryDirectory() as td:
            case,original,packet,req,journal=self.setup_case(td);p=problem([A,IMP(A,B)],B);parent=packet['sha256'];before=case.read_bytes();r=S.active_search(case,original,parent,p,1);r=S.active_search(case,original,parent,p,10,r['active_snapshot']);self.assertEqual(r['status'],'proved');self.assertEqual(case.read_bytes(),before)
            aion.control(case,original,'Arithmos Persistence Pause');self.assertRaises(ValueError,S.active_search,case,original,parent,p)
    def test_active_stale_and_audit_reserve(self):
        with tempfile.TemporaryDirectory() as td:
            case,original,packet,req,journal=self.setup_case(td);p=problem([A],A);self.assertRaises(ValueError,S.active_search,case,original,'stale',p);aion.control(case,original,'Arithmos Persistence Resume',checkpoints=1);self.assertRaises(ValueError,S.active_search,case,original,packet['sha256'],p)


if __name__=='__main__':
    import sys
    suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]);result=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite)
    if not result.wasSuccessful():sys.exit(1)
    print(json.dumps(dict(passed=result.testsRun,generated_propositional_cases=100,scope='offline synthetic engineering regressions; no research solve-rate claims')))

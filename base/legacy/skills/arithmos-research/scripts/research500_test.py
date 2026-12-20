"""5.0 software and encoded-mathematics regressions. No open missions."""
import copy,json,tempfile,unittest,sqlite3,time
from pathlib import Path
from fractions import Fraction as Q
import aion,hermes
import hive500 as H
import search500 as DS
import invention500 as I
import learn500 as ML
import knowledge500 as K
import supervisor500 as V
import experiment500 as E
import proofsearch as S
import domains491 as D
import research49 as R
import discovery4 as B
from proofsearch_test import problem,A,B as AtomB,C,IMP,AND,OR,ALL,a,v,c,f


def chain(n=10):
    ats=[a('p'+str(i)) for i in range(n+1)];return problem([ats[0]]+[IMP(x,y) for x,y in zip(ats,ats[1:])],ats[-1])
def row(i,engine=None,deps=(),group=0,priority=1):
    if engine is None:engine=dict(kind='advanced',task=dict(kind='prime_sieve',limit=i+2),work=1000)
    return dict(id='state_'+str(i),engine=engine,hypotheses=['Synthetic integer interval '+str(i+2)],strategy='exact engine fixture',translation='Explicit encoded fixture, not original research',lift='Only the encoded conclusion',depends_on=list(deps),group=group,priority=priority)
def logic(p=None,steps=30):return dict(kind='logic',task=p or problem([A],A),steps=steps)
def premise():return dict(id='route',mechanism='checked identity',method='direct',evidence='hypothesis',cost=1,residual=1,obligation='encoded identity',lift='identity in fixture',pilot='exact logical replay',falsifier='invalid certificate',track='deductive',convergence=dict(kind='close_obligation',scope='universal',goals=['target'],remaining='identity',bridge='fixture only'))

class Hive(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.case=self.root/'case';self.db=self.root/'hive.sqlite';self.orig=dict(original='Synthetic 5.0 integration fixture',obstacle='fixture',sufficient='encoded proof');self.packet=hermes.start(self.orig);self.parent=self.packet['sha256'];aion.control(self.case,self.orig,packet=self.packet,checkpoints=10);self.args=(self.db,self.case,self.orig,self.parent)
    def tearDown(self):self.tmp.cleanup()
    def init(self,**kw):return H.init(*self.args,**kw)
    def add(self,rows):return H.add(*self.args,rows)
    def test_empty(self):self.assertEqual(self.init()['population'],0);self.assertTrue(H.audit(self.db)['valid'])
    def test_no_reset(self):self.init();self.assertRaises(FileExistsError,self.init)
    def test_dedup(self):self.init();r=row(1);s=copy.deepcopy(r);s['id']='other';x=self.add([r,s]);self.assertEqual(x['population'],1);self.assertEqual(x['duplicates'][0]['equivalent'],r['id'])
    def test_dependency_forward(self):self.init();self.assertRaises(ValueError,self.add,[row(0,deps=['state_1']),row(1)]);self.assertEqual(H.status(self.db)['population'],0)
    def test_dependency(self):
        self.init();self.add([row(0,logic()),row(1,logic(problem([AtomB],AtomB)),deps=['state_0'],priority=100)]);r=H.run(*self.args,workers=2);self.assertEqual(r['executed'],1);self.assertEqual(r['results'][0]['id'],'state_0');self.assertEqual(H.run(*self.args)['results'][0]['id'],'state_1');self.assertEqual(H.audit(self.db)['certificates'],2)
    def test_budget(self):
        self.init(work=100,expansions=1,attempts=1);self.add([row(0,logic(steps=1)),row(1,logic(problem([AtomB],AtomB),steps=1))]);self.assertEqual(H.run(*self.args)['executed'],1);self.assertEqual(H.run(*self.args)['executed'],0);self.assertEqual(H.status(self.db)['spent']['attempts'],1)
    def test_paused(self):self.init();self.add([row(0)]);aion.control(self.case,self.orig,'Arithmos Persistence Pause');self.assertRaises(ValueError,H.run,*self.args)
    def test_stale_parent(self):self.init();self.assertRaises(ValueError,H.add,self.db,self.case,self.orig,'wrong',[row(0)])
    def test_aion_unchanged(self):
        before=self.case.read_bytes();self.init();self.add([row(0,logic())]);H.run(*self.args);self.assertEqual(before,self.case.read_bytes());self.assertEqual(H.evidence(*self.args,['state_0'],'route')[0]['claim'],'proved')
    def test_evidence_tamper(self):
        self.init();self.add([row(0,logic())]);H.run(*self.args)
        with sqlite3.connect(self.db) as db:
            r=json.loads(db.execute("SELECT result FROM states WHERE id='state_0'").fetchone()[0]);r['certificate']['problem']='forged';db.execute("UPDATE states SET result=? WHERE id='state_0'",(S.canonical(r),))
        self.assertRaises(ValueError,H.audit,self.db);self.assertRaises(ValueError,H.evidence,*self.args,['state_0'],'route')
    def test_interrupt(self):
        self.init();self.add([row(0)]);H.reserve(*self.args,1);aion.control(self.case,self.orig,'Arithmos Persistence Pause');H.interrupt(*self.args);self.assertEqual(H.inspect(self.db,'state_0')['status'],'interrupted');self.assertEqual(H.audit(self.db)['spent']['attempts'],1)
    def test_parallel(self):
        self.init();self.add([row(i,logic(problem([a('P'+str(i))],a('P'+str(i)))),group=i) for i in range(8)]);r=H.run(*self.args,workers=8);self.assertEqual(r['executed'],8);self.assertEqual(H.audit(self.db)['certificates'],8)
    def test_rebind(self):
        self.init();self.add([row(0,logic())]);H.run(*self.args);old=H.status(self.db)['spent'];new=aion.run(self.case,self.orig,lambda br:dict(parent=br['parent'],method='direct',action='necessary',argument='synthetic reviewed restriction'),max_steps=1)['data']['packet']['sha256'];self.assertNotEqual(new,self.parent);H.rebind(self.db,self.case,self.orig,new);self.assertEqual(H.status(self.db)['archived'],1);self.assertEqual(H.status(self.db)['spent'],old);self.assertRaises(ValueError,H.evidence,self.db,self.case,self.orig,new,['state_0'],'route');self.assertTrue(H.audit(self.db)['valid'])
    def test_harvest(self):
        self.init();self.add([row(0,logic())]);H.run(*self.args);r=V.harvest(*self.args,['state_0'],'local fixture','encoded proof replay only');self.assertGreaterEqual(len(r['records']),1)
    def test_branch(self):
        self.init();self.add([row(0,logic())]);V.branch(*self.args,'state_0','next',logic(problem([AtomB],AtomB)),'alternative','encoded B','identity');self.assertEqual(H.inspect(self.db,'next')['spec']['parent_state'],'state_0')
    def test_bridge_receipt(self):
        self.init();self.add([row(0,logic())]);H.run(*self.args);state=self.root/'adaptive';cfg=dict(hive=str(self.db),head=H.status(self.db)['head'],bindings=[dict(proposal_id='route',states=['state_0'])],query='identity');req=dict(domain='arithmetic',proposals=[premise()],adaptive45=dict(state_dir=str(state)),convergence=dict(target_scope='universal',recent=[]),graph=dict(nodes={'target':1},routes=[]),maieutica=dict(state_dir=str(state),mission='synthetic500'),research491={},research500=cfg)
        before=self.case.read_bytes();p=B.plan_case(self.case,self.orig,req);self.assertEqual(p['research500']['hive_audit']['certificates'],1);self.assertEqual(p['research491']['action'],'compose checked sublemma');self.assertIn('research500',p['maieutica']['research_data']);self.assertEqual(self.case.read_bytes(),before);cfg['head']='tampered';self.assertRaises(ValueError,B.plan_case,self.case,self.orig,req)
    def test_logic_countermodel(self):
        self.init();self.add([row(0,dict(kind='logic_model',task=problem([],A),work=1000))]);r=H.run(*self.args);self.assertEqual(r['results'][0]['status'],'refuted');self.assertTrue(H.audit(self.db)['valid']);self.assertEqual(H.evidence(*self.args,['state_0'],'route')[0]['claim'],'refuted')
    def test_seed_actual_candidates(self):
        self.init();r=V.seed_logic(*self.args,chain(4),'encoded chain','original logical identity',limit=8);self.assertGreaterEqual(r['population'],3);self.assertTrue(H.audit(self.db)['valid'])
    def test_global_worker_reservation_cap(self):
        self.init();self.add([row(i) for i in range(12)]);self.assertEqual(len(H.reserve(*self.args,8)),8);self.assertEqual(len(H.reserve(*self.args,8)),0);H.interrupt(*self.args);self.assertEqual(H.audit(self.db)['spent']['attempts'],8)
    def test_capacity_10000(self):
        self.init(work=10000,attempts=8);before=self.case.read_bytes()
        for i in range(0,10000,1000):self.add([row(j,group=j%100) for j in range(i,i+1000)])
        st=H.status(self.db);self.assertEqual(st['population'],10000);self.assertEqual(st['journal_events'],10001);self.assertRaises(ValueError,self.add,[row(10000)]);self.assertEqual(H.inspect(self.db,'state_9999')['spec']['engine']['task']['limit'],10001);self.assertTrue(H.audit(self.db)['valid']);r=H.run(*self.args,workers=8);self.assertEqual(r['executed'],8);self.assertEqual(H.status(self.db)['population'],10000);self.assertEqual(H.run(*self.args)['executed'],0);self.assertTrue(H.audit(self.db)['valid']);self.assertEqual(before,self.case.read_bytes())

class Deep(unittest.TestCase):
    def test_chain(self):
        p=chain(30);r=DS.run(p,150);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(p,r['certificate'])['valid']);self.assertGreaterEqual(r['statistics']['expanded'],30)
    def test_policy_variants(self):
        p=chain(5)
        for mode in DS.POLICIES:
            r=DS.run(p,80,policy=mode);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(p,r['certificate'])['valid'])
    def test_replay(self):
        p=chain(15);a=DS.run(p,4);b=DS.run(p,100,snapshot=a['deep_snapshot']);c=DS.run(p,104);self.assertEqual(b['deep_snapshot'],c['deep_snapshot']);self.assertEqual(b['status'],'proved')
    def test_trace_tamper(self):
        p=chain(8);a=DS.run(p,3)['deep_snapshot'];a['data']['trace'][0]['reward']=100;a['sha256']=S.digest(a['data']);self.assertRaises(ValueError,DS.run,p,5,snapshot=a)
    def test_false_not_proved(self):self.assertEqual(DS.run(problem([],A),30)['status'],'unknown')
    def test_quantified(self):
        x=v('x');u=c('u');p=problem([ALL('x',IMP(a('P',x),a('P',f('F',x)))),a('P',u)],a('P',f('F',f('F',u))));r=DS.run(p,100);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(p,r['certificate'])['valid'])
    def test_compress(self):
        p=chain(5);r=DS.run(p,40);z=DS.compress(p,r['certificate']);self.assertLessEqual(z['after'],z['before']);self.assertTrue(S.verify(p,z['certificate'])['valid'])
    def test_repair(self):
        p=problem([A],A);r=DS.run(p,5);r['certificate']['root']=99;z=DS.repair(p,r['certificate'],20);self.assertEqual(z['status'],'proved');self.assertTrue(S.verify(p,z['certificate'])['valid'])

class Invention(unittest.TestCase):
    def test_antiunification(self):
        x=I.generalize([f('F',c('a'),c('a')),f('F',c('b'),c('b'))]);self.assertEqual(x['pattern'][2],x['pattern'][3])
    def test_equivalence(self):self.assertEqual(I.equivalence([],AND(A,AtomB),AND(AtomB,A),80)['status'],'proved')
    def test_nonequivalence(self):self.assertEqual(I.equivalence([],A,AtomB,20)['status'],'unknown')
    def test_theory(self):
        r=I.theory(chain(10),80);self.assertEqual(r['status'],'proved');self.assertTrue(R.verify(r['engine'],r['certificate'],'proved')['valid'])
    def test_abduction(self):
        r=I.abduction(problem([IMP(A,AtomB)],AtomB),80);self.assertTrue(any(x['premise_status']=='unknown' for x in r['routes']))
    def test_boolean(self):r=I.synthesize_boolean(3,[i.bit_count()%2 for i in range(8)]);self.assertEqual(r['worst_case_queries'],3);self.assertTrue(I.verify_boolean(3,[i.bit_count()%2 for i in range(8)],r['tree']))
    def test_cegis(self):
        for table in ([0,1,1,0],[1,1,0,0],[0]*4,[1]*4):
            r=I.cegis_boolean(2,table);self.assertEqual(r['status'],'proved');self.assertEqual([int(any(i&m==v for m,v in r['cubes'])) for i in range(4)],table)
    def test_generalized_theorem(self):
        p=problem([a('P',c('a'))],a('P',c('a')));r=K.generalization(p,['a'],40);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(r['candidate'],r['certificate'])['valid'])
    def test_invariant(self):
        t=dict(variables=['x','y'],maps=[[[[1,[1,0]],[1,[0,0]]],[[1,[0,1]],[2,[1,0]],[1,[0,0]]]]],initial=[[0,0]],goal=[[1,[2,0]],[-1,[0,1]]]);r=I.invariant_hierarchy(t,max_degree=3);self.assertEqual(r['status'],'proved');self.assertTrue(R.verify(r['engine'],r['certificate'],'proved')['valid'])

class Learning(unittest.TestCase):
    def test_update(self):
        ps=ML.curriculum(8);rows=ML.synthetic_rows(ps,30);r=ML.train(rows,epochs=2,holdout=2);self.assertNotEqual(r['data']['model'],ML.init());self.assertFalse(r['data']['eligible']);self.assertFalse(set(r['data']['train_missions'])&set(r['data']['heldout_missions']))
    def test_policy_gradient(self):
        r=ML.reinforce(ML.curriculum(5),epochs=1,steps=20,holdout=1);self.assertEqual(len(r['data']['training']),4);self.assertFalse(r['data']['eligible']);self.assertNotEqual(r['data']['model'],ML.init())
    def test_predict(self):p=ML.predict(ML.init(),ML.graph_features(chain(3)));self.assertAlmostEqual(sum(p['policy'].values()),1);self.assertTrue(0<=p['value']<=1)
    def test_active(self):self.assertEqual(len(ML.active_learning(ML.init(),ML.curriculum(8),3)),3)
    def test_replay_cas(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'replay';rows=ML.synthetic_rows(ML.curriculum(4),10);r=ML.replay_buffer(p,rows);self.assertEqual(len(ML.replay_buffer(p,rows,expected=r['sha256'])['data']['rows']),4);self.assertRaises(ValueError,ML.replay_buffer,p,rows)
    def test_no_synthetic_research_mix(self):
        rows=ML.synthetic_rows(ML.curriculum(3),10);rows[1]['source']='reviewed_closed_mission';self.assertRaises(ValueError,ML.train,rows,holdout=1)

class Knowledge(unittest.TestCase):
    def rec(self):return dict(title='Synthetic identity',kind='theorem',domain='logic',statement='Identity implication',hypotheses='Given P',source='local:fixture',review='synthetic engineering')
    def test_cas(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'knowledge.json';r=K.save(p,[self.rec()]);self.assertEqual(K.load(p),r);self.assertEqual(K.save(p,[self.rec()],expected=r['sha256']),r);self.assertRaises(ValueError,K.save,p,[self.rec()])
    def test_retrieval(self):
        g=dict(records=[K.record(self.rec())],edges=[]);r=K.retrieve(g,'identity');self.assertEqual(r['matches'][0]['title'],'Synthetic identity');self.assertFalse(r['matches'][0]['checked_encoded_proof']);self.assertEqual(K.novelty(g,'identity')['status'],'not established')
    def test_failed_scope(self):r=self.rec();r['kind']='failed_approach';self.assertRaises(ValueError,K.record,r)
    def test_literature_handoff(self):self.assertEqual(len(K.literature_plan('synthetic','logic',['identity'])['queries']),3)

class Domains(unittest.TestCase):
    def result(self,t):r=D.search(t,600000);self.assertEqual(r['status'],'proved',r);self.assertTrue(D.verify(t,r['certificate'])['valid']);return r['certificate']['evidence']
    def test_hensel(self):e=self.result(dict(kind='hensel_lift',polynomial=[-2,0,1],prime=7,root=3,precision=5));self.assertEqual((e['root']**2-2)%e['modulus'],0)
    def test_singular_hensel(self):self.assertEqual(D.search(dict(kind='hensel_lift',polynomial=[0,0,1],prime=7,root=0,precision=5))['status'],'unknown')
    def test_primes(self):self.assertEqual(self.result(dict(kind='prime_sieve',limit=100))['count'],25)
    def test_elliptic(self):self.assertEqual(self.result(dict(kind='elliptic_point_count',prime=5,a=1,b=1))['points'],9)
    def test_singular_curve(self):self.assertRaises(ValueError,D.search,dict(kind='elliptic_point_count',prime=5,a=0,b=0))
    def test_dirichlet(self):
        r=self.result(dict(kind='dirichlet_L_real',character=[0,1,0,-1],s=1,cutoff=12,max_error='1/10'));self.assertGreater(Q(r['center']),Q(7,10));self.assertLessEqual(Q(r['error']),Q(1,10))
    def test_additive(self):self.assertEqual(self.result(dict(kind='additive_energy',set=[0,1],modulus=7))['energy'],6)
    def test_group(self):self.assertTrue(self.result(dict(kind='finite_group',table=[[0,1],[1,0]]))['abelian'])
    def test_representation(self):self.assertEqual(self.result(dict(kind='rational_representation',table=[[0,1],[1,0]],dimension=2,matrices=[[[1,0],[0,1]],[[1,0],[0,-1]]]))['invariant_dimension'],1)
    def test_exact_sequence(self):self.assertTrue(self.result(dict(kind='exact_sequence',dimensions=[1,2,1],maps=[[[1],[0]],[[0,1]]]))['exact'])
    def test_noncomplex(self):self.assertRaises(ValueError,D.search,dict(kind='exact_sequence',dimensions=[1,1,1],maps=[[[1]],[[1]]]))
    def test_persistence(self):self.assertIn([1,1,None],self.result(dict(kind='persistent_homology',simplices=[[[0],0],[[1],0],[[2],0],[[0,1],1],[[1,2],1],[[0,2],1]]))['intervals'])
    def test_markov(self):self.assertTrue(self.result(dict(kind='stationary_markov',transition=[['1/2','1/2'],['1/2','1/2']],stationary=['1/2','1/2']))['detailed_balance'])
    def test_martingale(self):self.assertEqual(self.result(dict(kind='finite_martingale',levels=[[dict(value=0,children=[[-1,'1/2'],[1,'1/2']])]]))['terminal_variance'],'1')
    def test_gauge(self):self.assertEqual(self.result(dict(kind='lattice_gauge',table=[[0,1],[1,0]],vertices=2,edges=[[0,1],[1,0]],holonomy_cycles=[[1,2]],edge_values=[1,0],gauge=[1,0]))['holonomies'][0][:2],[1,1])
    def test_resolution(self):self.assertEqual(self.result(dict(kind='resolution_refutation',variables=1,clauses=[[1],[-1]],steps=[dict(left=0,right=1,pivot=1)]))['derived'],[[]])
    def test_resolution_leaf(self):
        t=dict(kind='resolution_refutation',variables=1,clauses=[[1],[-1]],steps=[dict(left=0,right=1,pivot=1)]);p=dict(assumptions=[],goal=['exact','r'],exact_tasks={'r':dict(kind='advanced',task=t)});r=DS.run(p,5);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(p,r['certificate'])['valid'])
    def test_variational(self):self.assertEqual(self.result(dict(kind='fourier_variational',symbol=[1,1],order=1,coercivity=1,dimension=1,forcing=[[[1],[2,0]]]))['minimum'],'-1')
    def test_tamper(self):
        t=dict(kind='elliptic_point_count',prime=5,a=1,b=1);r=D.search(t)['certificate'];r['evidence']['points']=123;self.assertFalse(D.verify(t,r)['valid'])
    def test_not_exact_leaf(self):
        p=dict(assumptions=[],goal=['exact','e'],exact_tasks={'e':dict(kind='advanced',task=dict(kind='elliptic_point_count',prime=5,a=1,b=1))});self.assertRaises(ValueError,S.run,p)

class AlgebraAndEvolution(unittest.TestCase):
    result=Domains.result
    def test_finite_field(self):self.assertEqual(self.result(dict(kind='finite_field_irreducible',prime=2,polynomial=[1,1,1]))['field_order'],'4')
    def test_reducible(self):self.assertEqual(D.search(dict(kind='finite_field_irreducible',prime=2,polynomial=[1,0,1]))['status'],'unknown')
    def test_norm(self):self.assertEqual(self.result(dict(kind='number_field_trace_norm',prime=3,polynomial=[-2,0,1],element=[0,1]))['norm'],'-2')
    def test_modular_discovery(self):self.assertEqual(self.result(dict(kind='modular_relations',monomials=[[3,0,0],[0,2,0],[0,0,1]]))['relations'],[['-1/1728','1/1728','1']])
    def test_modular_identity(self):self.assertEqual(self.result(dict(kind='modular_identity',monomials=[[3,0,0],[0,2,0],[0,0,1]],coefficients=[1,-1,-1728]))['zero_series'],['0','0'])
    def test_modular_bad(self):self.assertEqual(D.search(dict(kind='modular_identity',monomials=[[3,0,0],[0,2,0],[0,0,1]],coefficients=[1,-1,-1727]))['status'],'unknown')
    def test_chow(self):self.assertEqual(self.result(dict(kind='chow_projective_product',dimensions=[1,2],classes=[[[1,[1,0]]],[[1,[0,2]]]]))['top_degree_integral'],'1')
    def test_chern(self):self.assertEqual(self.result(dict(kind='split_chern_classes',dimensions=[2],line_bundles=[[1],[2]]))['chern_numbers_top'],'2')
    def test_chern_nonintegral(self):self.assertRaises(ValueError,D.search,dict(kind='split_chern_classes',dimensions=[2],line_bundles=[['1/2']]))
    def test_functor(self):
        c=dict(objects=1,arrows=[[0,0]],identities=[0],composition=[[0,0,0]]);self.assertEqual(self.result(dict(kind='finite_functor',source=c,target=c,objects=[0],arrows=[0]))['checked_compositions'],1)
    def test_evolution(self):
        r=E.evolve(ML.curriculum(5),holdout=1,generations=2,population=3,steps=15);self.assertFalse(r['eligible']);self.assertEqual(len(r['heldout']['cases']),1);self.assertGreaterEqual(r['configurations_evaluated'],3)
    def test_tool_synthesis(self):self.assertEqual(E.tool_synthesis(2,[0,1,1,0])['result']['status'],'proved')

if __name__=='__main__':
    import sys
    t=time.monotonic();r=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]));
    if not r.wasSuccessful():sys.exit(1)
    print(json.dumps(dict(passed=r.testsRun,total=r.testsRun,population_test=10000,concurrent_worker_test=8,seconds=round(time.monotonic()-t,3),scope='synthetic engineering; no open-conjecture mission or measured research solve-rate improvement')))

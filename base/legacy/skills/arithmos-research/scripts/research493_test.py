"""Synthetic engineering regression suite; not open-problem benchmarks."""
import copy
import json
import tempfile
import unittest
from fractions import Fraction as Q
from pathlib import Path
import domains491 as D
import spectral493 as V
import continuation493 as C
import cohomology493 as H
import logos as L
import proofsearch as S
import research49 as R
import discovery4 as B
import aion, hermes


def spec(kind='spectral_resolvent',**kw):
    base=dict(kind=kind,diagonal=[1,2,1],shift_coefficients=[0,'1/4'],growth=1,order=2)
    defaults={'spectral_resolvent':{'lambda':2,'distance':1,'cutoff':3},'spectral_count':{'threshold':6,'cutoff':3},'spectral_minmax':{'indices':[0,1,10]},'spectral_schur_count':{'threshold':'11/10','cutoff':4},'spectral_interval':{'interval':['11/10','39/10'],'cutoff':4}}
    base.update(defaults[kind]);base.update(kw);return base

def ns():return dict(kind='navier_stokes_small',dimension=3,viscosity=1,weight=2,initial=[[[1,0,0],[[0,0],['1/1024',0],[0,0]]],[[-1,0,0],[[0,0],['1/1024',0],[0,0]]]],radius='1/16')
def ball(kind='navier_stokes_analytic_ball'):
    t=dict(kind=kind,dimension=3,viscosity=1,weight=2,initial_norm_bound='1/256',radius='1/16')
    if kind=='navier_stokes_local':t.update(initial_norm_bound=10,radius=20,time='1/100000',bilinear_bound='1/100')
    return t

def zeta():return dict(kind='zeta_continuation',real_range=[-3,2],imaginary_bound=4,order=4,cutoff=100,max_error='1/100')
def zeval(s=(2,0),kind='zeta_evaluation'):return dict(kind=kind,s=list(s),order=4,cutoff=24,max_error='1/100000',bits=48)
def branch():return dict(kind='implicit_continuation',polynomial=[[[1,0],[0,2]],[[-1,0],[1,0]]],disks=[dict(z=[1,0],w=[1,0],z_radius='1/8',w_radius='1/4')],endpoint=['17/16',0],max_error='1/16')
def circle(products=True):return dict(kind='simplicial_cohomology',facets=[[0,1],[1,2],[0,2]],products=products)
def sphere():return dict(kind='simplicial_cohomology',facets=[[0,1,2],[0,1,3],[0,2,3],[1,2,3]],products=True)
def torus():
    f=[]
    v=lambda i,j:3*(i%3)+j%3
    for i in range(3):
        for j in range(3):
            f.append([v(i,j),v(i+1,j),v(i+1,j+1)]);f.append([v(i,j),v(i,j+1),v(i+1,j+1)])
    return dict(kind='simplicial_cohomology',facets=f,products=True)
def fermat(n=4,d=4,kind='hypersurface_hodge'):
    return dict(kind=kind,variables=[f'x{i}' for i in range(n)],generators=[[[1,[d if i==j else 0 for i in range(n)]] for j in range(n)]])
def scheme(power=3):return dict(kind='projective_scheme_containment',variables=['x','y'],generators=[[[1,[2,0]]]],targets=[[[1,[power,0]]]])

class Base(unittest.TestCase):
    def cert(self,t,work=600000):
        r=D.search(t,work);self.assertEqual(r['status'],'proved',r);self.assertTrue(D.verify(t,r['certificate'])['valid']);self.assertLessEqual(r['work']['work_units'],work);return r['certificate']
    def result(self,t,work=600000):return self.cert(t,work)['evidence']
    def unknown(self,t,work=180000):self.assertEqual(D.search(t,work)['status'],'unknown')
    def tamper(self,t,field,value):
        cert=self.cert(t);cert['evidence'][field]=value;self.assertFalse(D.verify(t,cert)['valid'])

class Spectral(Base):
    def test_resolvent(self):self.assertEqual(self.result(spec())['resolvent_norm'],'2')
    def test_gap_near_diagonal(self):self.unknown(spec(**{'lambda':4}))
    def test_gap_perturbation_too_large(self):self.unknown(spec(shift_coefficients=[0,1]))
    def test_insufficient_tail(self):self.unknown(spec(cutoff=1,**{'lambda':5}))
    def test_growth_failed(self):self.unknown(spec(diagonal=[1,1]))
    def test_nonmonotonic(self):self.unknown(spec(diagonal=[100,-10,4],growth='1/2'))
    def test_minmax(self):self.assertEqual(self.result(spec('spectral_minmax'))['eigenvalue_intervals'],[[0,'1/2','3/2'],[1,'7/2','9/2'],[10,'241/2','243/2']])
    def test_simple_count(self):self.assertEqual(self.result(spec('spectral_count'))['count_below'],2)
    def test_ambiguous_simple_count(self):self.unknown(spec('spectral_count',threshold='11/10'))
    def test_schur_count(self):self.assertEqual(self.result(spec('spectral_schur_count'))['endpoints'][0]['count_below'],1)
    def test_schur_gap(self):self.assertEqual(self.result(spec('spectral_interval'))['conclusion'],'closed interval disjoint from spectrum')
    def test_interval_contains_eigenvalue(self):self.unknown(spec('spectral_interval',interval=[2,6]))
    def test_schur_tail_insufficient(self):self.unknown(spec('spectral_schur_count',cutoff=1,threshold=6))
    def test_inertia_zero_diagonal(self):self.assertEqual(V.inertia([[Q(0),Q(2)],[Q(2),Q(0)]],L.Budget(100)),[1,1,0])
    def test_inertia_singular(self):self.assertEqual(V.inertia([[Q(1),Q(1)],[Q(1),Q(1)]],L.Budget(100)),[1,0,1])
    def test_resolvent_tamper(self):self.tamper(spec(),'resolvent_norm','1')
    def test_schur_tamper(self):self.tamper(spec('spectral_schur_count'),'endpoints',[])
    def test_exact_diagonal_cases(self):
        for d in range(1,5):
            for j in range(4):
                from math import comb
                threshold=(j+1)**d+Q(1,2)
                t=spec('spectral_schur_count',diagonal=[comb(d,k) for k in range(d+1)],shift_coefficients=[0],order=d,cutoff=6,threshold=str(threshold))
                self.assertEqual(self.result(t)['endpoints'][0]['count_below'],j+1)

class PDE(Base):
    def test_small(self):self.assertEqual(self.result(ns())['image_bound'],'5/256')
    def test_small_real(self):
        t=ns();t['initial'].pop();self.assertRaises(ValueError,D.search,t)
    def test_small_divergence(self):
        t=ns();t['initial'][0][1][0]=[1,0];self.assertRaises(ValueError,D.search,t)
    def test_small_zero_mode(self):
        t=ns();t['initial'][0][0]=[0,0,0];self.assertRaises(ValueError,D.search,t)
    def test_small_not_contractive(self):self.unknown(dict(ns(),radius=1))
    def test_ball_global(self):self.assertEqual(self.result(ball())['time'],'infinite')
    def test_ball_large_unknown(self):self.unknown(dict(ball(),initial_norm_bound=10,radius=20))
    def test_arbitrary_large_local(self):self.assertEqual(self.result(ball('navier_stokes_local'))['image_bound'],'14')
    def test_local_bad_time_bound(self):self.unknown(dict(ball('navier_stokes_local'),time=1))
    def test_local_tamper(self):self.tamper(ball('navier_stokes_local'),'lipschitz','0')

class Analytic(Base):
    def test_bernoulli(self):self.assertEqual(C.bernoulli(6,L.Budget(1000)),[Q(1),Q(-1,2),Q(1,6),Q(0),Q(-1,30),Q(0),Q(1,42)])
    def test_continuation(self):self.assertEqual(self.result(zeta())['halfplane_lower'],'-7')
    def test_outside_halfplane(self):self.unknown(dict(zeta(),real_range=[-7,1]))
    def test_error_too_small(self):self.unknown(dict(zeta(),max_error='1/10000000000'))
    def test_continuation_tamper(self):self.tamper(zeta(),'remainder_bound','0')
    def test_known_exact_values(self):
        for s,v in [(0,Q(-1,2)),(-1,Q(-1,12)),(-2,Q(0)),(-3,Q(1,120))]:
            t=zeval((s,0));e=self.result(t);self.assertLessEqual(abs(Q(e['center'][0])-v),Q(e['error']))
    def test_zeta2(self):
        e=self.result(zeval());c=Q(e['center'][0]);r=Q(e['error']);self.assertGreater(c-r,Q('1.64493'));self.assertLess(c+r,Q('1.64494'))
    def test_zeta_complex_nonzero(self):self.assertEqual(self.result(zeval(('1/2',1),'zeta_nonzero_point'))['conclusion'],'nonzero at this exact complex point')
    def test_zeta_trivial_zero_not_nonzero(self):self.unknown(zeval((-2,0),'zeta_nonzero_point'))
    def test_zeta_pole(self):self.assertRaises(ValueError,D.search,zeval((1,0)))
    def test_zeta_eval_tamper(self):self.tamper(zeval(),'center',['0','0'])
    def test_zeta_low_budget(self):self.unknown(zeval(),100)
    def test_branch(self):self.assertEqual(self.result(branch())['endpoint_error'],'1/24')
    def test_branch_singular(self):
        t=branch();t['disks'][0].update(z=[0,0],w=[0,0]);self.unknown(t)
    def test_branch_end_outside(self):self.unknown(dict(branch(),endpoint=[2,0]))
    def test_branch_glue(self):
        t=branch();t['disks'].append(dict(z=['17/16',0],w=['33/32',0],z_radius='1/8',w_radius='1/4'));t['endpoint']=['9/8',0]
        e=self.result(t);self.assertEqual(len(e['disks']),2);self.assertIsNotNone(e['disks'][1]['overlap_bound'])
    def test_branch_wrong_sheet(self):
        t=branch();t['disks'].append(dict(z=['17/16',0],w=['-33/32',0],z_radius='1/8',w_radius='1/4'));self.unknown(t)
    def test_branch_tamper(self):self.tamper(branch(),'endpoint_error','0')

class Geometry(Base):
    def test_circle(self):self.assertEqual(self.result(circle())['betti'],[1,1])
    def test_disk(self):self.assertEqual(self.result(dict(circle(),facets=[[0,1,2]]))['betti'],[1,0,0])
    def test_sphere(self):self.assertEqual(self.result(sphere())['betti'],[1,0,1])
    def test_disconnected(self):self.assertEqual(self.result(dict(circle(),facets=[[0],[1]]))['betti'],[2])
    def test_coho_no_products(self):self.assertEqual(self.result(circle(False))['cup_products'],[])
    def test_torus(self):self.assertEqual(self.result(torus())['betti'],[1,2,1])
    def test_torus_cup(self):
        e=self.result(torus());m={(p,i,q,j):list(map(Q,c)) for p,i,q,j,c in e['cup_products']};u=m[1,0,1,1];v=m[1,1,1,0];self.assertTrue(any(u));self.assertEqual(u,[-x for x in v]);self.assertEqual(m[1,0,1,0],[Q(0)])
    def test_coho_tamper(self):self.tamper(circle(),'betti',[1,0])
    def test_invalid_facet(self):self.assertRaises(ValueError,D.search,dict(circle(),facets=[[0,0]]))
    def test_k3(self):self.assertEqual(self.result(fermat())['counts']['hodge'],[[1,0,1],[0,20,0],[1,0,1]])
    def test_quintic(self):
        e=self.result(fermat(5,5))['counts'];self.assertEqual(e['hodge'][1][2],101);self.assertEqual(e['euler'],-200)
    def test_plane_cubic(self):self.assertEqual(self.result(fermat(3,3))['counts']['hodge'],[[1,1],[1,1]])
    def test_hyperplane(self):self.assertEqual(self.result(fermat(4,1))['counts']['betti'],[1,0,1,0,1])
    def test_singular_hypersurface(self):self.unknown(dict(fermat(3,2),generators=[[[1,[2,0,0]]]]))
    def test_hodge_tamper(self):self.tamper(fermat(),'counts',{})
    def test_sheaf_curve(self):
        e=self.result(dict(fermat(3,3,'hypersurface_sheaf'),twists=[-1,0,1]));self.assertEqual([r['dimensions'] for r in e['cohomology']],[[0,3],[1,1],[3,0]])
    def test_sheaf_k3(self):
        e=self.result(dict(fermat(4,4,'hypersurface_sheaf'),twists=[0,1]));self.assertEqual([r['dimensions'] for r in e['cohomology']],[[1,0,1],[4,0,0]])
    def test_sheaf_singular(self):
        t=dict(fermat(3,2,'hypersurface_sheaf'),twists=[0],generators=[[[1,[2,0,0]]]]);self.assertEqual(self.result(t)['cohomology'][0]['dimensions'],[1,0])
    def test_scheme(self):self.cert(scheme())
    def test_scheme_radical_not_enough(self):self.unknown(scheme(1))
    def test_scheme_tamper(self):self.tamper(scheme(),'chart_membership',[])

class Integration(Base):
    def test_all_new_engine_types(self):
        fixtures=[spec(k) for k in ('spectral_resolvent','spectral_count','spectral_minmax','spectral_schur_count','spectral_interval')]+[ns(),ball(),ball('navier_stokes_local'),zeta(),zeval(),zeval(('1/2',1),'zeta_nonzero_point'),branch(),circle(),fermat(),dict(fermat(3,3,'hypersurface_sheaf'),twists=[0]),scheme()]
        for t in fixtures:
            e=dict(kind='advanced',task=t);r=R.execute(e);self.assertEqual(r['status'],'proved',r);self.assertTrue(R.verify(e,r['certificate'],'proved')['valid'])
    def test_logical_assertions(self):
        p=dict(assumptions=[],goal=['and',['exact','p'],['exact','q']],exact_tasks={'p':dict(kind='advanced',task=ball()),'q':dict(kind='advanced',task=spec('spectral_interval'))});r=S.run(p,steps=30);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(p,r['certificate'])['valid'])
    def test_computed_not_axioms(self):
        for t in (zeta(),zeval(),branch(),circle(),fermat(),spec('spectral_count'),spec('spectral_schur_count')):
            p=dict(assumptions=[],goal=['exact','p'],exact_tasks={'p':dict(kind='advanced',task=t)});self.assertRaises(ValueError,S.run,p)
    def test_stale_task_certificate(self):self.assertFalse(D.verify(dict(ball(),weight=3),self.cert(ball()))['valid'])
    def test_active_resume(self):
        with tempfile.TemporaryDirectory() as td:
            case=Path(td)/'case';original=dict(original='Synthetic spectral and Hodge fixture',obstacle='fixture',sufficient='exact encoded results');packet=hermes.start(original);aion.control(case,original,packet=packet,checkpoints=4);before=case.read_bytes()
            routes=[dict(id=k,engine=dict(kind='advanced',task=t),translation='Exact synthetic fixture',lift='Only the encoded conclusion',depends_on=[]) for k,t in [('spectral',spec('spectral_interval')),('hodge',fermat())]]
            p=dict(routes=routes);r=R.active(case,original,packet['sha256'],p,actions=1);r2=R.active(case,original,packet['sha256'],p,snapshot=r['active_snapshot'],actions=1);self.assertEqual(case.read_bytes(),before);self.assertEqual({z['status'] for z in r2['routes'].values()},{'proved'});aion.control(case,original,'Arithmos Persistence Pause');self.assertRaises(ValueError,R.active,case,original,packet['sha256'],p)
    def test_maieutica(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);case=root/'case';state=root/'adaptive';original=dict(original='Synthetic spectral fixture',obstacle='spectral gap',sufficient='Schur complement');packet=hermes.start(original);aion.control(case,original,packet=packet,checkpoints=4);before=case.read_bytes();t=spec('spectral_interval');cert=self.cert(t)
            p=dict(id='route',mechanism='Schur complement',method='direct',evidence='hypothesis',cost=1,residual=2,obligation='spectral gap',lift='tail bound and inertia',pilot='exact rational inertia',falsifier='inconsistent inertia',track='deductive',convergence=dict(kind='close_obligation',scope='universal',goals=['target'],remaining='spectral bound',bridge='Schur complement'))
            row=dict(parent=packet['sha256'],proposal_id='route',engine=dict(kind='advanced',task=t),claim='proved',certificate=cert,translation='Synthetic operator encoding',lift='Only the encoded spectral gap')
            req=dict(domain='analysis',proposals=[p],adaptive45=dict(state_dir=str(state)),convergence=dict(target_scope='universal',recent=[]),graph=dict(nodes={'target':1},routes=[]),maieutica=dict(state_dir=str(state),mission='synthetic493'),research49_evidence=[row],research491={})
            plan=B.plan_case(case,original,req);self.assertEqual(plan['research491']['action'],'compose checked sublemma');self.assertEqual(case.read_bytes(),before);row['certificate']['evidence']['head_dimension']=100;self.assertRaises(ValueError,B.plan_case,case,original,req);self.assertEqual(case.read_bytes(),before)

if __name__=='__main__':
    import sys
    r=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    if not r.wasSuccessful():sys.exit(1)
    print(json.dumps(dict(passed=r.testsRun,total=r.testsRun,generated_diagonal_cases=16,known_zeta_values=4,scope='synthetic engineering only; no conjecture solve-rate measurement')))

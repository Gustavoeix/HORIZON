"""Engineering regressions only; no open conjecture benchmarking."""
import copy,json,math,itertools,unittest,tempfile
from fractions import Fraction as Q
from pathlib import Path
import domains491 as D
import infinite492 as I
import analytic492 as A
import geometry492 as G
import logos as L
import proofsearch as S
import research49 as R
import discovery4 as C
import aion,hermes


def ellipse():return dict(kind='elliptic_regularity',symbol=[0,1],order=1,coercivity='1/2',zero_mean=True)
def heat():return dict(kind='parabolic_smoothing',symbol=[0,1],order=1,coercivity=1,zero_mean=False,time=1,gain=2)
def sob():return dict(kind='sobolev_embedding',dimension=3,sobolev_order=3,derivative_order=1,squared_bound=109)
def compact():return dict(kind='diagonal_compactness',numerator=[1],denominator=[1,2,1],decay_power=2,constant=1,cutoff=10)
def conv():return dict(kind='convolution_l2',finite_kernel=['1/4','-1/8'],left_tail=dict(amplitude='1/16',ratio='1/2'),right_tail=dict(amplitude='1/16',ratio='1/2'),bound='3/4')
def neumann():return dict(conv(),kind='neumann_inverse',terms=4)
def divergence():return dict(kind='divergence_coercivity',variables=['x','y'],matrix=[[[[2,[0,0]],[1,[1,0]]],[[1,[0,0]]]],[[[1,[0,0]]],[[3,[0,0]]]]],coercivity=1)
def nonlinear():return dict(kind='semilinear_elliptic',dimension=3,symbol=[1,1],order=1,coercivity=1,forcing=[[[1,0,0],['1/8',0]]],coefficient='1/4',power=2,radius='1/2')
def reaction():
    t=nonlinear();t['kind']='semilinear_parabolic';t['initial']=t['forcing'];t['forcing']=[];return t

def ode():return dict(kind='analytic_continuation',numerator_matrix=[[[[1,0]]]],denominator=[[1,0]],initial=[[1,0]],centers=[[0,0],['1/4',0]],radii=[1],degree=24,max_error='1/1000000')
def rational_ode():return dict(ode(),denominator=[[1,0],[-1,0]],centers=[[0,0],['1/8','1/8'],['1/4','1/8']],radii=['1/2','1/2'],degree=40,max_error='1/100000')
def mero():return dict(kind='meromorphic_identity',charts=[dict(numerator=[[1,[0]]],denominator=[[1,[1]],[-1,[0]]]),dict(numerator=[[1,[1]],[1,[0]]],denominator=[[1,[2]],[-1,[0]]])])
def conic(kind='groebner_hilbert'):return dict(kind=kind,variables=['x','y','z'],generators=[[[1,[2,0,0]],[1,[0,2,0]],[-1,[0,0,2]]]])
def ci():return dict(kind='projective_smooth_ci',variables=['x','y','z'],generators=[[[1,[1,0,0]]],[[1,[0,2,0]],[-1,[0,0,2]]]])
def empty():return dict(kind='projective_empty',variables=['x','y'],generators=[[[1,[1,0]]],[[1,[0,1]]]])
def contain():return dict(kind='projective_containment',variables=['x','y'],generators=[[[1,[2,0]]]],targets=[[[1,[1,0]]]])

class Base(unittest.TestCase):
    def proved(self,p,work=300000):
        r=D.search(p,work);self.assertEqual(r['status'],'proved',r);self.assertTrue(D.verify(p,r['certificate'])['valid']);self.assertLessEqual(r['work']['work_units'],work);return r['certificate']
    def unknown(self,p):self.assertEqual(D.search(p)['status'],'unknown')
    def bad(self,p,c):self.assertFalse(D.verify(p,c)['valid'])

class Infinite(Base):
    def test_elliptic_poisson(self):self.assertEqual(self.proved(ellipse())['evidence']['norm_bound'],'2')
    def test_zero_mode(self):self.unknown(dict(ellipse(),zero_mean=False))
    def test_wrong_coercivity(self):self.unknown(dict(ellipse(),coercivity=1))
    def test_high_order(self):self.assertEqual(self.proved(dict(ellipse(),symbol=[1,3,3,1],order=3,coercivity=1,zero_mean=False))['evidence']['sobolev_gain'],6)
    def test_halfline_sturm(self):
        # (x-2)^2+(1+x) >= 1+x; shifted coefficients alone fail.
        p=dict(ellipse(),symbol=[5,-3,1],coercivity=1,zero_mean=False)
        self.assertEqual(self.proved(p)['evidence']['positivity']['method'],'compactification')
    def test_halfline_negative_between_integers(self):self.unknown(dict(ellipse(),symbol=['5/4',0,1],coercivity=2,zero_mean=False))
    def test_elliptic_tamper(self):
        p=ellipse();c=self.proved(p);c['evidence']['norm_bound']='1';self.bad(p,c)
    def test_heat(self):self.assertEqual(self.proved(heat())['evidence']['squared_norm_bound'],'2')
    def test_heat_zero_mode_growth(self):self.unknown(dict(heat(),symbol=[-1,2]))
    def test_heat_bad_symbol(self):self.unknown(dict(heat(),symbol=[0,'1/2']))
    def test_heat_tamper(self):
        p=heat();c=self.proved(p);c['evidence']['exponential_power']=0;self.bad(p,c)
    def test_sobolev(self):self.assertEqual(self.proved(sob())['evidence']['summability_gap'],1)
    def test_critical_embedding(self):self.unknown(dict(sob(),dimension=4))
    def test_sobolev_false_bound(self):self.unknown(dict(sob(),squared_bound=1))
    def test_compact(self):self.assertEqual(self.proved(compact())['evidence']['operator_tail_bound'],'1/121')
    def test_no_decay(self):self.unknown(dict(compact(),numerator=[1,1,1]))
    def test_compact_false_tail(self):
        p=compact();c=self.proved(p);c['evidence']['operator_tail_bound']='0';self.bad(p,c)
    def test_conv(self):self.assertEqual(self.proved(conv())['evidence']['l1_bound'],'5/8')
    def test_conv_nonconvergent(self):self.assertRaises(ValueError,D.search,dict(conv(),left_tail=dict(amplitude=1,ratio=1)))
    def test_conv_false_bound(self):self.unknown(dict(conv(),bound='1/4'))
    def test_neumann(self):self.assertEqual(self.proved(neumann())['evidence']['inverse_norm_bound'],'8/3')
    def test_neumann_no_contraction(self):self.unknown(dict(neumann(),finite_kernel=[2],bound=3))
    def test_neumann_false_tail(self):
        p=neumann();c=self.proved(p);c['evidence']['operator_series_tail_bound']='0';self.bad(p,c)
    def test_divergence(self):self.assertEqual(self.proved(divergence())['evidence']['gradient_norm_bound'],'1')
    def test_divergence_nonsymmetric(self):
        t=divergence();t['matrix'][1][0]=[];self.assertRaises(ValueError,D.search,t)
    def test_divergence_no_coercivity(self):self.unknown(dict(divergence(),coercivity=2))
    def test_divergence_missing_chart(self):
        t=divergence();c=self.proved(t);c['evidence']['diagonal_certificates'].pop();self.bad(t,c)
    def test_semilinear(self):self.assertEqual(self.proved(nonlinear())['evidence']['lipschitz'],'1/4')
    def test_semilinear_not_contractive(self):self.unknown(dict(nonlinear(),coefficient=1))
    def test_semilinear_duplicate_freq(self):
        t=nonlinear();t['forcing']*=2;self.assertRaises(ValueError,D.search,t)
    def test_semilinear_tamper(self):
        t=nonlinear();c=self.proved(t);c['evidence']['weight_gain']=6;self.bad(t,c)
    def test_global_reaction(self):self.assertTrue(self.proved(reaction())['evidence']['global_smooth_solution'])
    def test_global_reaction_large_initial(self):self.unknown(dict(reaction(),initial=[[[0,0,0],[1,0]]]))
    def test_reaction_boundary(self):
        t=dict(reaction(),initial=[[[0,0,0],['1/2',0]]])
        self.assertEqual(self.proved(t)['evidence']['mapping_radius'],'1/2')
        self.unknown(dict(t,forcing=[[[0,0,0],[1,0]]]))
        self.assertEqual(self.proved(reaction())['evidence']['mapping_radius'],'3/16')
    def test_global_reaction_tamper(self):
        t=reaction();c=self.proved(t);c['evidence']['integrated_smoothing_bound']='0';self.bad(t,c)
    def test_generated_halfline(self):
        # 35 exact generated polynomials: all (x-a)^2 on x>=0.
        for a in range(-3,4):
            for s in range(5):
                p=[Q(a*a+s),Q(-2*a),Q(1)];b=L.Budget(100000)
                self.assertIsNotNone(I.halfline(p,Q(0),b))
                self.assertIsNone(I.halfline([Q(a*a)-1,Q(-2*a),Q(1)],Q(0),L.Budget(100000))) if a>=0 else None

class Analytic(Base):
    def test_exp(self):
        c=self.proved(ode())['evidence'];x=Q(c['endpoint'][0][0]);err=Q(c['error']);self.assertEqual(x,sum((Q(1,4)**k/math.factorial(k) for k in range(25)),Q(0)));self.assertGreater(err,0)
    def test_complex_rational_path(self):
        t=rational_ode();e=self.proved(t)['evidence'];z=A.g(t['centers'][-1]);actual=A.div(A.ONE,A.add(A.ONE,A.scale(z,Q(-1),L.Budget(100)),L.Budget(100)),L.Budget(100));val=A.g(e['endpoint'][0]);dist=(actual[0]-val[0])**2+(actual[1]-val[1])**2;self.assertLessEqual(dist,Q(e['error'])**2)
    def test_vector_system(self):
        t=dict(ode(),numerator_matrix=[[[[0,0]],[[1,0]]],[[[0,0]],[[0,0]]]],initial=[[1,0],[2,0]])
        e=self.proved(t)['evidence'];self.assertEqual(e['endpoint'],[['3/2','0'],['2','0']])
    def test_singularity_in_disk(self):self.unknown(dict(ode(),denominator=[[1,0],[-1,0]]))
    def test_step_outside_disk(self):self.unknown(dict(ode(),centers=[[0,0],[1,0]]))
    def test_insufficient_accuracy(self):self.unknown(dict(ode(),degree=1))
    def test_forged_endpoint(self):
        t=ode();c=self.proved(t);c['evidence']['endpoint'][0][0]='1';self.bad(t,c)
    def test_forged_error(self):
        t=ode();c=self.proved(t);c['evidence']['error']='0';self.bad(t,c)
    def test_auto_cover(self):
        t=dict(ode(),kind='analytic_auto_path',denominator=[[1,0],[-1,0]],waypoints=[[0,0],['1/2',0]],max_depth=8,degree=48);del t['centers'];del t['radii'];e=self.proved(t)['evidence'];self.assertEqual(len(e['cover']['radii']),2);self.assertLessEqual(abs(Q(e['continuation']['endpoint'][0][0])-2),Q(e['continuation']['error']))
    def test_auto_singular_segment(self):
        t=dict(ode(),kind='analytic_auto_path',denominator=[[1,0],[-1,0]],waypoints=[[0,0],[2,0]],max_depth=4);del t['centers'];del t['radii'];self.unknown(t)
    def test_auto_path_tamper(self):
        t=dict(ode(),kind='analytic_auto_path',denominator=[[1,0],[-1,0]],waypoints=[[0,0],['1/2',0]],max_depth=8,degree=48);del t['centers'];del t['radii'];c=self.proved(t);c['evidence']['cover']['centers'][1]=[0,0];self.bad(t,c)
    def test_meromorphic(self):self.proved(mero())
    def test_meromorphic_false(self):
        t=mero();t['charts'][1]['numerator']=[[1,[0]]];self.unknown(t)
    def test_meromorphic_zero_denominator(self):
        t=mero();t['charts'][0]['denominator']=[];self.assertRaises(ValueError,D.search,t)

class Geometry(Base):
    def test_conic_hilbert(self):
        e=self.proved(conic())['evidence']['hilbert'];self.assertEqual(e['hilbert_polynomial'],['1','2']);self.assertEqual(e['projective_dimension'],1);self.assertEqual(e['multiplicity'],2)
    def test_nontrivial_buchberger(self):
        t=dict(kind='groebner_hilbert',variables=['x','y'],generators=[[[1,[2,0]],[-1,[0,2]]],[[1,[1,1]]]])
        e=self.proved(t)['evidence'];self.assertGreater(len(e['groebner_basis']),2);self.assertEqual(e['hilbert']['krull_dimension'],0);self.assertEqual(e['hilbert']['multiplicity'],4)
    def test_polynomial_ring(self):
        e=self.proved(dict(conic(),generators=[]))['evidence']['hilbert'];self.assertEqual(e['krull_dimension'],3);self.assertEqual(e['hilbert_polynomial'],['1','3/2','1/2'])
    def test_unit_ideal(self):
        e=self.proved(dict(conic(),generators=[[[1,[0,0,0]]]]))['evidence']['hilbert'];self.assertEqual(e['numerator'],[]);self.assertIsNone(e['krull_dimension'])
    def test_nonhomogeneous_rejected(self):self.assertRaises(ValueError,D.search,dict(conic(),generators=[[[1,[1,0,0]],[1,[0,0,0]]]]))
    def test_basis_membership_tamper(self):
        t=conic();c=self.proved(t);c['evidence']['groebner_basis'][0]['combination']=[];self.bad(t,c)
    def test_missing_S_pair(self):
        t=dict(kind='groebner_hilbert',variables=['x','y'],generators=[[[1,[2,0]],[-1,[0,2]]],[[1,[1,1]]]])
        c=self.proved(t);c['evidence']['groebner_basis'].pop();self.bad(t,c)
    def test_hilbert_tamper(self):
        t=conic();c=self.proved(t);c['evidence']['hilbert']['multiplicity']=1;self.bad(t,c)
    def test_generated_monomial_hilbert(self):
        # Independently enumerate every degree-0..8 standard monomial for 16
        # different homogeneous monomial ideals, compare generating series.
        for a,b in itertools.product(range(1,5),repeat=2):
            t=dict(kind='groebner_hilbert',variables=['x','y','z'],generators=[[[1,[a,0,0]]],[[1,[0,b,0]]]])
            e=self.proved(t)['evidence']['hilbert'];self.assertEqual(e['multiplicity'],a*b)
            for k in range(9):
                actual=sum(1 for i in range(k+1) for j in range(k-i+1) if i<a and j<b)
                predicted=sum(c*math.comb(k-j+2,2) for j,c in enumerate(e['numerator']) if j<=k)
                self.assertEqual(actual,predicted)
    def test_projective_empty(self):self.proved(empty())
    def test_nonempty(self):self.unknown(dict(empty(),generators=[[[1,[1,0]]]]))
    def test_smooth_conic(self):self.proved(conic('projective_smooth_ci'))
    def test_smooth_complete_intersection(self):self.assertEqual(self.proved(ci())['evidence']['rank'],2)
    def test_singular(self):self.unknown(dict(conic('projective_smooth_ci'),generators=[[[1,[1,1,0]]]]))
    def test_incomplete_chart(self):
        t=ci();c=self.proved(t);c['evidence']['charts'].pop();self.bad(t,c)
    def test_containment_radical(self):self.proved(contain())
    def test_containment_false(self):self.unknown(dict(contain(),targets=[[[1,[0,1]]]]))
    def test_containment_chart_tamper(self):
        t=contain();c=self.proved(t);c['evidence']['charts'][0]['target']=1;self.bad(t,c)

class Integration(Base):
    def test_all_new_task_types(self):
        for t in (ellipse(),heat(),sob(),compact(),conv(),neumann(),divergence(),nonlinear(),reaction(),ode(),mero(),conic(),empty(),ci(),contain()):
            e=dict(kind='advanced',task=t);r=R.execute(e);self.assertEqual(r['status'],'proved',r);self.assertTrue(R.verify(e,r['certificate'],'proved')['valid'])
    def test_logical_composition(self):
        p=dict(assumptions=[],goal=['and',['exact','P'],['exact','Q']],exact_tasks={'P':dict(kind='advanced',task=ellipse()),'Q':dict(kind='advanced',task=nonlinear())});r=S.run(p,steps=30);self.assertEqual(r['status'],'proved');self.assertTrue(S.verify(p,r['certificate'])['valid']);self.assertLessEqual(r['statistics']['exact_search_work'],r['statistics']['limits']['exact_work'])
    def test_computed_not_axiom(self):
        for t in (ode(),conic()):
            p=dict(assumptions=[],goal=['exact','P'],exact_tasks={'P':dict(kind='advanced',task=t)});self.assertRaises(ValueError,S.run,p)
    def test_low_budget(self):
        r=D.search(rational_ode(),100);self.assertEqual(r['status'],'unknown');self.assertLessEqual(r['work']['work_units'],100)
    def test_task_binding(self):
        p=ellipse();c=self.proved(p);self.bad(dict(p,coercivity='1/4'),c)
    def test_maieutica_live_certificate(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);case=root/'case.json';state=root/'adaptive';original=dict(original='Synthetic elliptic fixture',assumptions=['Mean-zero forcing on torus'],obstacle='elliptic coercivity',sufficient='Fourier multiplier bound');packet=hermes.start(original);aion.control(case,original,packet=packet,checkpoints=4);before=case.read_bytes()
            t=ellipse();cert=self.proved(t);p=dict(id='route',mechanism='Fourier elliptic estimate',method='direct',evidence='hypothesis',cost=1,residual=2,obligation='elliptic estimate',lift='Fourier inversion',pilot='half-line coercivity',falsifier='negative symbol',track='deductive',convergence=dict(kind='close_obligation',scope='universal',goals=['target'],remaining='coercivity inequality',bridge='exact Fourier identity'))
            row=dict(parent=packet['sha256'],proposal_id='route',engine=dict(kind='advanced',task=t),claim='proved',certificate=cert,translation='Exact fixture Fourier encoding',lift='Symbol inequality proves inverse estimate for this fixture')
            req=dict(domain='analysis',proposals=[p],adaptive45=dict(state_dir=str(state)),convergence=dict(target_scope='universal',recent=[]),graph=dict(nodes={'target':1},routes=[]),maieutica=dict(state_dir=str(state),mission='synthetic492'),research49_evidence=[row],research491={})
            plan=C.plan_case(case,original,req);self.assertEqual(plan['research491']['action'],'compose checked sublemma');self.assertEqual(case.read_bytes(),before);self.assertEqual(plan['selected']['evidence'],'hypothesis')
            row['certificate']['evidence']['norm_bound']='1';self.assertRaises(ValueError,C.plan_case,case,original,req);self.assertEqual(case.read_bytes(),before)
    def test_active_resume(self):
        with tempfile.TemporaryDirectory() as td:
            case=Path(td)/'case';original=dict(original='Synthetic exact advanced domains',obstacle='fixture',sufficient='fixture exact checks');packet=hermes.start(original);aion.control(case,original,packet=packet,checkpoints=4);before=case.read_bytes();routes=[dict(id=k,engine=dict(kind='advanced',task=t),translation='Exact synthetic domain fixture',lift='Only the encoded fixture conclusion',depends_on=[]) for k,t in [('elliptic',ellipse()),('analytic',ode())]];p=dict(routes=routes)
            r=R.active(case,original,packet['sha256'],p,actions=1);self.assertEqual(case.read_bytes(),before)
            r2=R.active(case,original,packet['sha256'],p,snapshot=r['active_snapshot'],actions=1);self.assertEqual(case.read_bytes(),before);self.assertEqual({z['status'] for z in r2['routes'].values()},{'proved'})
            aion.control(case,original,'Arithmos Persistence Pause');self.assertRaises(ValueError,R.active,case,original,packet['sha256'],p)

if __name__=='__main__':
    import sys
    suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]);r=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite)
    if not r.wasSuccessful():sys.exit(1)
    print(json.dumps(dict(passed=r.testsRun,total=r.testsRun,generated_halfline_cases=55,generated_hilbert_ideals=16,hilbert_degrees_each=9,scope='synthetic engineering only; no conjecture solve-rate measurement')))

"""Synthetic software regressions only. No new conjecture investigations."""
import copy
from fractions import Fraction as Q
import json
from pathlib import Path
import random
import tempfile
import unittest

import logos as L
import aion
import hermes
import discovery4 as D


def algebra(n, eq, relation, poly=None, nonzero=None, domain='Q'):
    g={'relation':relation}
    if relation!='inconsistent':g['poly']=poly
    return dict(kind='algebra',variables=['x'+str(i) for i in range(n)],domain=domain,
                equalities=eq,nonzero=nonzero or [],goal=g)


def row(relation,*coefficients):
    return dict(relation=relation,coefficients=list(coefficients))


def linear(n, constraints, goal):
    return dict(kind='linear',variables=['x'+str(i) for i in range(n)],constraints=constraints,goal=goal)


def quadratic(n,terms):
    return dict(kind='quadratic',variables=['x'+str(i) for i in range(n)],poly=terms)


class DeductionTests(unittest.TestCase):
    def test_rational_roundtrip(self):
        n = 1 << (L.MAX_BITS - 1)
        value = Q(-n, n + 1)
        self.assertEqual(L.q(L.qstr(value)), value)
        for bad in (str(2*n), '1/' + str(2*n)):
            self.assertRaises(ValueError, L.q, bad)

    def result(self,t,expected,kind=None,work=180000):
        r=L.search(t,work);self.assertEqual(r['status'],expected,r)
        self.assertLessEqual(r['work']['search_used'],work)
        if expected!='unknown':
            self.assertTrue(r['verification']['valid']);self.assertTrue(L.verify(t,r['certificate'])['valid'])
            if kind:self.assertEqual(r['certificate']['evidence']['type'],kind)
        else:self.assertIsNone(r['certificate'])
        return r

    def test_critical_pair(self):
        t=algebra(2,[[[1,[1,1]],[-1,[0,0]]],[[1,[2,0]],[-1,[0,0]]]],'eq',[[1,[0,1]],[-1,[1,0]]])
        r=self.result(t,'proved','ideal');self.assertGreater(r['attempts'][0]['detail']['critical_pairs'],0)

    def test_radical_membership(self):
        t=algebra(1,[[[1,[2]]]],'eq',[[1,[1]]]);r=self.result(t,'proved','ideal')
        self.assertEqual(r['certificate']['evidence']['route'],'radical')
        self.assertEqual(r['attempts'][0]['outcome'],'unknown')

    def test_nonzero_saturation(self):
        self.result(algebra(2,[[[1,[1,1]]]],'eq',[[1,[0,1]]],[[[1,[1,0]]]]),'proved','ideal')

    def test_nonzero_goal(self):
        t=algebra(2,[[[1,[1,1]],[-1,[0,0]]]],'neq',[[1,[1,0]]]);r=self.result(t,'proved','ideal')
        self.assertEqual(r['certificate']['evidence']['route'],'nonzero')

    def test_empty_equalities_zero_goal(self):
        self.result(algebra(1,[],'eq',[]),'proved','ideal')

    def test_inconsistent_nonzero_zero(self):
        self.result(algebra(1,[],'inconsistent',nonzero=[[]]),'proved','ideal')

    def test_zero_generator(self):
        self.result(algebra(1,[[],[[1,[1]]]],'eq',[[1,[1]]]),'proved','ideal')

    def test_rational_coefficients(self):
        self.result(algebra(1,[[['1/3',[1]],['-2/7',[0]]]],'eq',[[7,[1]],[-6,[0]]]),'proved','ideal')

    def test_exact_algebraic_witness(self):
        self.result(algebra(1,[[[1,[2]],[-1,[0]]]],'eq',[[1,[1]],[-1,[0]]]),'refuted','point')

    def test_nonzero_hypothesis_respected(self):
        self.result(algebra(1,[],'neq',[[1,[1]]],nonzero=[[[1,[1]]]]),'proved','ideal')

    def test_irrational_real_case_is_unknown(self):
        # The polynomial is solvable over R but no rational grid point solves it.
        self.result(algebra(1,[[[1,[2]],[-2,[0]]]],'inconsistent',domain='R'),'unknown')

    def test_no_integer_root_modular(self):
        t=algebra(1,[[[1,[2]],[-3,[0]]]],'inconsistent',domain='Z');r=self.result(t,'proved','modular')
        self.assertEqual(r['certificate']['evidence']['checked'],r['certificate']['evidence']['modulus'])

    def test_multivariate_modular(self):
        t=algebra(2,[[[1,[2,0]],[1,[0,2]],[-3,[0,0]]]],'inconsistent',domain='Z')
        r=self.result(t,'proved','modular');self.assertEqual(r['certificate']['evidence']['checked'],r['certificate']['evidence']['modulus']**2)

    def test_modular_clears_denominators(self):
        t=algebra(1,[[['1/2',[1]],['-1/4',[0]]]],'inconsistent',domain='Z');self.result(t,'proved','modular')

    def test_modular_ignores_nonzero_hypothesis(self):
        t=algebra(1,[[[1,[1]],[-2,[0]]]],'inconsistent',nonzero=[[[1,[1]]]],domain='Z')
        self.result(t,'refuted','point')

    def test_modular_not_allowed_on_reals(self):
        t=algebra(1,[[[1,[2]],[-3,[0]]]],'inconsistent',domain='Z');r=self.result(t,'proved','modular')
        t=dict(t,domain='R');cert=dict(r['certificate'],statement=L.digest(t));self.assertFalse(L.verify(t,cert)['valid'])

    def test_refuted_integer_goal(self):
        t=algebra(1,[],'eq',[[1,[1]]],domain='Z');r=self.result(t,'refuted','point')
        self.assertTrue(all(Q(x).denominator==1 for x in r['certificate']['evidence']['values']))

    def test_ideal_certificate_tamper(self):
        t=algebra(1,[[[1,[1]]]],'eq',[[1,[1]]]);r=self.result(t,'proved','ideal');c=copy.deepcopy(r['certificate']);c['evidence']['combination'][0][1][0][0]='2'
        self.assertFalse(L.verify(t,c)['valid'])

    def test_wrong_ideal_route(self):
        t=algebra(1,[[[1,[1]]]],'eq',[[1,[1]]]);c=self.result(t,'proved','ideal')['certificate'];c['evidence']['route']='inconsistent';self.assertFalse(L.verify(t,c)['valid'])

    def test_modular_coverage_tamper(self):
        t=algebra(1,[[[1,[2]],[-3,[0]]]],'inconsistent',domain='Z');c=self.result(t,'proved','modular')['certificate'];c['evidence']['checked']-=1;self.assertFalse(L.verify(t,c)['valid'])

    def test_statement_binding(self):
        t=algebra(1,[[[1,[1]]]],'eq',[[1,[1]]]);c=self.result(t,'proved','ideal')['certificate'];t['goal']['poly']=[[1,[0]]];self.assertFalse(L.verify(t,c)['valid'])

    def test_budget_reports_unknown(self):
        t=algebra(1,[[[1,[2]],[-2,[0]]]],'inconsistent',domain='R');r=self.result(t,'unknown',work=100);self.assertTrue(r['attempts'])

    def test_reject_executable_text(self):
        t=algebra(1,[[['__import__("os")',[1]]]],'eq',[])
        with self.assertRaises(ValueError):L.search(t)

    def test_reject_float(self):
        with self.assertRaises(ValueError):L.search(algebra(1,[[[0.1,[1]]]],'eq',[]))

    def test_reject_unknown_relation(self):
        with self.assertRaises(ValueError):L.search(algebra(1,[],'ge',[]))

    def test_linear_positive(self):
        self.result(linear(2,[row('ge',1,0,0),row('gt',0,1,0)],row('gt',1,1,0)),'proved','linear_combination')

    def test_linear_equalities_two_branches(self):
        t=linear(2,[row('eq',1,-1,-2),row('eq',0,1,-3)],row('eq',1,0,-5));r=self.result(t,'proved','linear_combination')
        self.assertEqual(set(r['certificate']['evidence']['branches']),{'negative','positive'})

    def test_linear_strict_zero_contradiction(self):
        self.result(linear(1,[row('gt',1,0),row('ge',-1,0)],dict(relation='inconsistent')),'proved','linear_combination')

    def test_linear_nonstrict_boundary_is_feasible(self):
        t=linear(1,[row('ge',1,0),row('ge',-1,0)],dict(relation='inconsistent'));r=self.result(t,'refuted','point');self.assertEqual(r['certificate']['evidence']['values'],['0'])

    def test_linear_counterexample_not_in_grid(self):
        t=linear(1,[row('gt',1,-100)],row('gt',1,-200));r=self.result(t,'refuted','point');self.assertEqual(r['attempts'][0]['route'],'fourier_motzkin');self.assertTrue(100<Q(r['certificate']['evidence']['values'][0])<=200)

    def test_linear_reverse_substitution(self):
        t=linear(3,[row('eq',1,-1,0,-100),row('eq',0,1,-1,-200),row('gt',0,0,1,-300)],dict(relation='inconsistent'))
        r=self.result(t,'refuted','point');x,y,z=map(Q,r['certificate']['evidence']['values']);self.assertEqual(x-y,100);self.assertEqual(y-z,200);self.assertGreater(z,300)

    def test_linear_empty_constraints(self):
        self.result(linear(1,[],row('ge',1,0)),'refuted','point')

    def test_linear_constant_tautology(self):
        self.result(linear(1,[],row('ge',0,0)),'proved','linear_combination')

    def test_linear_tampered_negative_weight(self):
        t=linear(1,[row('ge',1,0)],row('ge',1,0));c=self.result(t,'proved','linear_combination')['certificate'];c['evidence']['branches']['negative'][0][1]='-1';self.assertFalse(L.verify(t,c)['valid'])

    def test_linear_missing_branch(self):
        t=linear(1,[row('eq',1,0)],row('eq',1,0));c=self.result(t,'proved','linear_combination')['certificate'];del c['evidence']['branches']['positive'];self.assertFalse(L.verify(t,c)['valid'])

    def test_linear_strict_weight_zero(self):
        t=linear(1,[row('gt',1,0),row('ge',-1,0)],dict(relation='inconsistent'));c=self.result(t,'proved','linear_combination')['certificate'];c['evidence']['branches']['inconsistent']=[[0,'0'],[1,'0']];self.assertFalse(L.verify(t,c)['valid'])

    def test_quadratic_singular(self):
        self.result(quadratic(2,[[1,[2,0]],[2,[1,1]],[1,[0,2]]]),'proved','squares')

    def test_quadratic_shifted_square(self):
        self.result(quadratic(1,[[1,[2]],[-4,[1]],[4,[0]]]),'proved','squares')

    def test_quadratic_negative_direction_at_infinity(self):
        self.result(quadratic(1,[[-1,[2]],[100,[0]]]),'refuted','point')

    def test_quadratic_zero_diagonal_offdiagonal(self):
        self.result(quadratic(2,[[2,[1,1]]]),'refuted','point')

    def test_quadratic_unbounded_affine(self):
        self.result(quadratic(1,[[1,[1]],[10000,[0]]]),'refuted','point')

    def test_quadratic_zero(self):
        self.result(quadratic(1,[]),'proved','squares')

    def test_quadratic_indefinite_after_elimination(self):
        self.result(quadratic(2,[[1,[2,0]],[4,[1,1]],[1,[0,2]]]),'refuted','point')

    def test_quadratic_tiny_negative(self):
        self.result(quadratic(1,[['-1/'+str(10**100),[2]],[1,[0]]]),'refuted','point')

    def test_quadratic_bad_degree(self):
        with self.assertRaises(ValueError):L.search(quadratic(1,[[1,[3]]]))

    def test_quadratic_tamper_squares(self):
        t=quadratic(1,[[1,[2]]]);c=self.result(t,'proved','squares')['certificate'];c['evidence']['terms'][0][0]='-1';self.assertFalse(L.verify(t,c)['valid'])

    def test_generated_polynomial_ideal_identities(self):
        rng=random.Random(46047)
        for _ in range(30):
            r=L.Ring(2,L.Budget(600000));gs=[{(1,0):Q(1),(0,1):Q(rng.randint(-3,3)),(0,0):Q(rng.randint(-5,5))},
                                             {(0,1):Q(1),(0,0):Q(rng.randint(-5,5))}]
            gs=[r.clean(g) for g in gs];target={}
            for g in gs:target=r.add(target,r.mul(g,r.clean({(2,0):Q(rng.randint(-3,3)),(0,1):Q(rng.randint(-3,3)),(0,0):Q(rng.randint(-3,3))})))
            self.result(algebra(2,[r.expand(g) for g in gs],'eq',r.expand(target)),'proved','ideal')

    def test_generated_quadratic_squares(self):
        rng=random.Random(4701)
        for _ in range(40):
            r=L.Ring(3,L.Budget(600000));p={}
            for j in range(3):
                a=r.const(rng.randint(-4,4))
                for i in range(3):a=r.add(a,r.var(i),Q(rng.randint(-4,4)))
                p=r.add(p,r.mul(a,a),Q(rng.randint(1,6),rng.randint(1,5)))
            self.result(quadratic(3,r.expand(p)),'proved','squares')

    def test_generated_affine_feasible_systems(self):
        rng=random.Random(4702)
        for _ in range(30):
            point=[rng.randint(-100,100) for _ in range(3)];cs=[]
            for j in range(8):
                a=[rng.randint(-4,4) for _ in range(3)];s=rng.randint(1,5);b=s-sum(x*y for x,y in zip(a,point));cs.append(row('gt',*a,b))
            self.result(linear(3,cs,dict(relation='inconsistent')),'refuted','point')

    def test_isolated_discovery_worker(self):
        t=quadratic(1,[[1,[2]]]);r=D.hybrid(dict(kind='logos',task=t,work=20000));self.assertEqual(r['status'],'proved');self.assertTrue(L.verify(t,r['certificate'])['valid'])

    def test_live_plan_evidence_and_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);case=root/'case.json';journal=root/'journal';journal.mkdir();state=root/'adaptive'
            problem=dict(original='Synthetic fixture: for each real x, x squared is nonnegative.',obstacle='nonnegative square',sufficient='square identity')
            packet=hermes.start(problem);aion.control(case,problem,packet=packet,checkpoints=2)
            prop=dict(id='square',mechanism='quadratic sum of squares',method='direct',evidence='hypothesis',cost=1,residual=1,obligation='nonnegative square',lift='same real variable',pilot='exact quadratic search',falsifier='negative rational point',track='deductive',convergence=dict(kind='complete_proof',scope='universal',goals=['target'],remaining='review certificate',bridge='identity'))
            req=dict(domain='algebra',proposals=[prop],adaptive45={'state_dir':str(state)},convergence={'target_scope':'universal','recent':[]},graph={'nodes':{'target':1},'routes':[]},maieutica={'state_dir':str(state),'mission':'synthetic-logos'})
            t=quadratic(1,[[1,[2]]]);cert=L.search(t)['certificate'];record=dict(parent=packet['sha256'],proposal_id='square',task=t,certificate=cert,translation='Real x is the sole variable.',lift='The encoded polynomial is the original square.')
            req['logos_evidence']=[record];before=case.read_bytes();plan=D.plan_case(case,problem,req);data=plan['maieutica']['research_data'];self.assertEqual(data['exact_sublemmas'][0]['claim'],'proved');self.assertEqual(data['proposal']['evidence'],'hypothesis');self.assertEqual(before,case.read_bytes())
            self.assertEqual(plan,D.plan_case(case,problem,req))
            r=plan['maieutica']['selected']['id'];other=copy.deepcopy(req);other['logos_evidence'][0]['lift']='Alternate host text.';self.assertNotEqual(D.plan_case(case,problem,other)['maieutica']['selected']['id'],r)
            stale=copy.deepcopy(req);stale['logos_evidence'][0]['parent']='stale'
            with self.assertRaises(ValueError):D.plan_case(case,problem,stale)
            tamper=copy.deepcopy(req);tamper['logos_evidence'][0]['certificate']['evidence']['terms'][0][0]='2'
            with self.assertRaises(ValueError):D.plan_case(case,problem,tamper)
            ev=dict(parent=packet['sha256'],method='direct',action='proof',argument='For real x, the square equals the nonnegative square with coefficient one.',depends=[])
            with self.assertRaises(ValueError):D.commit(case,problem,other,ev,journal,r)
            self.assertEqual(case.read_bytes(),before)
            result=D.commit(case,problem,req,ev,journal,r)['data'];self.assertEqual(result['actions'],1);self.assertEqual(result['packet']['state']['phase'],'CANDIDATE')
            self.assertEqual(aion.replay(packet,problem,journal,result['journal']),result['packet'])


if __name__=='__main__':
    import sys
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(DeductionTests)
    result=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite)
    print(json.dumps(dict(passed=result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),tests=result.testsRun,
                          generated_cases=100,scope='synthetic software regressions; not evidence of new conjecture solve rate')))
    sys.exit(not result.wasSuccessful())

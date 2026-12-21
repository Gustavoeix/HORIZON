from copy import deepcopy
from fractions import Fraction as Q
from itertools import product
from math import comb
import unittest
from frontier.forge import algorithms51 as A
from frontier.forge import algorithms51_expr as E


def bounds(terms, box=(('0','1'),), value='0'):
    return {"objects":{"f":{"type":"polynomial","variables":list("xyzw"[:len(box)]),
                           "terms":[{"powers":list(e),"coefficient":str(c)} for e,c in terms]}},
            "relations":[{"type":"rational_box","on":"f","bounds":[list(b) for b in box]}],
            "target":{"type":"lower_bound","on":"f","value":value}}

def expr(ast,limit,vs=("x","y")):
    return {"objects":{"f":{"type":"polynomial_expression","variables":list(vs),"expression":ast}},
            "relations":[{"type":"rational_ring","on":"f"}],
            "target":{"type":"equivalent_within_cost","on":"f","max_ops":limit}}

class PolynomialBounds(unittest.TestCase):
    def run_ok(self,p,**opts):
        r=A.discover(p,budget=opts.pop("budget",100),**opts)
        self.assertTrue(r["verified"]); self.assertTrue(A.verify_candidate(p,r["certificate"])); return r
    def test_concave(self):
        p=bounds([((1,),1),((2,),-1)])
        r=self.run_ok(p); self.assertEqual(r['certificate'],{'kind':'bernstein_box_v1','tree':{'lower':'0'}})
        p['target']['value']='1/99'; self.assertFalse(A.verify_candidate(p,r['certificate']))
        s=self.run_ok(p); self.assertEqual(s['status'],'refuted')
        self.assertFalse(s['result']['holds'])
    def test_subdivide_quartic(self):
        p=bounds([((j,),Q(comb(4,j))*(-Q(1,2))**(4-j)) for j in range(5)])
        r=self.run_ok(p); c=r['certificate']; self.assertEqual(c['tree']['axis'],0)
        self.assertEqual(r['work_used'],3)
        c['tree']['left']['lower']='1/999'; self.assertFalse(A.verify_candidate(p,c))
        self.assertEqual(A.discover(p,budget=2)['status'],'open')
        self.assertEqual(A.discover(p,budget=100,ablate=['subdivision'])['status'],'open')
    def test_quadratic_tangent_reconstruct(self):
        # (x-y-1/3)^2+(y-2/5)^2. Unique minimizer (11/15,2/5).
        p=bounds([((2,0),1),((0,2),2),((1,1),-2),((1,0),'-2/3'),
                  ((0,1),'-2/15'),((0,0),'61/225')],[['0','1'],['0','1']])
        c=self.run_ok(p)['certificate']; self.assertEqual(c['kind'],'quadratic_tangent_box_v1')
        self.assertEqual(c['point'],['11/15','2/5'])
        t=deepcopy(c); t['squares'][0]['weight']='-1'; self.assertFalse(A.verify_candidate(p,t))
        t=deepcopy(c); t['point'][1]='1/5'; self.assertFalse(A.verify_candidate(p,t))
        p['target']['value']='1/300'; self.assertEqual(self.run_ok(p)['status'],'refuted')
    def test_kkt_boundary(self):
        p=bounds([((2,0),1),((1,1),-2),((0,2),2),((0,1),1)],
                 [['-1','1'],['0','1']])
        c=self.run_ok(p)['certificate']; self.assertTrue(A.verify_candidate(p,c))
        sub=bounds([((1,),1)])
        invalid={'kind':'quadratic_tangent_box_v1','point':['1'],'value':'1','squares':[]}
        self.assertFalse(A.verify_candidate(sub,invalid))
    def test_inconclusive_does_not_refute(self):
        # A repeated interior rational root not on the bounded dyadic cuts.
        p=bounds([((j,),Q(comb(4,j))*(-Q(1,3))**(4-j)) for j in range(5)])
        r=A.discover(p,budget=200); self.assertEqual(r['status'],'open')
        self.assertIsNone(r['certificate'])
    def test_de_casteljau_and_two_conversions(self):
        # Full exact grid comparison of all degree<=3 bivariate sparse monomials.
        b=((Q(-2,3),Q(1,2)),(Q(3,2),Q(3))); d=(3,3)
        for e in product(range(4),repeat=2):
            f={e:Q(7,5),(0,0):Q(-1,9)}
            net=A._net(f,b,d); self.assertEqual(min(net.values()),A._direct_lower(f,b,d))
            for j in (0,1):
                for sub,bd in zip(A._bisect(net,d,j),A._subboxes(b,j)):
                    self.assertEqual(sub,A._net(f,bd,d)); self.assertEqual(min(sub.values()),A._direct_lower(f,bd,d))
    def test_type_checks_and_proof_mutations(self):
        p=bounds([((1,),1)])
        c={'kind':'bernstein_box_v1','tree':{'lower':'0'}}
        for change in (lambda t:t['relations'][0].update(bounds=[['1','0']]),
                       lambda t:t['objects']['f']['terms'][0].update(powers=[True]),
                       lambda t:t['objects']['f'].update(guard='unknown'),
                       lambda t:t.update(assumptions=[{'type':'uninterpreted','on':'f'}])):
            q=deepcopy(p); change(q); self.assertFalse(A.verify_candidate(q,c))
        self.assertFalse(A.verify_candidate(p,{'kind':'bernstein_box_v1','tree':{'axis':0,'left':{'lower':'0'}}}))
        self.assertFalse(A.verify_candidate(p,{'kind':'rational_box_counterexample_v1','point':['-1'],'value':'-1'}))
        self.assertFalse(A.verify_candidate(p,{'kind':'rational_box_counterexample_v1','point':['0'],'value':'0'}))
    def test_duplicates_and_zero(self):
        for p in (bounds([]),bounds([((1,),-2),((1,),2)])):
            self.assertEqual(self.run_ok(p,budget=1)['certificate']['tree']['lower'],'0')
            self.assertEqual(A.discover(p,budget=0)['work_used'],0)
    def test_circuits(self):
        p=expr(['add',['mul','x','x'],['mul','x','y']],2)
        q=self.run_ok(p,budget=50,ablate=['cegis'])
        self.assertTrue(q['result']['equivalent'])
        self.assertEqual(q['certificate']['operations'],2)
        self.assertEqual(q['search'][0]['method'],'equality_saturation')
        p['objects']['f']['expression'][0]='sub'; self.assertFalse(A.verify_candidate(p,q['certificate']))
    def test_cegis_spurious_fit_counterexample(self):
        p=expr(['sub','x',['mul','x','x']],0,('x',))
        r=A.discover(p,budget=100,ablate=['equality_saturation'])
        self.assertEqual(r['status'],'open'); self.assertIn([2],r['refinements'])
        fake={'kind':'rational_circuit_identity_v1','expression':'0','operations':0}
        self.assertFalse(A.verify_candidate(p,fake))
    def test_cegis_nonlocal_constant(self):
        p=expr(['sub',['mul',['add','x','2'],['add','x','2']],['mul','x',['add','x','4']]],0,('x',))
        r=self.run_ok(p,budget=150,ablate=['equality_saturation'])
        self.assertEqual(r['certificate']['expression'],'4'); self.assertEqual(r['search'][-1]['method'],'cegis')
    def test_cegis_escape_rewrite(self):
        # Expanded x^3-x^2-x+1; target factor (x-1)^2*(x+1).
        x='x'; s=['sub',x,'1']
        # Independent theorem checking not limited to CEGIS's enumerated grammar bound.
        p=expr(['add',['sub',['sub',['mul',x,['mul',x,x]],['mul',x,x]],x],'1'],5,('x',))
        t=['mul',['mul',s,s],['add',x,'1']]
        self.assertTrue(A.verify_candidate(p,{'kind':'rational_circuit_identity_v1','operations':5,'expression':t}))
        self.assertFalse(A.verify_candidate(p,{'kind':'rational_circuit_identity_v1','operations':4,'expression':t}))
    def test_empty_budget_and_disabled(self):
        p=expr(['sub','x','x'],0)
        for b in (0,1,2,3,10):
            self.assertLessEqual(A.discover(p,budget=b)['work_used'],b)
        self.assertEqual(A.discover(p,budget=100,ablate=['cegis','equality_saturation'])['status'],'open')
    def test_no_unsafe_divisions(self):
        with self.assertRaises(ValueError): E._obj(expr(['div','x','x'],0))
        p=expr(['mul','x','1'],0)
        for t in (['div','x','x'], '1/0', True, 0.0, 'z'):
            c={'kind':'rational_circuit_identity_v1','operations':0,'expression':t}
            self.assertFalse(A.verify_candidate(p,c))
    def test_congruence_and_nested_extract(self):
        p=expr(['sub',['mul',['add','x','0'],'y'],['mul','y','x']],0)
        r=self.run_ok(p,budget=60,ablate=['cegis'])
        self.assertEqual(r['certificate']['expression'],'0')

if __name__=='__main__': unittest.main()

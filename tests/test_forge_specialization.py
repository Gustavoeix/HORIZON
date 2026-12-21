import copy
from itertools import combinations,product
import random
import unittest

from frontier.forge.specialization import KIND, solve_specialized, verify_specialized, _solve_connected

def make(xs, w, forms=()):
    return dict(kind=KIND, domains=xs, weights=w,
                avoid=[{"coeff":list(a),"offset":b} for a,b in forms])

def enumerate_image(goal):
    ys=set()
    for point in product(*goal["domains"]):
        if all(row["offset"]+sum(a*b for a,b in zip(row["coeff"],point)) for row in goal["avoid"]):
            ys.add(sum(a*b for a,b in zip(goal["weights"],point)))
    return ys

class ForgeSpecializationTests(unittest.TestCase):
    def check(self,g, budget=100000, expected=None):
        r=solve_specialized(g,budget=budget)
        c=r["certificate"]
        self.assertTrue(verify_specialized(g,c))
        self.assertLessEqual(r["work"],budget)
        n=len(enumerate_image(g))
        self.assertLessEqual(c['lower'],n)
        self.assertGreaterEqual(c['upper'],n)
        self.assertEqual(c['exact'],r['status']=='proved')
        if expected is not None:
            self.assertEqual((c['lower'],c['upper']),expected)
        return r

    def test_restricted_sumset_three_parts(self):
        n=10; h=3; A=list(range(1,n+1))
        F=[]
        for i,j in combinations(range(h),2):
            v=[0]*h; v[i]=1; v[j]=-1; F.append((v,0))
        r=self.check(make([A]*h,[1]*h,F), expected=(h*(n-h)+1,)*2)
        self.assertEqual(r['certificate']['coefficient_witness']['k'],21)
        self.assertNotEqual(r['certificate']['coefficient_witness']['coefficient'],0)

    def test_distinct_mixed_weights(self):
        A=[-3,-1,1,3,5]
        g=make([A,A],[1,-1],[([1,-1],0)])
        r=self.check(g)
        self.assertEqual(len(enumerate_image(g)),8)
        self.assertEqual(r['certificate']['lattice_step'],2)
        self.assertLessEqual(r['certificate']['lower'],8)

    def test_weighted_list_coloring_and_asymmetric_domains(self):
        A=[1,2,3,4]
        g=make([A,A,A],[1,1,1],[([1,-1,0],0),([0,1,-1],0)])
        r=self.check(g)
        self.assertGreaterEqual(r['certificate']['lower'],7)
        g=make([[2,3,7],[10,20,30,40]],[2,-3],[([1,1],-13),([1,-1],0)])
        self.check(g)

    def test_saturating_pigeonhole(self):
        A=[0,1]
        g=make([A,A,A],[1,2,3],[([1,-1,0],0),([1,0,-1],0),([0,1,-1],0)])
        self.assertEqual(self.check(g, 0, (0,0))['certificate']['empty_reason'],'clique_larger_than_domain')

    def test_identically_zero_or_constant_on_domain(self):
        self.check(make([[3],[1,2]],[3,1],[([1,0],-3)]), 0, (0,0))
        self.check(make([[1,2],[1,2]],[0,0],[]),10,(1,1))
        self.check(make([[3],[-1,0,1]],[1,1],[([1,0],2)]),100,(3,3))
        self.check(make([[1,2]],[1],[([1],-1),([1],-2)]),10)
        self.check(make([[1,2]],[1],[([0],-1)]),10,(2,2))

    def test_disconnected_grid_factorization_ablation(self):
        # Four independent palette-conflict edges. Do not enumerate 16**8.
        n=8; forms=[]
        for i in range(0,8,2):
            a=[0]*n; a[i],a[i+1]=1,-1; forms.append((a,0))
        g=make([list(range(16)) for _ in range(n)],[1]*n,forms)
        full=solve_specialized(g,budget=100000)
        base=_solve_connected(g,budget=100000)
        self.assertEqual((full['certificate']['lower'],full['certificate']['upper']),(113,113))
        # Independent exact oracle: attainable labels per edge and Minkowski sum.
        local={i+j for i in range(16) for j in range(16) if i!=j}
        image={0}
        for _ in range(4): image={x+y for x in image for y in local}
        self.assertEqual(len(image),113)
        self.assertLess(base['certificate']['lower'],113)
        self.assertLess(full['work'],base['work'])
        self.assertTrue(verify_specialized(g,full['certificate']))
        tamper=copy.deepcopy(full['certificate'])
        entries=tamper['coefficient_witness']['components']
        entries[0]['coordinates'][1],entries[1]['coordinates'][0]=2,1
        self.assertFalse(verify_specialized(g,tamper))
        tamper=copy.deepcopy(full['certificate'])
        tamper['coefficient_witness']['components'][0]['certificate']['upper']+=1
        self.assertFalse(verify_specialized(g,tamper))

    def test_zero_component_and_constant_conflict(self):
        g=make([[0,1]]*4,[1]*4,[([1,0,0,0],0),([1,0,0,0],-1)])
        full=self.check(g)
        self.assertEqual(len(enumerate_image(g)),0)
        self.assertLessEqual(full['claim']['lower'],0)
        # A syntactically empty-support predicate belongs to the first subproblem.
        self.check(make([[0,1]]*3,[1]*3,[([0,0,0],1)]),1000,(4,4))

    def test_tamper_and_original_hypotheses(self):
        g=make([list(range(4))]*2,[1,1],[([1,-1],0)])
        c=self.check(g,expected=(5,5))['certificate']
        for key,value in [('upper',6),('lower',6),('lattice_step',True),('range',[0,4]),('partition',[[0],[1]]),('empty_reason','none')]:
            d=copy.deepcopy(c); d[key]=value
            self.assertFalse(verify_specialized(g,d))
        d=copy.deepcopy(c); d['coefficient_witness']['coefficient'] *= -1
        self.assertFalse(verify_specialized(g,d))
        d=copy.deepcopy(c); d['coefficient_witness']['alpha']=[4,1]
        self.assertFalse(verify_specialized(g,d))
        self.assertFalse(verify_specialized(dict(g, avoid=[]),c))

    def test_budget_and_shape(self):
        g=make([list(range(6))]*2,[1,1],[([1,-1],0)])
        for b in [0,1,2,4,8,20,100,1000]:
            self.check(g,b)
        self.assertEqual(self.check(g,0)['status'],'bounded')
        for g in [make([[1,1]],[1]),make([[1,False]],[1]),make([[1]],[]),make([[1]],[2],[([1,2],1)])]:
            with self.assertRaises(ValueError): solve_specialized(g)
            self.assertFalse(verify_specialized(g,{}))

    def test_random_vs_exact_fixture(self):
        rng=random.Random(3301)
        for _ in range(250):
            n=rng.randint(1,4)
            rows=[rng.sample(range(-4,6),rng.randint(1,4)) for i in range(n)]
            w=[rng.randint(-2,2) for _ in rows]
            forms=[([rng.choice([-1,0,1]) for _ in rows],rng.randint(-2,2)) for j in range(rng.randint(0,4))]
            self.check(make(rows,w,forms), budget=rng.choice([20,200,2000]))

def drc(a,b,m,r,k,u):
    return dict(kind="bipartite_common_neighborhood",left=a,right=b,edges_at_least=m,
                subset_arity=r,neighbors_at_least=k,target=u)

class UniformDRCTests(unittest.TestCase):
    def test_nontrivial_uniform_and_tampering(self):
        g=drc(32,32,900,2,4,24); result=solve_specialized(g)
        self.assertEqual(result['status'],'proved')
        c=result['certificate']
        self.assertEqual(c['lower'],24)
        self.assertTrue(verify_specialized(g,c))
        self.assertFalse(verify_specialized(dict(g,edges_at_least=899),c))
        self.assertFalse(verify_specialized(g,dict(c,lower=25)))
        for field,value in [('right_sample',0),('keep',[1,2]),('bad_sets_cap',125),('star_count_floor',1)]:
            alt=copy.deepcopy(c); alt['witness'][field]=value
            self.assertFalse(verify_specialized(g,alt))
        d=solve_specialized(dict(g,target=32));self.assertEqual(d['status'],'bounded')
        self.assertFalse(d['certificate']['proves_target'])

    def test_all_4096_graphs_against_exact_oracle(self):
        a,b=4,3
        left_sets=[[i for i in range(a) if mask>>i&1] for mask in range(1<<a)]
        pairs=[(r,k) for r in range(2,a+1) for k in range(1,b+1)]
        worst={(e,r,k):a for e in range(a*b+1) for r,k in pairs}
        for edges in range(1<<(a*b)):
            deg=[(edges>>(i*b))&((1<<b)-1) for i in range(a)]
            counts={}
            for subset in left_sets:
                neigh=(1<<b)-1
                for i in subset: neigh &= deg[i]
                counts[tuple(subset)]=neigh.bit_count()
            for r,k in pairs:
                sizes=[len(S) for S in left_sets if all(counts[T]>=k for T in combinations(S,r))]
                key=(edges.bit_count(),r,k)
                worst[key]=min(worst[key],max(sizes))
        for r,k in pairs:
            minimum=a
            for m in reversed(range(a*b+1)):
                minimum=min(minimum,worst[(m,r,k)])
                p=drc(a,b,m,r,k,a); result=solve_specialized(p)
                self.assertLessEqual(result['certificate']['lower'],minimum)
                self.assertTrue(verify_specialized(p,result['certificate']))

    def test_degenerate_counts_closed_and_open(self):
        for budget in (0,1,2,10,32,1000):
            for p in (drc(2,1,0,2,1,2),drc(60,50,1,3,50,8),drc(40,40,1500,3,4,4)):
                r=solve_specialized(p,budget=budget)
                self.assertLessEqual(r['work'],budget)
                self.assertTrue(verify_specialized(p,r['certificate']))
        c=solve_specialized(drc(3,2,6,3,2,3),budget=0)
        self.assertEqual(c['status'],'proved')
        p=drc(2,2,0,2,1,1)
        self.assertEqual(solve_specialized(p,budget=0)['status'],'proved')
        for change in ({'edges_at_least':5},{'target':False},{'neighbors_at_least':3},{'subset_arity':1}):
            with self.assertRaises(ValueError): solve_specialized(dict(p,**change))

if __name__=="__main__": unittest.main()

"""Algebraic invariants plus independent, intentionally finite regression checks."""
import copy
import itertools
import unittest
from fractions import Fraction as Q
from random import Random
from frontier.forge import invent52 as s


def apply(A,x):return tuple(sum(Q(a)*b for a,b in zip(row,x)) for row in A)
def output(M,x,y,word):
    v=tuple(map(Q,x))
    for k in word:v=apply(M[k],v)
    return sum(Q(a)*b for a,b in zip(y,v))


class OperatorInvention(unittest.TestCase):
    def test_recurrence_scope_and_term(self):
        A=[[2,1,0],[0,2,0],[0,0,"-1/2"]]
        allc=s.discover(A);x=[1,0,0];part=s.discover(A,x)
        self.assertEqual(allc['program']['order'],3)
        self.assertEqual(part['certificate']['coefficients'],['2'])
        self.assertEqual(s.term(A,x,part["certificate"],100),[str(2**100),'0','0'])
        self.assertEqual(s.term(A,None,allc["certificate"],0),[['1','0','0'],['0','1','0'],['0','0','1']])
        self.assertFalse(s.verify(A,None,part["certificate"]))
        self.assertFalse(s.verify(A,[0,1,0],part['certificate']))

    def test_exact_terms_agree_with_direct_trajectories(self):
        rng=Random(834655)
        for _ in range(20):
            A=[[rng.randrange(-2,3) for _ in range(4)] for __ in range(4)]
            x=[rng.randrange(-1,2) for _ in range(4)];v=x
            c=s.discover(A,x)['certificate']
            for i in range(13):
                self.assertEqual(list(map(Q,s.term(A,x,c,i))),list(v))
                v=apply(A,v)
        with self.assertRaises(ValueError):
            s.term([[1]],[1],s.discover([[1]],[1])['certificate'],2**32)

    def test_noncommuting_program_minimal_and_all_words(self):
        # Three varying hidden coordinates; exactly two affect any future observation.
        M={'L':[[1,1,0],[0,1,0],[0,0,2]],'R':[[1,0,0],[1,1,0],[0,0,3]]}
        x,y=[1,0,1],[1,0,0]
        r=s.discover_actions(M,x,y);self.assertEqual((r['reachable_dimension'],r['minimal_dimension']),(3,2))
        c=r['certificate'];self.assertTrue(s.verify_actions(M,x,y,c))
        for n in range(7):
            for w in itertools.product(M,repeat=n):
                self.assertEqual(Q(s.execute_word(c['program'],w)),output(M,x,y,w))
        self.assertNotEqual(s.execute_word(c['program'],['L','R']),s.execute_word(c['program'],['R','L']))
        for key in ('reachable_actions','independent_prefixes','independent_suffixes','program'):
            bad=copy.deepcopy(c)
            if key=='reachable_actions':bad[key]['L'][0][0]='99'
            elif key=='program':bad[key]['actions']['R'][0][0]='-3'
            else:bad[key]=[[],[]]
            self.assertFalse(s.verify_actions(M,x,y,bad))

    def test_zero_dimensional_and_delayed_observation(self):
        # Every word of length <3 has the same apparent value (zero); a
        # learner using finitely many such samples could infer a zero machine.
        M={'x':[[0,0,0,0],[1,0,0,0],[0,1,0,0],[0,0,1,0]]}
        for x,y,d in (([1,0,0,0],[0,0,0,1],4),([0]*4,[1]*4,0),([1]*4,[0]*4,0)):
            r=s.discover_actions(M,x,y);self.assertEqual(r['minimal_dimension'],d)
            self.assertTrue(s.verify_actions(M,x,y,r['certificate']))
            self.assertEqual(Q(s.execute_word(r['program'],['x']*3)),output(M,x,y,['x']*3))
        self.assertEqual(s.discover([[1]],[0])['program']['order'],0)

    def test_minimality_and_program_are_checked_not_trusted(self):
        A=[[0,1],[1,1]];x=[1,0];c=s.discover(A,x)['certificate']
        bad=copy.deepcopy(c);bad['coefficients'][0]='2';self.assertFalse(s.verify(A,x,bad))
        bad=copy.deepcopy(c);bad['independence_rows']=[0,0];self.assertFalse(s.verify(A,x,bad))
        bad=copy.deepcopy(c);bad['program']['body']['terms'][0]['argument']['index']=False
        self.assertFalse(s.verify(A,x,bad))
        self.assertEqual(s.discover(A,x,budget=1)['status'],'open')
        self.assertEqual(s.discover_actions({'L':A},x,x,budget=1)['status'],'open')
        self.assertEqual(s.discover([[1.0]],[1])['status'],'open')
        self.assertFalse(s.verify_actions({'L':A},x,x,{}))
        self.assertEqual(s.discover_actions({'L':[[False]]},[1],[1])['status'],'open')

    def test_minimality_resolves_changing_source_coordinates(self):
        M={'a':[[2,'1/2'],[0,3]],'b':[[1,0],[3,2]]}
        # Renaming symbols changes source; source-specific receipt is not automatically reusable.
        r=s.discover_actions(M,[1,2],[3,1])
        self.assertFalse(s.verify_actions({'a':M['b'],'b':M['a']},[1,2],[3,1],r['certificate']))
        for n in range(6):
            for w in itertools.product(M,repeat=n):
                self.assertEqual(Q(s.execute_word(r['program'],w)),output(M,[1,2],[3,1],w))

    def test_transported_program_general_or_actual_distinguishing_word(self):
        M={'a':[[1,1],[0,1]],'b':[[1,0],[1,1]]};x,y=[1,0],[0,1]
        p=s.discover_actions(M,x,y)['program']
        N={'a':[[1,1,0],[0,1,0],[0,0,2]],'b':[[1,0,0],[1,1,0],[0,0,3]]}
        u,v=[1,0,5],[0,1,0]
        yes=s.transport_program(N,u,v,p)
        self.assertEqual(yes['status'],'verified')
        self.assertTrue(s.verify_transport(N,u,v,p,yes['certificate']))
        bad=copy.deepcopy(yes['certificate']);bad['actions_on_joint_span']['a'][0][0]='9'
        self.assertFalse(s.verify_transport(N,u,v,p,bad))
        no=s.transport_program(N,u,[0,2,0],p);self.assertEqual(no['status'],'refuted')
        w=no['certificate']['word']
        self.assertNotEqual(Q(s.execute_word(p,w)),output(N,u,[0,2,0],w))
        self.assertTrue(s.verify_transport(N,u,[0,2,0],p,no['certificate']))
        self.assertFalse(s.verify_transport(N,u,[0,2,0],p,{**no['certificate'],'word':[]}))
        self.assertEqual(s.transport_program(N,u,v,p,budget=1)['status'],'open')

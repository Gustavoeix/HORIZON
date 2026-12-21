import random
import unittest
from frontier.harness import invoke

class Cut35(unittest.TestCase):
    def test_derandomization_against_independent_integer_count(self):
        r=random.Random(35)
        for n in range(2,14):
            e=[[u,v,r.randrange(30),19] for u in range(n) for v in range(u+1,n) if r.random()<.6]
            d={"weighted_cut_spec":{"vertices":n,"edges":e}}
            ans=invoke("WEIGHTED CUT",d)
            side=ans["certificate"]["side"]
            self.assertGreaterEqual(2*sum(w for u,v,w,_ in e if side[u]!=side[v]),sum(w for u,v,w,_ in e))
            self.assertEqual(invoke("VERIFY",dict(d,certificate=ans["certificate"]))["status"],"proved")
        self.assertEqual(invoke("VERIFY",dict(d,certificate={"side":[0]*n}))["status"],"rejected")
        self.assertEqual(invoke("WEIGHTED CUT",dict(d,budget=1))["status"],"open")

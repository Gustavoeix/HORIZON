"""Exhaustive directed BFS differential and signed bridge replay with real certificates."""
from collections import deque
from itertools import permutations
import unittest
from benchmarks.mra55_bridge_cost import cases
from frontier.forge.compose54 import _GoalTree
from frontier.forge.explore_routes import solve,verify


class GoalCost(unittest.TestCase):
    def test_all_reachability_queries_preserve_exact_predecessor_and_resume(self):
        pairs=list(permutations(range(3),2))
        for mask in range(64):
            for backwards in (False,True):
                graph={}
                for i,(u,v) in enumerate(pairs):
                    if mask>>i&1:
                        if backwards:u,v=v,u
                        graph.setdefault(u,[]).append((v,i,1))
                for anchor in range(3):
                    # Independent full BFS recording explicit routes, not predecessor tuples.
                    routes={anchor:[]};q=deque([anchor]);full=0
                    while q:
                        u=q.popleft()
                        for v,i,d in graph.get(u,()):
                            full+=1
                            if v not in routes:
                                routes[v]=routes[u]+[[i,d]]
                                q.append(v)
                    for order in permutations(range(3)):
                        scans=[]
                        t=_GoalTree(anchor,graph,lambda:scans.append(1))
                        for end in order+order:
                            exp=routes.get(end)
                            if backwards and exp is not None:exp=exp[::-1]
                            self.assertEqual(t.route(end,backwards),exp)
                        self.assertLessEqual(len(scans),full)

    def test_public_route_budget_abstention_and_replay(self):
        deck=dict(cases())
        for name,expected in (("single","verified"),("fan_first_64","verified"),
              ("fan_last_64","verified"),("chain_end","verified"),("isolated_target","open"),
              ("countertransport","refuted"),("forged_shortcut_then_valid","verified")):
            p=deck[name]
            r=solve(p,budget=20000)
            self.assertEqual(r["status"],expected,name)
            if expected=="open":
                self.assertIsNone(r["certificate"])
                continue
            self.assertTrue(verify(p,r["certificate"])["accepted"])
            exact=solve(p,budget=r["work"])
            short=solve(p,budget=r["work"]-1)
            self.assertEqual(exact["certificate"],r["certificate"])
            self.assertEqual(short["status"],"open")
            self.assertIsNone(short["certificate"])
        self.assertEqual(solve(deck["forged_shortcut_then_valid"],budget=1000)["rejected_hints"],1)

    def test_directed_shortest_path_stops_before_unused_siblings_and_resumes(self):
        graph={0:[(1,7,1),(2,5,1),(3,4,1)],1:[(2,1,1),(4,6,1)]}
        scans=[];tree=_GoalTree(0,graph,lambda:scans.append(1))
        self.assertEqual(tree.route(1),[[7,1]]);self.assertEqual(len(scans),1)
        self.assertEqual(tree.route(4),[[7,1],[6,1]]);self.assertEqual(len(scans),5)
        self.assertEqual(tree.route(2),[[5,1]]);self.assertEqual(len(scans),5)
        self.assertIsNone(tree.route(20));self.assertEqual(len(scans),5)

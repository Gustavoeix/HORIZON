"""Induction, bidirectional graph stitching and untrusted cut controls."""
import copy
import json
import unittest

from logos.morphe import read
from logos.search import check, explore
from logos.search_policy import KEY, examples, observe
from logos.search_routes import induction_goals


class DiscoverySearch(unittest.TestCase):
    def test_bidirectional_resume_and_replay(self):
        d = dict(objects={f"p{i}": "Bool" for i in range(8)},
                 context=["p0"] + [["implies",f"p{i}",f"p{i+1}"] for i in range(7)],
                 goal="p7", algorithm="bidirectional")
        s = read(d)
        first = explore(s,d,2)
        self.assertIn("cursor",first)
        r = explore(s,d,100,json.loads(json.dumps(first["cursor"])))
        self.assertTrue(check(s,r))
        self.assertEqual(len(r["path"]),8)
        self.assertFalse(check(s,dict(r,path=r["path"][:-1])))

    def test_induction_has_scoped_step_and_checked_both_components(self):
        d = dict(signature={"P":["N","Bool"]}, objects={"inductive_index":"N"},
                 goal=["forall","n","N",["P","n"]],
                 context=[["P",["nat",0]],
                          ["forall","k","N",["implies",["P","k"],["P",["add","k",["nat",1]]]]]],
                 algorithm="hierarchical")
        s = read(d)
        first=explore(s,d,1)
        self.assertIn("cursor", first)
        r=explore(s,d,100,json.loads(json.dumps(first["cursor"])))
        self.assertTrue(check(s,r))
        a,b=induction_goals(s)
        self.assertEqual(a.G[0],("P",("nat",0)))
        self.assertNotEqual(b.gamma[-1],("P","inductive_index"))
        self.assertFalse(check(s,dict(r,induction=r["induction"][:1])))
        other=read(dict(d,context=d["context"][:1]))
        self.assertFalse(check(other,r))
        self.assertNotIn("induction", explore(other,d,100))

    def test_proposal_is_a_cut_not_assumption(self):
        d=dict(objects=dict(p="Bool",q="Bool",r="Bool"), goal="r",
               context=["p","q",["implies",["and","p","q"],["not","p"]]], algorithm="astar")
        s=read(d)
        self.assertFalse(check(s,explore(s,d,100)))
        automatic=explore(s,dict(d,search_abduction=True),100)
        self.assertTrue(check(s,automatic))
        r=explore(s,dict(d,search_lemmas=[["and","p","q"]]),100)
        self.assertTrue(check(s,r))
        self.assertIn("cut",[a[0] for a,_ in r["path"] if isinstance(a,list)])
        bad=copy.deepcopy(json.loads(json.dumps(r)))
        next(a for a,_ in bad["path"] if isinstance(a,list) and a[0]=="cut")[1]="undeclared"
        self.assertFalse(check(s,bad))
        wrong=read(dict(d,context=["p"]))
        self.assertFalse(check(wrong,explore(wrong,dict(d,search_lemmas=["q"]),100)))

    def test_adaptive_mcts_round_trips(self):
        d=dict(objects={"p":"Bool","q":"Bool"},context=["q"],goal=["or","p","q"],
               algorithm="mcts")
        s=read(d)
        a=explore(s,dict(d,mcts_policy="uniform"),20)
        b=explore(s,d,20)
        self.assertTrue(check(s,a))
        self.assertTrue(check(s,b))
        self.assertLess(b["spent"],a["spent"])
        self.assertTrue(check(s,explore(s,d,20,explore(s,d,1)["cursor"])))

    def test_edge_model_replays_identically_and_ignores_unverified(self):
        d=dict(objects={"p":"Bool","q":"Bool"},context=["p",["implies","p","q"]],goal="q")
        s=read(d); r=explore(s,d,40)
        self.assertTrue(check(s,r))
        rows=examples(s,r); self.assertTrue(rows)
        self.assertFalse(examples(s,dict(r,path=r["path"][:-1])))
        a,b={},{}
        e=dict(status="proved",validity="E4",reward=1,search_policy_examples=rows)
        observe(a,dict(e,status="open")); self.assertEqual(a,{})
        for m in (a,b):
            observe(m,e)
            self.assertIn(KEY,m)
        self.assertEqual(a,b)
        guided=explore(s,dict(d,_search_policy=a[KEY]),40)
        self.assertTrue(guided["neural_guidance"])
        self.assertTrue(check(s,guided))

"""Independent positive, negative, holdout and adversarial controls on finite terms."""
import copy
import itertools
import unittest

from frontier.forge import operator56 as m


def binary(labels, joint, dual, goal, names=("join","turn"), sort="S"):
    idx=range(len(labels))
    return {"kind":m.KIND,"sorts":{sort:labels},"operations":{
        names[0]:{"inputs":[sort,sort],"output":sort,"table":[labels[joint(i,j)] for i in idx for j in idx]},
        names[1]:{"inputs":[sort],"output":sort,"table":[labels[dual(i)] for i in idx]}},
        "inputs":[sort,sort],"output":sort,"target":[labels[goal(i,j)] for i in idx for j in idx]}


def chain():
    return binary(["basement","entry","roof"],max,lambda i:2-i,min)


def missing():
    return {"kind":m.KIND,"sorts":{"A":["l","r"]},"operations":{
        "flat":{"inputs":["A"],"output":"A","table":["l","l"]}},
        "inputs":["A"],"output":"A","target":["r","l"]}


class OperatorTests(unittest.TestCase):
    def test_unknown_primitives_compose_and_rebind_new_mathematics(self):
        s=chain()
        r=m.discover(s)
        self.assertEqual(r["status"],"verified")
        p=r["certificate"]["program"]
        self.assertGreaterEqual(len(p["nodes"]),4)
        self.assertTrue(m.verify(s,r["certificate"])["accepted"])
        self.assertEqual(r["work"],r["replay_work"]+r["search_work"])
        # This is not an isomorphic relabeling: the target is a 4-element
        # partially ordered powerset with incomparable elements, not a chain.
        t=binary(["empty","red","blue","both"],lambda i,j:i|j,lambda i:3-i,lambda i,j:i&j,
                 ("combine","outside"),"ColorSet")
        out=m.apply_operator(t,p,{"join":"combine","turn":"outside"})
        self.assertTrue(out["accepted"])
        self.assertEqual(out["work"],16*len(p["nodes"]))
        self.assertFalse(m.verify(t,r["certificate"])["accepted"])
        # Turn the complement into the identity: the same macro no longer realizes intersection.
        t["operations"]["outside"]["table"]=list(t["sorts"]["ColorSet"])
        broken=m.apply_operator(t,p,{"join":"combine","turn":"outside"})
        self.assertFalse(broken["accepted"])
        self.assertNotEqual(broken["counterexample"]["actual"],broken["counterexample"]["expected"])

    def test_investigation_extends_then_eliminates_its_own_primitive(self):
        original=chain()
        s=original["sorts"]["S"]
        goal=dict(original,target=[s[min(2-i,j)] for i in range(3) for j in range(3)])
        cert=m.discover(original)["certificate"]
        r=m.macro_search(original,cert,"MEET",goal)
        self.assertEqual(r["status"],"verified")
        self.assertEqual(r["macro_calls"],1)
        self.assertTrue(any(n.get("op")=="MEET" for n in r["macro_program"]["nodes"]))
        self.assertFalse(any(n.get("op")=="MEET" for n in r["certificate"]["program"]["nodes"]))
        self.assertTrue(m.verify(goal,r["certificate"])["accepted"])
        self.assertEqual(m.macro_search(original,cert,"join",goal)["status"],"open")
        tampered=dict(cert,program={"nodes":[{"var":0}],"root":0})
        self.assertEqual(m.macro_search(original,tampered,"MEET",goal)["status"],"open")
        self.assertLessEqual(m.macro_search(original,cert,"MEET",goal,20)["work"],20)

    def test_negative_replayed_under_arbitrary_term_depth(self):
        p=missing()
        r=m.discover(p)
        self.assertEqual(r["status"],"refuted")
        self.assertTrue(m.verify(p,r["certificate"])["accepted"])
        c=copy.deepcopy(r["certificate"])
        vals=c["closed"]["A"]
        vals.remove([0,0])
        self.assertFalse(m.verify(p,c)["accepted"]) # not closed under flat
        c=copy.deepcopy(r["certificate"])
        c["closed"]["A"].remove([0,1])
        self.assertFalse(m.verify(p,c)["accepted"]) # missing projection
        c=copy.deepcopy(r["certificate"])
        c["closed"]["A"].append([1,0])
        self.assertFalse(m.verify(p,c)["accepted"])

    def test_cap_is_open_and_budget_applies_to_replay(self):
        p=missing()
        s=m.discover(p)
        for n in (0,1,s["work"]-1):
            r=m.discover(p,n)
            self.assertEqual(r["status"],"open")
            self.assertLessEqual(r["work"],n)
        self.assertEqual(m.discover(p,s["work"])["status"],"refuted")

    def test_wrong_sort_same_labels_wrong_order_bad_ast(self):
        p={"kind":m.KIND,"sorts":{"Box":["a","b"],"Flag":["a","b"]},"operations":{
            "lift":{"inputs":["Flag"],"output":"Box","table":["b","a"]}},
           "inputs":["Flag"],"output":"Box","target":["b","a"]}
        c=m.discover(p)["certificate"]
        self.assertTrue(m.verify(p,c)["accepted"])
        for program in (
             {"nodes":[{"var":0}],"root":0},
             {"nodes":[{"var":0},{"op":"lift","args":[1]}],"root":1},
             {"nodes":[{"var":True},{"op":"lift","args":[0]}],"root":1},
             {"nodes":[{"var":0},{"var":0},{"op":"lift","args":[0]}],"root":2}):
            self.assertFalse(m.verify(p,dict(c,program=program))["accepted"])
        q=copy.deepcopy(p)
        q["operations"]["lift"]["table"]=["a","b"]
        self.assertFalse(m.verify(q,c)["accepted"])
        self.assertFalse(m.apply_operator(q,c["program"])["accepted"])

    def test_empty_input_and_empty_grammar(self):
        p={"kind":m.KIND,"sorts":{"Weight":["light","heavy"]},"operations":{},
           "inputs":[],"output":"Weight","target":["light"]}
        self.assertEqual(m.discover(p)["status"],"refuted")
        p["operations"]={"base":{"inputs":[],"output":"Weight","table":["heavy"]},
                         "flip":{"inputs":["Weight"],"output":"Weight","table":["heavy","light"]}}
        self.assertEqual(m.discover(p)["status"],"verified")

    def test_all_unary_three_element_algebras_all_goals(self):
        # Independent oracle: a unary term is the variable followed by a power
        # of the single map. No term-DAG solver or verifier in the reference.
        els="abc"
        maps=list(itertools.product(range(3),repeat=3))
        for primitive in maps:
            reachable=set()
            f=tuple(range(3))
            while f not in reachable:
                reachable.add(f)
                f=tuple(primitive[a] for a in f)
            p={"kind":m.KIND,"sorts":{"S":list(els)},"operations":{"step":{
                "inputs":["S"],"output":"S","table":[els[i] for i in primitive]}},
                "inputs":["S"],"output":"S","target":[]}
            for g in maps:
                p["target"]=[els[i] for i in g]
                r=m.discover(p)
                self.assertEqual(r["status"],"verified" if g in reachable else "refuted")
                self.assertTrue(m.verify(p,r["certificate"])["accepted"])

    def test_binary_tournament_against_independent_truth_vector_closure(self):
        # Independent set-at-a-time enumerator including noncommutative tables.
        # Each axis has two colors. Convert the whole function to a tuple of colors.
        targets=list(itertools.product("ab",repeat=4))
        pairs=list(itertools.product("ab",repeat=2))
        for primitive in targets:
            op=dict(zip(pairs,primitive))
            closed={tuple(x for x,y in pairs),tuple(y for x,y in pairs)}
            while True:
                expanded=closed|{tuple(op[x,y] for x,y in zip(a,b)) for a in closed for b in closed}
                if expanded==closed:
                    break
                closed=expanded
            p={"kind":m.KIND,"sorts":{"S":["a","b"]},"operations":{"combine":{
                "inputs":["S","S"],"output":"S","table":list(primitive)}},
               "inputs":["S","S"],"output":"S","target":[]}
            for target in targets:
                p["target"]=list(target)
                r=m.discover(p)
                self.assertEqual(r["status"],"verified" if target in closed else "refuted")

    def test_invalid_input_does_not_certify(self):
        p=missing()
        for k,v in (("target",["r"]),("target",[1,0]),("inputs",["unknown"]),
                    ("sorts",{"A":["a","a"]}),("extra",[])):
            self.assertEqual(m.discover(dict(p,**{k:v}))["status"],"open")
        q=copy.deepcopy(p)
        q["operations"]["flat"]["table"]=["r"]
        self.assertEqual(m.discover(q)["status"],"open")


if __name__=="__main__":
    unittest.main()

"""Independent finite controls supplement (but cannot replace) the context proof."""
import copy
from itertools import combinations, product
import unittest
from frontier.forge import evolve51 as ev
from frontier.forge import creative


def packet(alphabet, pairs):
    return {"objects":{"W":{"type":"finite_alphabet","symbols":list(alphabet)}},
            "relations":[{"on":"W","type":"substring_rewrite_rules",
                          "pairs":[{"lhs":list(a),"rhs":list(b)} for a,b in pairs]}],
            "target":{"type":"termination","on":"W"}}


def hist(w, word):
    return sum(tuple(word[i] for i in pos)==tuple(w) for pos in combinations(range(len(word)),len(w)))


def words(a,n):
    return [''.join(t) for i in range(n+1) for t in product(a,repeat=i)]


class EvolvedContextTests(unittest.TestCase):
    def test_order_and_recombination_are_necessary_for_control(self):
        p=packet("abc",[("ba","ab"),("cb","bc")])
        r=ev.discover(p,64)
        self.assertTrue(r["verified"])
        self.assertEqual(r["program"]["op"],"sum")
        self.assertGreaterEqual(r["archive"]["crossovers"],1)
        self.assertGreaterEqual(r["archive"]["mutations"],2)
        self.assertFalse(creative.discover(p)["verified"])
        for cut in ("order","recombine"):
            self.assertFalse(ev.discover(p,64,ablate=[cut])["verified"])
        for rule in p["relations"][0]["pairs"]:
            for x,y in product(words("abc",2),repeat=2):
                a=x+''.join(rule["lhs"])+y;b=x+''.join(rule["rhs"])+y
                expected=lambda z:hist("ba",z)+hist("cb",z)
                self.assertGreater(expected(a),expected(b))
                for z in [a,b]:
                    self.assertEqual(expected(z),ev.value(r["program"],list(z),list("abc")))

    def test_zero_drift_prefix_can_spawn_decisive_concept(self):
        p=packet("ab",[("abba","baab")]); r=ev.discover(p,80)
        self.assertTrue(r["verified"])
        self.assertEqual(r["archive"]["events"][-1]["longest"],3)
        for w in words("ab",2):
            self.assertEqual(hist(w,"abba"),hist(w,"baab"))
        # Direct enumeration, independent of dynamic programming.
        for x,y in product(words("ab",3),repeat=2):
            a=x+"abba"+y;b=x+"baab"+y
            self.assertEqual(hist("aba",a)-hist("aba",b),2)
        self.assertEqual(ev.discover(p,80), r)

    def test_recombination_invents_weighted_auxiliary_quantity(self):
        rules=[("bca","cba"),("cba","abc"),("cac","cca")]
        p=packet("abc",rules); r=ev.discover(p,64)
        self.assertTrue(r["verified"])
        self.assertIn("scale",str(r["program"]))
        self.assertFalse(ev.discover(p,64,ablate=["recombine"])["verified"])
        for l,h in rules:
            for u,v in product(words("abc",2),repeat=2):
                a=u+l+v;b=u+h+v
                phi=lambda t:6*hist('ba',t)+4*hist('ac',t)+hist('bc',t)
                self.assertGreater(phi(a),phi(b))
                self.assertEqual(phi(a),ev.value(r["program"],list(a),list("abc")))

    def test_locally_decreasing_can_increase_in_context(self):
        p=packet("ab",[("ab","baa")]); f={"op":"occurrences","pattern":{"op":"then",
            "left":{"op":"letter","symbol":"a"},"right":{"op":"letter","symbol":"b"}}}
        self.assertGreater(hist("ab","ab"),hist("ab","baa"))
        self.assertLess(hist("ab","abbb"),hist("ab","baabb"))
        self.assertFalse(ev.run_program(p,f)["verified"])

    def test_reversed_rule_tampering_and_fabricated_program(self):
        p=packet("ab",[("ba","ab")]); z=ev.discover(p,64); c=z["certificate"]
        self.assertTrue(ev.verify(p,c))
        pp=copy.deepcopy(p)
        pp['relations'][0]['pairs'].append(dict(lhs=list("ab"),rhs=list("ba")))
        self.assertFalse(ev.verify(pp,c))
        self.assertFalse(ev.discover(pp,80)["verified"])
        for ast in [{"op":"sum","left":None,"right":None},{"op":"exec","text":"ignored"},
                    {"op":"scale","coefficient":True,"value":c["program"]},
                    {"op":"scale","coefficient":0,"value":c["program"]},
                    {"op":"letter","symbol":"a"}]:
            self.assertFalse(ev.verify(p,dict(kind=ev.TAG,program=ast)))
        pp=copy.deepcopy(p);pp['relations'].append({'on':'W','type':'mystery'})
        self.assertFalse(ev.verify(pp,c))
        pp=copy.deepcopy(p);pp["target"]["arbitrary_context"]=False
        self.assertFalse(ev.verify(pp,c))

    def test_budget_and_witness_replay(self):
        p=packet("ab",[("abba","baab")])
        for b in range(1,11):
            r=ev.discover(p,b)
            self.assertLessEqual(r["work_used"],b)
            for wi in r["archive"]["counterexamples"]:
                h=wi["rule"]; q=p["relations"][0]["pairs"][h]
                lhs=wi["left_context"]+q["lhs"]+wi["right_context"]
                rhs=wi["left_context"]+q["rhs"]+wi["right_context"]
                d=ev.value(wi["program"],lhs,list("ab"))-ev.value(wi["program"],rhs,list("ab"))
                self.assertEqual(d,wi["drop"]);self.assertLessEqual(d,0)
        for bad in (True,-1,8193,"4"):
            self.assertFalse(ev.discover(p,bad)["verified"])
        self.assertEqual(ev.discover(p,0)["work_used"],0)

    def test_replay_uses_no_search_or_scoring_oracle(self):
        from unittest.mock import patch
        p=packet("ab",[("abba","baab")]); c=ev.discover(p)["certificate"]
        with patch.object(ev,"discover",side_effect=AssertionError),patch.object(ev,"_occ",side_effect=AssertionError):
            self.assertTrue(ev.verify(p,c))

    def test_published_hofbauer_waldmann_stress_case(self):
        p=packet("abc",[("aa","bc"),("bb","ac"),("cc","ab")])
        r=ev.discover(p,256)
        # Better proofs in future versions are welcome. An exhausted search
        # must never mislabel the published system as nonterminating.
        self.assertLessEqual(r["work_used"],256)
        if r["verified"]: self.assertTrue(ev.verify(p,r["certificate"]))
        else: self.assertEqual(r["status"],"open")

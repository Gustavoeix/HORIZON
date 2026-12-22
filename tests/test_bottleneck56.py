"""Independent truth-table oracles and certificate mutation controls."""
import copy
from itertools import combinations
import unittest
from frontier.forge import bottleneck56 as b


def rule(i,ps,g):
    return dict(id=i,premises=ps,conclusion=g)


def pkt(hs=None,rs=None,goal="T",gaps=None):
    return dict(kind=b.KIND,hypotheses=hs or [],rules=rs or [],goal=goal,gaps=gaps or [])


def subs(xs):
    return [frozenset(c) for k in range(len(xs)+1) for c in combinations(xs,k)]


def oracle(p):
    """Enumerate ALL propositional interpretations, not closure or proof search."""
    atoms=set(p["gaps"]) | set(p["hypotheses"]) | {p["goal"]}
    for r in p["rules"]:
        atoms |= set(r["premises"]) | {r["conclusion"]}
    models=[s for s in subs(atoms) if set(p["hypotheses"])<=s and
            all(not set(r["premises"])<=s or r["conclusion"] in s for r in p["rules"])]
    gaps=frozenset(p["gaps"])
    repairs=[s for s in subs(gaps) if all(not s<=m or p["goal"] in m for m in models)]
    cuts=[s for s in subs(gaps) if gaps-s not in repairs]
    minimal=lambda ss:{s for s in ss if not any(t<s for t in ss)}
    return minimal(repairs),minimal(cuts)


class GapBoundary(unittest.TestCase):
    def setUp(self):
        self.p=pkt(["base"],[rule("L",["base","a","key"],"X"),rule("R",["b","key"],"X"),
                             rule("end",["X"],"T")],gaps=["b","key","a","irrelevant"])

    def test_complete_portfolio(self):
        got=b.analyze(self.p)
        self.assertEqual(got["status"],"verified")
        rep=got["diagnosis"]
        self.assertEqual(rep["state"],"repairable")
        self.assertEqual(rep["mandatory"],["key"])
        self.assertEqual(rep["optional"],["a","b"])
        self.assertEqual(rep["irrelevant"],["irrelevant"])
        self.assertEqual(rep["repairs"],[["a","key"],["b","key"]])
        self.assertEqual(rep["cuts"],[["key"],["a","b"]])
        self.assertEqual(rep,b.verify(self.p,got["certificate"])["diagnosis"])

    def test_dual_certificate_mutations(self):
        c=b.discover(self.p)["certificate"]
        def bad(mut):
            d=copy.deepcopy(c)
            mut(d)
            self.assertFalse(b.verify(self.p,d)["accepted"])
        bad(lambda d: d["repairs"].pop())
        bad(lambda d: d["cuts"].pop())
        bad(lambda d: d["cuts"][0]["model"].remove("irrelevant"))
        bad(lambda d: d["cuts"][0]["model"].append("T"))
        bad(lambda d: d["repairs"][0]["steps"].reverse())
        bad(lambda d: d["repairs"][0]["gaps"].remove("key"))
        bad(lambda d: d["repairs"].append(copy.deepcopy(d["repairs"][0])))
        # The same conclusion cannot be reused after changing original rules.
        changed=copy.deepcopy(self.p)
        changed["rules"][1]["premises"]=["b"]
        self.assertFalse(b.verify(changed,c)["accepted"])
        self.assertEqual(b.analyze(changed)["diagnosis"]["mandatory"],[])

    def test_unreachable_already_satisfied_and_cycles(self):
        p=pkt(rs=[rule("forward",["X"],"T"),rule("back",["T"],"X")],gaps=["unused"])
        d=b.discover(p)["diagnosis"]
        self.assertEqual((d["state"],d["repairs"],d["cuts"],d["mandatory"]),
                         ("unreachable_even_with_all_gaps",[],[[]],[]))
        p["rules"].append(rule("unit",[],"X"))
        d=b.discover(p)["diagnosis"]
        self.assertEqual((d["state"],d["repairs"],d["cuts"]),("already_entailed",[[]],[]))
        self.assertEqual(b.discover(pkt(["T"]))["diagnosis"]["repairs"],[[]])

    def test_gap_derivable_without_assumption(self):
        p=pkt(rs=[rule("unlock",["Y"],"X"),rule("goal",["X"],"T")],gaps=["Y","X"])
        d=b.analyze(p)["diagnosis"]
        self.assertEqual(d["repairs"],[["X"],["Y"]])
        self.assertEqual(d["cuts"],[["X","Y"]])
        self.assertFalse(d["mandatory"])

    def test_exhaustive_independent_boolean_models(self):
        family=[rule("1",["A","B"],"T"),rule("2",["C"],"B"),rule("3",["T"],"A"),
                rule("4",["A","C"],"T"),rule("5",[],"C"),rule("6",["B"],"C")]
        for mask in range(1 << len(family)):
            for hs in ([],["A"],["B"]):
                p=pkt(hs,[r for i,r in enumerate(family) if mask & (1 << i)],
                      gaps=sorted(set(["A","B","C"])-set(hs)))
                ref_r,ref_c=oracle(p)
                got=b.analyze(p)["diagnosis"]
                with self.subTest(mask=mask,h=hs):
                    self.assertEqual(set(map(frozenset,got["repairs"])),ref_r)
                    self.assertEqual(set(map(frozenset,got["cuts"])),ref_c)

    def test_exhaustion_and_bounds(self):
        ref=b.discover(self.p)
        for lim in (0,1,ref["work"]-1):
            v=b.discover(self.p,budget=lim)
            self.assertEqual(v["status"],"open")
            self.assertIsNone(v["certificate"])
            self.assertLessEqual(v["work"],lim)
        self.assertTrue(b.discover(self.p,budget=ref["work"])["certificate"])
        for p in (pkt(["A"],gaps=["A"]),pkt(gaps=["a"]*2),pkt(gaps=list("abcdefghijk")),
                  pkt(rs=[rule("1",["a"],"T"),rule("1",[],"T")]),pkt(rs=[dict(cost=1)])):
            with self.assertRaises(ValueError):
                b.analyze(p)
            self.assertFalse(b.verify(p,None)["accepted"])
        with self.assertRaises(ValueError):
            b.analyze(self.p,budget=True)

    def test_stale_hints_not_admissible(self):
        self.p["asserted_candidate"]={"status":"verified","claim":"key"}
        with self.assertRaises(ValueError):
            b.discover(self.p)

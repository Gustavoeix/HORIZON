"""End-to-end soundness controls for mixed deduction and scoped search."""

import json
import unittest

from logos.morphe import read
from logos.search import check, explore


class MixedSearch(unittest.TestCase):
    def _run(self,d,limit=400):
        s=read(d)
        return s, explore(s,dict(d,algorithm="mixed"),limit)

    def test_induction_below_conjunction_and_implication(self):
        d=dict(objects={"q":"Bool"},signature={"P":["N","Bool"]},
               context=["q",["implies","q",["P",["nat",0]]],
                        ["forall","k","N",["implies",["and","q",["P","k"]],
                         ["P",["add","k",["nat",1]]]]]],
               goal=["and","q",["implies","q",["forall","n","N",["P","n"]]]])
        s,r=self._run(d)
        self.assertTrue(check(s,r),r.get("reason"))
        self.assertIn("induction",[action[0] for _,action in r["mixed"]])
        self.assertFalse(check(s,dict(r,mixed=r["mixed"][:-1])))
        self.assertFalse(check(s,self._run(dict(d,ablate=["mixed_induction"]))[1]))

    def test_quantified_witness_is_scoped(self):
        sig={p:["Point","Bool"] for p in ["P","Q"]}
        d=dict(signature=sig, context=[["exists","i","Point",["P","i"]],
             ["forall","j","Point",["implies",["P","j"],["Q","j"]]]],
             goal=["exists","x","Point",["Q","x"]])
        s,r=self._run(d)
        self.assertTrue(check(s,json.loads(json.dumps(r))))
        self.assertIn("exists_elim",[action[0] for _,action in r["mixed"]])
        s_bad,r_bad=self._run(dict(d,goal=["and",d["goal"],["forall","x","Point",["P","x"]]]))
        self.assertFalse(check(s_bad,r_bad))
        self.assertFalse(check(s_bad,r))

    def test_bridge_checks_conditions_and_usefulness(self):
        requirement=["and","p","q"]
        lemma=["and","a","s"]
        c=["p","q","s",["implies",requirement,"a"],["implies",lemma,["not","p"]]]
        p=dict(target="r",lemma=lemma,conditions=[requirement])
        d=dict(objects={v:"Bool" for v in "pqasru"},context=c,goal="r")
        s,r=self._run(dict(d,search_bridges=[p]))
        self.assertTrue(check(s,r))
        self.assertIn("bridge",[action[0] for _,action in r["mixed"]])
        self.assertFalse(check(s,self._run(d)[1]))
        self.assertFalse(check(s,self._run(dict(d,search_bridges=[dict(p,conditions=["u"])]))[1]))
        forged=json.loads(json.dumps(r))
        label=next(a for _,a in forged["mixed"] if a[0]=="bridge")
        label[2]=[]
        self.assertFalse(check(s,forged))

    def test_bridge_and_induction_compose_in_one_proof(self):
        n=["forall","n","N",["P","n"]]
        lemma=["and","p",n]
        c=["p",["P",["nat",0]],
           ["forall","k","N",["implies",["P","k"],["P",["add","k",["nat",1]]]]],
           ["implies",lemma,["not","p"]]]
        d=dict(signature={"P":["N","Bool"]},objects=dict(p="Bool",r="Bool"),context=c,goal="r",
               search_bridges=[dict(target="r",lemma=lemma,conditions=["p"])])
        s,r=self._run(d)
        self.assertTrue(check(s,r), r.get("reason"))
        labels=[a[0] for _,a in r["mixed"]]
        self.assertIn("induction",labels)
        self.assertIn("bridge",labels)
        self.assertFalse(check(s,self._run(dict(d,ablate=["mixed_induction"]))[1]))
        from logos.search_policy import examples
        self.assertTrue(examples(s,r))
        self.assertFalse(examples(s,dict(r,mixed=r["mixed"][:-1])))

    def test_abductive_cut_is_reproved(self):
        d=dict(objects=dict(p="Bool",q="Bool",r="Bool"),goal="r",
               context=["p","q",["implies",["and","p","q"],["not","p"]]])
        s,r=self._run(dict(d,search_abduction=True))
        self.assertTrue(check(s,r))
        self.assertTrue(any(a[0]=="step" and isinstance(a[1],list) and a[1][0]=="cut"
                            for _,a in r["mixed"]))
        self.assertFalse(check(s,self._run(d)[1]))

    def test_budget_resume_and_optional_horn_macro(self):
        d=dict(objects={f"p{i}":"Bool" for i in range(7)},context=["p0"]+
               [["implies",f"p{i}",f"p{i+1}"] for i in range(6)],goal="p6",
               algorithm="mixed",mixed_horn=True)
        s,r=self._run(d,1)
        self.assertIn("cursor",r)
        final=explore(s,d,100,json.loads(json.dumps(r["cursor"])))
        self.assertTrue(check(s,final))
        self.assertIn("horn",[action[0] for _,action in final["mixed"]])
        self.assertGreater(final["horn_work"],0)
        with self.assertRaisesRegex(ValueError,"cursor"):
            explore(s,dict(d,mixed_horn=False),100,r["cursor"])

    def test_ordinary_universal_intro_is_not_induction(self):
        d=dict(signature={"P":["Point","Bool"]},
               goal=["forall","x","Point",["implies",["P","x"],["P","x"]]])
        s,r=self._run(d)
        self.assertTrue(check(s,r))
        self.assertIn("forall_intro",[action[0] for _,action in r["mixed"]])
        self.assertNotIn("induction",[action[0] for _,action in r["mixed"]])

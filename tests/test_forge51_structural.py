"""Independent public-contract checks for typed composition and theorem polarity."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from frontier.forge.engine import research,verify
from frontier.forge.ir import digest
from frontier.forge.structural import capability_catalog


def sets():
    return {"objects":{x:{"type":"finite_set"} for x in "ABCD"},
            "assumptions":[{"type":"subset","on":"D","other":"C"}],
            "relations":[{"type":"subset","on":"A","other":"B"},{"type":"disjoint","on":"B","other":"C"}],
            "target":{"type":"disjoint","on":"A","other":"D"}}


def poly(bound):
    return {"objects":{"p":{"type":"polynomial","variables":["x"],"terms":[{"powers":[2],"coefficient":1}]}},
            "relations":[{"type":"rational_box","on":"p","bounds":[[-1,1]]}],
            "target":{"type":"lower_bound","on":"p","value":bound}}


def cross():
    return json.loads((Path(__file__).resolve().parents[1]/"examples"/"forge51-cross-domain-scalar.json").read_text())["forge"]


class TestForgeStructural(unittest.TestCase):
    def test_multihop_rules_and_premise_scope(self):
        p=sets(); r=research(p); c=r["certificate"]
        self.assertEqual(r["status"],"verified")
        self.assertTrue(verify(p,c)["accepted"])
        self.assertGreater(len(c["witness"]["steps"]),3)
        for source in ("relations","assumptions"):
            changed=deepcopy(p);changed[source].pop()
            self.assertEqual(research(changed)["status"],"open")
            tampered=dict(c,problem_key=digest(changed))
            self.assertFalse(verify(changed,tampered)["accepted"])
        tampered=deepcopy(c);tampered["witness"]["steps"][-1][-1]=[-1,-1]
        self.assertFalse(verify(p,tampered)["accepted"])

    def test_source_enumeration_confirms_rules_on_three_sets(self):
        # Every atomic truth over finite sets is pointwise. Exhaust all membership
        # types on three named sets; a sound derived sequent must hold on every
        # point type satisfying all premises. Nonempty not used by this oracle.
        from itertools import product
        from frontier.forge.structural import _RULES
        def truth(atom,env):
            op,*names=atom; vs=[env[n] for n in names]
            return {"subset":lambda: not vs[0] or vs[1],"disjoint":lambda:not all(vs),
                    "equal_sets":lambda:vs[0]==vs[1],"empty":lambda:not vs[0]}[op]()
        for name,(body,head) in _RULES.items():
            if any(x[0]=="nonempty" for x in (*body,head)):continue
            for vs in product((False,True),repeat=3):
                env=dict(zip("abc",vs))
                if all(truth(x,env) for x in body):self.assertTrue(truth(head,env),name)

    def test_incomplete_type_and_goal(self):
        p=poly(0); p["relations"]=[]
        r=research(p)
        self.assertEqual(r["status"],"open"); self.assertIn("rational_box",r["reason"])
        p=poly(0);p["relations"]*=2
        self.assertIn("ambiguous",research(p)["reason"])
        p=poly(0);p["target"]["type"]="all_multivariate_inequalities"
        self.assertIn("all_multivariate_inequalities",research(p)["reason"])
        p=sets();p["target"]["other"]="undefined"
        self.assertIn("finite_set",research(p)["reason"])

    def test_bound_and_ablations(self):
        p=sets()
        for n in range(12):
            r=research(p,budget=n);self.assertLessEqual(r["work"],n)
        for flag in ("structural","lemma","theory"):
            self.assertEqual(research(p,ablate=[flag])["status"],"open")
        direct=deepcopy(p);direct["target"]=direct["relations"][0]
        self.assertEqual(research(direct,ablate=["lemma","theory"])["status"],"verified")
        rows=capability_catalog(); self.assertTrue(any(x["id"]=="sets.inclusion_antisym" for x in rows))
        self.assertTrue(all(x["required_hypotheses"] and x["verification_obligation"] for x in rows))

    def test_false_leaf_cannot_fill_conjunct(self):
        p=poly(1); c=research(p)["certificate"];self.assertTrue(verify(p,c)["accepted"])
        self.assertEqual(verify(p,c)["polarity"],"refutation")
        self.assertFalse(verify(p,dict(c,kind="capability_derivation"))["accepted"])
        conj=dict(p,target={"type":"all_of","targets":[p["target"]]})
        out=research(conj);self.assertEqual(out["status"],"refuted");self.assertTrue(verify(conj,out["certificate"])["accepted"])
        bad={"kind":"structural_conjunction","problem_key":digest(conj),"children":{digest(p["target"]):c}}
        self.assertFalse(verify(conj,bad)["accepted"])
        old={"kind":"all_of","goals":[p]};oldc={"kind":"conjunction","children":{digest(p):c}}
        self.assertFalse(verify(old,oldc)["accepted"])

    def test_local_refutation_requires_ambient_model(self):
        p=poly(1)
        # The polynomial has a violating point but these additional premises
        # about another unrelated structure are inconsistent.
        p["objects"]["S"]={"type":"finite_set"}
        p["assumptions"]=[{"type":"empty","on":"S"},{"type":"nonempty","on":"S"}]
        r=research(p)
        self.assertEqual(r["status"],"open")
        c=research(poly(1))["certificate"];c["problem_key"]=digest(p)
        self.assertFalse(verify(p,c)["accepted"])
        q=cross();q["relations"][0]["arcs"][0][-1]=2
        q["objects"]["S"]={"type":"finite_set"}
        self.assertNotEqual(research(q)["status"],"refuted")

    def test_shared_goals_and_legacy_mixed_conjunction(self):
        s=sets();q=dict(s,target={"type":"all_of","targets":[s['target'],s['target']]})
        r=research(q);self.assertEqual(r["counts"]["goals"],2);self.assertTrue(verify(q,r["certificate"])["accepted"])
        mixed={"kind":"all_of","goals":[s,{"kind":"mir_entailment","objects":{"a":"Bool"},"context":["a"],"goal":"a"}]}
        r=research(mixed);self.assertEqual(r["status"],"verified");self.assertTrue(verify(mixed,r["certificate"])["accepted"])

    def test_dependency_sensitive_scalar_composition(self):
        p=cross();r=research(p);c=r["certificate"]
        self.assertEqual(r["result"],{"left":"1/3","right":"1/3","relation":"==","holds":True})
        self.assertEqual(r["counts"]["goals"],3);self.assertTrue(verify(p,c)["accepted"])
        changed=deepcopy(p); changed["relations"][0]["arcs"][0][-1]=2
        self.assertFalse(verify(changed,dict(c,problem_key=digest(changed)))["accepted"])
        rr=research(changed);self.assertEqual(rr["status"],"refuted")
        self.assertEqual(rr["result"]["left"],"1/2");self.assertTrue(verify(changed,rr["certificate"])["accepted"])
        self.assertFalse(verify(changed,dict(rr["certificate"],kind="structural_comparison"))["accepted"])
        changed=deepcopy(p);changed["target"]["right"]["select"]={"field":"lower_bound"}
        self.assertEqual(research(changed)["status"],"open")
        self.assertEqual(research(p,ablate=["reformulation"])["status"],"open")
        self.assertEqual(research(p,ablate=["historical"])["status"],"open")

    def test_cli_exact_compare_then_verify(self):
        p=cross()
        def invoke(cmd,request):
            proc=subprocess.run([sys.executable,"-B","-m","frontier.harness","FRONTIER "+cmd,"-"],
                                input=json.dumps(request),text=True,capture_output=True,check=True)
            return json.loads(proc.stdout)
        r=invoke("RESEARCH",{"forge":p,"evaluation":True})
        self.assertEqual(r["status"],"verified");self.assertEqual(r["host_calls"],0)
        v=invoke("VERIFY",{"forge":p,"certificate":r["certificate"]})
        self.assertTrue(v["accepted"])


if __name__=="__main__":
    unittest.main()

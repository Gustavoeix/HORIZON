import copy
import json
import unittest
from pathlib import Path
from frontier.forge import engine, select56

ROOT=Path(__file__).resolve().parents[1]


def packet():
    contents=json.loads((ROOT/"examples/forge56-adaptive-insight-selection.json").read_text())
    p=contents["forge"].copy()
    p.pop("kind")
    return p | {"budget":contents["budget"]}


class TestAdaptiveSelection(unittest.TestCase):
    def test_matched_portfolio_and_cap(self):
        q=packet()
        a, d = (select56.run(q | {"policy":p}) for p in ("adaptive","declared"))
        self.assertEqual([x["outcome"] for x in a["history"]],["refutation","proof"])
        self.assertEqual(a["insight"]["discharged"], ["difference_lemma"])
        self.assertEqual(a["insight"]["lead"]["insight"]["decision"], "substitute_checked_observable")
        self.assertTrue(a["goal_reached"])
        self.assertFalse(d["goal_reached"])
        self.assertFalse(select56.run(q | {"candidate_limit":1})["goal_reached"])
        self.assertFalse(select56.run(q | {"per_candidate_budget":0})["goal_reached"])
        for x in (a,d):
            z=x["accounting"]
            self.assertEqual(x["work"],z["diagnosis_units"] + z["selection_dispatches"] + z["native_constructor_units"])
            self.assertLessEqual(x["work"], q["budget"])
        self.assertTrue(select56.replay(q|{"budget":0,"policy":"declared"}, a["certificate"])["accepted"])
        self.assertTrue(select56.run(q | {"policy":"declared","candidate_limit":3})["goal_reached"])

    def test_cap_is_not_refutation(self):
        q=packet()
        for cap in (0,1,3):
            x=select56.run(q|{"budget":cap})
            self.assertLessEqual(x["work"],cap)
            self.assertEqual((x["goal_reached"], x["certificate"]),(False,None))

    def test_supplied_receipt_tampering_and_semantic_binding(self):
        q=packet()
        c=select56.run(q)["certificate"]
        g="difference_lemma"; witness=c["positive"][g]
        q["candidates"]=[{"id":"check","gap":g,"certificate":witness}]
        out=select56.run(q)
        self.assertEqual(out["history"][0]["native_work"],0)
        self.assertTrue(out["goal_reached"])
        p=q["bindings"][g]
        false=p|{"initial":[1,4]}
        q["bindings"][g]=false
        self.assertFalse(select56.replay(q,c)["accepted"])
        self.assertEqual(select56.run(q)["history"][0]["outcome"], "rejected")
        q["candidates"][0]["problem"]=p
        with self.assertRaises(ValueError):
            select56.run(q)

    def test_no_discharge_by_prose_or_negative(self):
        q=packet()
        g="false_guess"; p=q["bindings"][g]
        negative=engine.research(p,budget=500)["certificate"]
        for i, evidence in enumerate((True,"use this lemma",{},negative)):
            q["candidates"]=[{"id":"x","gap":g,"certificate":evidence}]
            out=select56.run(q)
            self.assertEqual(out["status"],"open")
            self.assertEqual(out["history"][0]["outcome"], "refutation" if i==3 else "rejected")
        q["bindings"][g]={"kind":"some free text"}
        with self.assertRaises(ValueError):
            select56.run(q)

    def test_tampered_horn_rule_or_trace_rejected(self):
        q=packet(); c=select56.run(q)["certificate"]
        other=copy.deepcopy(q); other["frontier"]["rules"][1]["premises"].append("false_guess")
        self.assertFalse(select56.replay(other,c)["accepted"])
        for w in (c|{"steps":[]},c|{"steps":["not a rule"]},c|{"positive":{}},{}):
            self.assertFalse(select56.replay(q,w)["accepted"])
        with self.assertRaises(ValueError):
            select56.run(q|{"bindings":{}})
        q["frontier"]["hypotheses"].append("difference_lemma")
        with self.assertRaises(ValueError):
            select56.run(q)

    def test_mandatory_gap_and_cheapest_route(self):
        q=packet()
        q["frontier"]["rules"]=[
            {"id":"via1","premises":["false_guess","unused_guess"],"conclusion":"conclusion"},
            {"id":"via2","premises":["difference_lemma","unused_guess"],"conclusion":"conclusion"}]
        q["bindings"]["unused_guess"]=q["bindings"]["difference_lemma"]
        out=select56.run(q|{"candidate_limit":3})
        self.assertEqual([x["id"] for x in out["history"]],["unused","refute_false","use_difference"])
        self.assertFalse(out["history"][0]["decision"]["alone_completes_goal"])
        self.assertTrue(out["history"][1]["decision"]["alone_completes_goal"])
        self.assertEqual(out["insight"]["discharged"],["difference_lemma","unused_guess"])
        self.assertEqual(out["certificate"]["steps"],["via2"])

    def test_unconditional_horn_base_and_unknown_trap(self):
        q=packet(); q["frontier"]["hypotheses"]=["conclusion"]
        result=select56.run(q|{"budget":0})
        self.assertTrue(result["goal_reached"])
        self.assertEqual(result["insight"]["discharged"],[])
        self.assertTrue(select56.replay(q,result["certificate"])["accepted"])
        q["frontier"]["hypotheses"]=[]; q["frontier"]["rules"]=[
            {"id":"loop","premises":["conclusion"],"conclusion":"conclusion"}]
        self.assertEqual(select56.run(q)["history"],[])

    def test_misleading_estimate_can_lose_to_declared_order(self):
        q=packet()
        # Real alternative false/true packets share the same conclusion rule shape.
        q["candidates"]=[q["candidates"][2], q["candidates"][1]]
        a=select56.run(q|{"policy":"adaptive","candidate_limit":1})
        d=select56.run(q|{"policy":"declared","candidate_limit":1})
        self.assertFalse(a["goal_reached"])
        self.assertTrue(d["goal_reached"])

    def test_unrelated_proof_cannot_be_smuggled_in_as_lead_insight(self):
        q=packet(); c=select56.run(q)["certificate"]
        # Missing proofs never pass; an otherwise correct extra proof is also
        # ineligible if no step actually uses its atom.
        q["bindings"]["unused_guess"]=q["bindings"]["difference_lemma"]
        c=select56.run(q)["certificate"]
        c["positive"]["unused_guess"]=c["positive"]["difference_lemma"]
        self.assertFalse(select56.replay(q,c)["accepted"])

    def test_verified_negative_cannot_justify_an_indirect_goal(self):
        q=packet()
        q["frontier"]["rules"]=[
           {"id":"unjustified_interpretation","premises":["difference_lemma"],"conclusion":"false_guess"},
           {"id":"use_disproved_claim","premises":["false_guess"],"conclusion":"conclusion"}]
        result=select56.run(q)
        self.assertEqual([x["outcome"] for x in result["history"]],["refutation","proof"])
        self.assertFalse(result["goal_reached"])
        self.assertIsNone(result["certificate"])
        self.assertIn("false_guess",result["insight"]["conflicting_atoms"])
        q["frontier"]["rules"].append({"id":"independent_valid_route","premises":["difference_lemma"],"conclusion":"conclusion"})
        o=select56.run(q)
        self.assertTrue(o["goal_reached"])
        self.assertEqual(o["certificate"]["steps"], ["independent_valid_route"])
        self.assertTrue(select56.replay(q,o["certificate"])["accepted"])

    def test_unknown_signature_within_declared_equational_language(self):
        q=packet()
        # Involutivity is an explicit supplied axiom, not inferred from the names.
        p={"kind":"equational_shortcut","sorts":["Phase"],
           "signature":{"exchange":{"inputs":["Phase"],"output":"Phase"}},
           "variables":{"z":"Phase"},"laws":[{"name":"undo","variables":{"x":"Phase"},
              "left":["exchange",["exchange","x"]],"right":"x"}],
           "left":["exchange",["exchange",["exchange","z"]]],"right":["exchange","z"]}
        g="difference_lemma"; q["bindings"][g]=p
        q["candidates"]=[{"id":"rewrite","gap":g}]
        out=select56.run(q)
        self.assertTrue(out["goal_reached"])
        self.assertEqual(out["insight"]["lead"]["insight"]["decision"],"use_checked_equational_shortcut")
        self.assertTrue(select56.replay(q,out["certificate"])["accepted"])


if __name__=="__main__":
    unittest.main()

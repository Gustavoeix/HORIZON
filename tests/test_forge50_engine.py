"""Cross-component regressions, separate from the independent mathematical audit."""
import copy
import unittest
from frontier.forge.engine import research, verify
from frontier.forge.ir import ObligationGraph, Obligation, wire


def triangle():
    return {"kind":"lattice_slice_count","dimensions":["x"],"facets":[
        {"axis":"x","coeff":[-1,0,0,0]}, {"axis":"x","coeff":[1,-1,0,0]}]}


def poly(terms):
    return {"kind":"polynomial_antidifference","variables":["k"],"index":"k","terms":terms}


class IRTests(unittest.TestCase):
    def test_snapshot_is_stable_without_erasing_guards(self):
        p = triangle()
        node = Obligation.parse(p)
        old = node.data()
        p["facets"][1]["coeff"][1] = 0
        self.assertNotEqual(node.key, Obligation.parse(p).key)
        self.assertEqual(node.data(), old)
        self.assertEqual(node, Obligation.parse(dict(reversed(list(old.items())))))
        for bad in (float("nan"), {1:"a"}, 1<<4099, object()):
            with self.assertRaises(ValueError):
                wire(bad)

    def test_cycle_without_axioms_and_independent_alternatives(self):
        g = ObligationGraph()
        a,b = [g.intern({"kind":x}) for x in ["a","b"]]
        g.add(a, "from-b", [b])
        g.add(b, "from-a", [a])
        self.assertIsNone(g.pop())
        g.add(b, "cheap-false", cost=1)
        g.add(b, "checked-fact", cost=3)
        r = g.pop()
        self.assertEqual(r.rule, "cheap-false")
        self.assertFalse(g.submit(r, {}, lambda p,c:False))
        self.assertNotIn(b,g.checked)
        r = g.pop()
        self.assertEqual(r.rule, "checked-fact")
        self.assertTrue(g.submit(r, {"truth":True}, lambda p,c:c["truth"]))
        self.assertEqual(g.pop().rule, "from-b")

    def test_reformulate_then_compose_replay_and_invalidate(self):
        p = triangle()
        logic = {"kind":"mir_entailment","objects":{"a":"Bool"},"context":["a"],"goal":"a"}
        goals = {"kind":"all_of","goals":[p,logic,p]}
        out = research(goals)
        self.assertEqual(out["status"], "verified")
        self.assertEqual(out["counts"]["goals"], 4)
        self.assertEqual(sum(e["action"]=="synthesize" for e in out["trace"]),1)
        self.assertTrue(verify(goals,out["certificate"])["accepted"])
        q = copy.deepcopy(goals)
        q["goals"][1]["context"] = []
        self.assertFalse(verify(q, out["certificate"])["accepted"])
        self.assertEqual(research(q)["status"],"open")
        damaged = copy.deepcopy(out["certificate"])
        damaged["children"][Obligation.parse(p).key]["lift"]["result"]["terms"] = []
        self.assertFalse(verify(goals,damaged)["accepted"])

    def test_library_transfer_no_eval_writes_and_no_hidden_retrieval(self):
        trained = research(poly([["1",[0]]]), learn=True, evaluation=False)
        train2 = research(poly([["1",[1]]]), library=trained["library"],learn=True,evaluation=False)
        baseline = research(triangle(), ablate=["synthesis"])
        self.assertEqual(baseline["status"],"open")
        result = research(triangle(), library=train2["library"], ablate=["synthesis"])
        self.assertEqual(result["status"],"verified")
        self.assertNotIn("library",result)
        self.assertTrue(any(e["action"]=="instantiate-library" for e in result["trace"]))
        self.assertEqual(research(triangle(), ablate=["reformulation"])["status"],"open")
        with self.assertRaises(PermissionError):
            research(triangle(),evaluation=True,learn=True)

    def test_budget_and_malformed_inputs(self):
        p = triangle()
        for b in range(8):
            out = research(p,budget=b)
            self.assertLessEqual(out["work"], b)
            self.assertEqual(out["status"],"open")
        self.assertFalse(verify(p,None)["accepted"])
        self.assertFalse(verify(p,{"verified":True})["accepted"])
        self.assertFalse(verify(poly([])|{"unstated":"also prove arbitrary claim"}, {})["accepted"])
        with self.assertRaises(ValueError):
            research(p,budget=True)
        with self.assertRaises(ValueError):
            research(p,ablate=["made-up"])
        with self.assertRaises(ValueError):
            research({"kind":"all_of","goals":[]})

    def test_partial_interval_not_complete_and_not_conjunction_axiom(self):
        # Image {0,2,5}; the cheap degree witness need not certify its exact cardinality.
        g = {"kind":"restricted_linear_image","domains":[[0,2,5]],"weights":[1],"avoid":[]}
        r = research(g, budget=3)
        self.assertEqual(r["status"],"partial")
        self.assertTrue(verify(g,r["certificate"])["accepted"])
        q = {"kind":"all_of","goals":[g]}
        c = {"kind":"conjunction","children":{Obligation.parse(g).key:r["certificate"]}}
        self.assertFalse(verify(q,c)["accepted"])


if __name__ == "__main__":
    unittest.main()

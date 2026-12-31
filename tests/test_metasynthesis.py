import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from frontier.forge import engine, metasynthesis as ms
from frontier.forge.direction import run
from frontier.forge.inquiry54 import replay
from frontier.forge.ir import digest
from frontier.forge.strategy import semantic_key
from horizon.harness import invoke
from horizon.investigation import drive


def packet():
    return json.loads((Path(__file__).resolve().parents[1]/"examples/prism-metasynthesis.json").read_text())["prism"]


def spec(p):
    return dict(statement="Construct the coloring.", goal=p,
                gaps=[dict(id="cover", question="How do cuts give one coloring?")])


def rule(*terms):
    return dict(premises=list(terms[:-1]), conclusion=terms[-1])


class Synthesis(TestCase):
    def test_public_round_and_independent_replay(self):
        p = packet()
        r = invoke("HORIZON RESEARCH", dict(spec=spec(p), budget=10000, evaluation=True))
        self.assertEqual((r["status"], r["host_calls"], r["text_status"]), ("typed_proof", 0, "open"))
        theory = r["direction"]["derived_theory"]
        self.assertEqual(theory["saved_inferences"], 6)
        self.assertEqual(theory["induction"]["invariant"][2][0], "pow2")
        self.assertEqual(theory["operators"][-1]["expression"][1][0], "membership")
        cert = r["checkpoint"]["events"][-1]["certificate"]
        v = invoke("HORIZON VERIFY", dict(prism=p, certificate=cert))
        self.assertTrue(v["accepted"])
        self.assertEqual(v["witness"]["?coloring"][0], "cases")
        with patch.object(ms, "_derive", side_effect=AssertionError), patch.object(ms, "_chain", side_effect=AssertionError):
            self.assertTrue(engine.verify(p, cert)["accepted"])
            self.assertTrue(replay(spec(p), r["checkpoint"])["accepted"])

    def test_ablation_and_cost_of_lemmas(self):
        p = packet()
        plain = engine.research(p, budget=10000, ablate={"synthesis"})
        result = engine.research(p, budget=10000)
        self.assertEqual(plain["generated"], 0)
        self.assertEqual(plain["replay"]["checked_steps"], result["primitive_steps"])
        self.assertEqual(result["replay"]["expanded_steps"], 23)
        self.assertEqual(result["replay"]["checked_steps"], 17)
        self.assertEqual(result["work"], sum(result[k] for k in ("primitive_work","construction_work","trial_work")))
        self.assertLess(result["trial_work"] + result["construction_work"], plain["work"])
        # At two leaves there is no net gain after paying for the bridge.
        p["goal"][1] = ["union", "G1", "G0"]
        r = engine.research(p, budget=10000)
        self.assertEqual(r["generated"], 1)
        self.assertNotIn("theory", r["replay"])
        self.assertEqual(r["replay"]["checked_steps"], 5)
        for cap in range(10):
            r = engine.research(p, budget=cap)
            self.assertLessEqual(r["work"], cap)
            self.assertEqual(r["status"], "open")

    def test_residual_is_tested_but_not_assumed(self):
        p = packet()
        p["facts"].pop()
        messages = []
        r = drive(spec(p), lambda request, _: messages.append(request), budget=10000, turns=1, token_cap=100)
        self.assertEqual(r["status"], "open")
        hint = messages[0]["direction"]["residual"]
        self.assertEqual(hint["status"], "unproved")
        self.assertEqual(hint["sufficient_if"][0][:2], ["separates", "G7"])
        self.assertEqual([x["action"] for x in r["checkpoint"]["events"]], ["search_note"])
        self.assertNotIn("residual", run(spec(p), checkpoint=r["checkpoint"])["direction"])
        p["facts"].pop()
        self.assertIsNone(ms.discover(p)["residual"])

    def test_basis_checks_and_new_trees(self):
        p = packet()
        old = json.loads(json.dumps(ms.discover(p)["certificate"]))
        p["facts"] = [["separates", str(i), "cut"+str(i), "d"] for i in range(3)]
        p["goal"] = ["colors", ["union", "0", ["union", "1", "2"]], ["pow2", "d"], "?map"]
        self.assertFalse(ms.verify(p, old)["accepted"])
        with patch.object(ms, "_derive", side_effect=AssertionError):
            new = ms.transfer(p, old)
        self.assertEqual(ms.verify(p, new)["theory"]["saved_inferences"], 1)
        with patch.object(ms, "_chain", side_effect=AssertionError):
            folded = ms.fold(packet(), old, p, [[0], [[1], [2]]])
            self.assertEqual(ms.verify(p, folded)["witness"], ms.verify(p, new)["witness"])
            with self.assertRaises(ValueError):
                ms.fold(packet(), old, p, [[1], [[0], [2]]])
            p["facts"][1][-1] = "mismatch"
            with self.assertRaises(ValueError):
                ms.fold(packet(), old, p, [[0], [[1], [2]]])
            p["facts"][1][-1] = "d"
        del p["rules"]["incidence"]
        with self.assertRaises((KeyError, ValueError)):
            ms.transfer(p, old)
        self.assertIsNone(ms.discover(p)["certificate"])

    def test_adversarial_replay(self):
        p = packet()
        cert = json.loads(json.dumps(engine.research(p, budget=10000)["certificate"]))
        for change in ("head", "hypothesis", "cycle", "substitution", "path", "unearned", "primitive"):
            q, c = deepcopy(p), deepcopy(cert)
            rec = c["receipt"]
            b = rec["bridges"]["@0"]
            if change == "head":
                b["rule"]["conclusion"][-1] = b["rule"]["premises"][0][2]
            elif change == "hypothesis":
                b["rule"]["premises"][0][0] = "arbitrary"
            elif change == "cycle":
                b["proof"][0][0] = "@0"
            elif change == "substitution":
                b["proof"][0][1]["?G"] = "G0"
            elif change == "path":
                rec["steps"].pop()
            elif change == "unearned":
                rec["bridges"]["@1"] = b
            else:
                del q["rules"]["enumerate"]
                c["problem"] = digest(q)
            self.assertFalse(engine.verify(q, c)["accepted"], change)

    def test_new_syntax_multiple_cuts_and_shared_parameter(self):
        # No graph vocabulary. Combine a projection, a strict bound with a
        # compatible index, and a return rule. A failed join must stay open.
        p = dict(kind="metasynthesis", facts=[["Bound", "v"]],
                 rules={
                     "pull": rule(["Map","?t","?w"], ["Image", ["I","?t"], ["pair","?w","?t"]]),
                     "strict": rule(["Image",["I","?a"],["pair","?u","?a"]], ["Bound","?u"],
                                    ["Drops","?a",["measure","?u","?a"]]),
                     "wellFounded": rule(["Drops","?x","?w"], ["Ends","?x",["rank","?w"]]),
                     "product": rule(["Ends","?a","?p"], ["Ends","?b","?q"],
                                     ["Ends",["then","?a","?b"],["lex","?p","?q"]])},
                 goal=["Ends", ["then", "a", ["then", "b", "c"]], "?w"])
        p["facts"].extend([["Map", x, "v"] for x in "abc"])
        r = engine.research(p, budget=10000)
        self.assertTrue(r["replay"]["accepted"])
        self.assertEqual(len(r["certificate"]["receipt"]["bridges"]), 2)
        self.assertEqual(r["replay"]["witness"]["?w"][1][1][0], "measure")
        self.assertTrue(ms.verify(p, ms.transfer(p, json.loads(json.dumps(r["certificate"]["receipt"]))))["accepted"])
        p["facts"][-1][-1] = "other"
        self.assertIsNone(ms.discover(p)["certificate"])
        self.assertIsNone(ms._unify(("f","?x","?x"), ("f","?y",("g","?y"))))

    def test_schema_and_control(self):
        p = packet()
        p["facts"].append(["colors", p["goal"][1], ["pow2","m"], "already"])
        self.assertEqual(run(spec(p))["direction"]["stage"], "repair")
        for target in (dict(p, facts=[["Input", "?x"]]), dict(p, goal=["colors", "x"]),
                       dict(p, rules={"r":rule(["X", "?a"], ["Y", "?b"])})):
            self.assertIsNone(ms.discover(target)["certificate"])

    def test_rule_names_local_variables_and_order_are_immaterial(self):
        p = packet()
        q = json.loads(json.dumps(p).replace('"?G"', '"?new"').replace('"?coloring"', '"?output"'))
        q["facts"].reverse()
        q["rules"]["new"] = q["rules"].pop("incidence")
        q["rules"]["pieces"]["premises"].reverse()
        self.assertEqual(semantic_key(p, {}), semantic_key(q, {}))
        q["rules"]["pieces"]["premises"][0][1] = "?A"
        self.assertNotEqual(semantic_key(p, {}), semantic_key(q, {}))

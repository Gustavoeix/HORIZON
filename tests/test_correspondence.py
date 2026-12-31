import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from frontier.forge import engine, correspondence as co
from frontier.forge.direction import run
from frontier.forge.inquiry54 import replay
from frontier.forge.strategy import semantic_key
from horizon.harness import invoke
from horizon.investigation import drive


def example(name):
    return json.loads((Path(__file__).resolve().parents[1]/"examples"/(name+".json")).read_text())


def sums(n):
    return dict(kind="additive_density", equations=[[1]*n+[-1]*n])


class Correspondence(TestCase):
    def test_infer_arity_and_change_dimension(self):
        request = example("prism-correspondence")
        p = request["prism"]
        self.assertEqual(set(p), {"kind","equations"})
        r = invoke("RESEARCH", request)
        self.assertEqual(r["status"], "verified")
        v = invoke("VERIFY", dict(prism=p, certificate=r["certificate"]))
        self.assertTrue(v["accepted"])
        theory = v["theory"]
        self.assertEqual(theory["arity"], 3)
        self.assertEqual([len(t["inputs"]) for t in theory["moments"]], [8,4,2])
        quotient = theory["quotient"]
        self.assertEqual(quotient["minimum_linear_dimension"], 2)
        self.assertEqual(len(quotient["boundary"]), 4)
        self.assertEqual(len(quotient["coefficients"]), 2)
        self.assertTrue(quotient["refuted"])

    def test_signed_statistic_depends_on_problem(self):
        for n, sign in [(2,-1),(3,1),(4,-1)]:
            p = sums(n)
            r = engine.research(p, budget=10000)
            self.assertLessEqual(r["work"],10000)
            q = r["replay"]["theory"]["quotient"]
            self.assertEqual(q["coefficients"], [[1,sign]])
            if n == 2:
                self.assertTrue(any(t["form"]==[1,1] and t["order"]==3 for t in q["refuted"]))
            with patch.object(co,"_objects",side_effect=AssertionError), patch.object(
                    co,"_factor",side_effect=AssertionError), patch.object(co,"_propose",side_effect=AssertionError):
                self.assertTrue(engine.verify(p,r["certificate"])["accepted"])

    def test_twisted_equations_and_arbitrary_multiplicity(self):
        p = dict(kind=co.KIND, equations=[[1,-1,-1,1,0,0],[1,0,-1,0,-1,1]])
        q = dict(p, equations=[[0,-1,1,0,1,-1],[-1,0,1,1,0,-1]])
        for x in (p,q):
            r = engine.research(x, budget=10000)
            self.assertEqual(r["replay"]["theory"]["r"], 3)
        self.assertEqual(semantic_key(p,{}),semantic_key(q,{}))
        self.assertFalse(engine.verify(p,r["certificate"])["accepted"])

    def test_new_equations_from_learned_boundary_without_search(self):
        for size in (2,3):
            p = sums(size)
            receipt = co.discover(p)["certificate"]
            with patch.object(co,"_objects",side_effect=AssertionError), patch.object(
                    co,"_factor",side_effect=AssertionError), patch.object(co,"_split",side_effect=AssertionError):
                target, proof = co.extension(p,receipt)
                self.assertEqual(len(target["equations"][0]),3*size)
                self.assertEqual(co.verify(target,proof)["theory"]["r"],3)
            receipt["prediction"]["equations"][0][0] += 1
            self.assertFalse(co.verify(p,receipt)["accepted"])

    def test_torsion_and_work_bound(self):
        p = sums(2)
        doubled = dict(p, equations=[[2,2,-2,-2]])
        self.assertNotEqual(semantic_key(p,{}), semantic_key(doubled,{}))
        c = co.discover(p)["certificate"]
        self.assertFalse(co.verify(doubled,c)["accepted"])
        self.assertEqual(engine.research(doubled, ablate=["laboratory"])["status"], "open")
        improved = engine.research(doubled)
        self.assertEqual(improved["replay"]["theory"]["rule"], "pairs")
        self.assertTrue(engine.verify(doubled,improved["certificate"])["accepted"])
        for cap in (0,1,10,50,100):
            r = engine.research(p,budget=cap)
            self.assertLessEqual(r["work"],cap)
            if cap < 20:
                self.assertIsNone(engine.research(p,budget=cap,ablate=["laboratory"])["certificate"])
            if r["certificate"]:
                self.assertTrue(engine.verify(p,r["certificate"])["accepted"])
        for a in ([[1]*11], [[1,2,3,True]], [[0]*4], [[1]*4, [2]*5]):
            self.assertIsNone(co.discover(dict(p,equations=a))["certificate"])

    def test_false_dictionary_quotient_and_moment_rejected(self):
        p = sums(2)
        original = co.discover(p)["certificate"]
        for field in ("edge","forward","backward","overlap","boundary","fiber","statistic","control"):
            c = deepcopy(original)
            if field == "edge":
                c["edges"][0] = c["edges"][1]
            elif field == "forward":
                c["split"]["section"][0][0] += 1
            elif field == "backward":
                c["split"]["correction"][0][0] += 1
            elif field == "overlap":
                c["factor"]["parts"][0][0] = c["factor"]["parts"][1][0]
            elif field == "boundary":
                c["factor"]["maps"][0].reverse()
            elif field == "fiber":
                c["quotient"]["translations"][0][0] += 1
            elif field == "statistic":
                c["quotient"]["statistic"][0][1] *= -1
            else:
                c["quotient"]["failed"][0]["counts"][0] += 2
            self.assertFalse(co.verify(p,c)["accepted"],field)

    def test_untyped_pilot_returns_open_and_reverse_transfer_is_scoped(self):
        spec = dict(statement="Count distinct solutions to a+b=c+d in an interval.",
                    gaps=[dict(id="g",question="Control the diagonals.")])
        r = run(spec)
        self.assertEqual((r["status"],r["text_status"],r["host_calls"]), ("open","open",0))
        self.assertEqual(r["direction"]["auxiliary"][0]["law"]["arity"],2)
        self.assertEqual(run(spec,checkpoint=r["checkpoint"])["work"],0)
        self.assertIsNone(co.related("Compare a+a=b+c and an unrelated quantity."))
        spec = example("inquiry54_erdos60")["spec"]
        r = run(spec)
        self.assertEqual(r["text_status"], "open")
        self.assertIn("collision",r["direction"]["auxiliary"][0]["law"]["analogue"]["gap"])
        cp = r["checkpoint"]
        self.assertTrue(replay(spec,cp)["accepted"])
        receipt = cp["events"][-1]["certificate"]["receipt"]
        receipt["dual"]["receipt"]["edges"].reverse()
        self.assertFalse(replay(spec,cp)["accepted"])


class Analogies(TestCase):
    def test_automatic_theory_alignment_reaches_host_without_promotion(self):
        spec = example("research-analogy")["spec"]
        messages = []
        r = drive(spec, lambda packet,grant:messages.append(packet), budget=10000,turns=1,token_cap=200)
        a = messages[0]["direction"]["analogy"]
        self.assertEqual(a["aligned_rules"],{"a":"x","b":"y","c":"z"})
        self.assertEqual(a["predicates"]["basis"],"tree")
        self.assertEqual(a["predicates"]["spans"],"connected")
        self.assertEqual(a["status"],"conjecture_only")
        self.assertEqual(a["obligation"]["conclusion"][0],"tree")
        self.assertEqual(a["countermodel_to_original_entailment"]["true_predicates"],["connected","oneLess"])
        self.assertEqual(r["status"], "open")
        self.assertEqual([ev["action"] for ev in r["checkpoint"]["events"]],["search_note"])
        self.assertNotIn("@guess", json.dumps(r["checkpoint"]))
        self.assertTrue(replay(spec,r["checkpoint"])["accepted"])

    def test_names_ablation_and_lack_of_structural_support(self):
        p = example("research-analogy")["spec"]["goal"]
        p = json.loads(json.dumps(p).replace("spans","V17").replace("connected","Q73")
                       .replace("basis","B17").replace("tree","T71"))
        r = engine.research(p,budget=10000)
        self.assertEqual(r["analogy"]["predicates"]["V17"], "Q73")
        self.assertIsNone(r["certificate"])
        self.assertNotIn("analogy",engine.research(p,budget=10000,ablate={"synthesis"}))
        del p["rules"]["d"]
        self.assertNotIn("analogy",engine.research(p,budget=10000))
        p["rules"] = {"x":p["rules"]["x"]}
        self.assertNotIn("analogy",engine.research(p,budget=10000))

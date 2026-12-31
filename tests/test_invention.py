import json
from copy import deepcopy

from math import gcd
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from benchmarks.folding import cycle, pattern
from frontier.forge import engine, folding
from frontier.forge.direction import run
from frontier.forge.inquiry54 import replay
from frontier.forge.motif import related
from frontier.forge.strategy import semantic_key
from horizon.harness import invoke

SPEC = dict(statement="Establish the uniform bound.", gaps=[dict(id="g", question="Which implication suffices?")])


def idea(name, test, **extra):
    return dict(action="approach", gap="g", id=name, test=test,
                idea=name, discriminator="test", bridge="derive the bound", **extra)


def sign(c):
    return dict(kind="global_polynomial_sign", domain="R", coefficients=[c, 0, 1])


class SemanticPlans(TestCase):
    def test_common_question_different_languages(self):
        matrix = dict(kind="quadratic_nonnegative", matrix=[[1, -1], [-1, 1]])
        square = dict(sign(1), coefficients=[5, -10, 5, 0])
        logical = dict(kind="first_order_consequence", axioms=["forall y. !P(y) | Q(y)"],
                       goal="forall a,b. A(b) & Q(a) -> P(a)")
        horn = dict(kind="relational_consequence", axioms=["P(x) -> Q(x)"], goal="Q(x) & A(y) -> P(x)")
        for a,b in ((matrix,square),(logical,horn)):
            self.assertEqual(semantic_key(a, {}), semantic_key(b, {}))
            r = run(SPEC, [idea("x", a), idea("y", b)])
            self.assertEqual(r["direction"]["strategies"], 1)
            self.assertEqual(len(r["steps"]),1)
            c = r["checkpoint"]["events"][-1]["certificate"]
            self.assertFalse(engine.verify(b,c)["accepted"])
        for q in (dict(square, domain="N"), dict(square, coefficients=[-5,10,-5])):
            self.assertNotEqual(semantic_key(q, {}), semantic_key(square, {}))
        self.assertNotEqual(semantic_key(logical, {}), semantic_key(dict(horn, axioms=[]), {}))
        self.assertNotEqual(semantic_key(horn, {}), semantic_key(dict(logical, goal="exists a. P(a)"), {}))

    def test_graph_labels_and_different_notions_of_copy(self):
        a = cycle(6)
        b = pattern(7, [((3-x)%6, (3-y)%6) for x,y in reversed(a["edges"])])
        c = pattern(6, [(0,1),(1,2),(2,3),(3,0),(0,4),(0,5)])
        self.assertEqual(semantic_key(a,{}),semantic_key(b,{}))
        self.assertNotEqual(semantic_key(a,{}),semantic_key(c,{}))
        self.assertNotEqual(semantic_key(a,{}),semantic_key(dict(a,kind="motif_count_identity"),{}))

    def test_telescoping_and_scaling(self):
        a = dict(kind="global_polynomial_sign", domain="N", coefficients=[0], summand=[1,2])
        b = dict(sign(0), domain="N", coefficients=[0,0,7])
        self.assertEqual(semantic_key(a, {}), semantic_key(b, {}))
        self.assertEqual(run(SPEC, [idea("x", a),idea("y", b)])["duplicates"], 1)

    def test_same_final_test_two_dependencies_and_a_losing_rival(self):
        queue = [idea("a",sign(1)), idea("b",sign(2)), idea("c",sign(-1)),
                 idea("d",sign(3),via=["a"]), idea("e",sign(3),via=["b"]),
                 idea("f",sign(4),via=["c"]), idea("g",sign(5),via=["e"])]
        r = run(SPEC,queue)
        plan = r["direction"]
        self.assertEqual(plan["strategies"], 7)
        self.assertEqual(plan["distinct_questions"], 6)
        self.assertEqual(plan["blocked"]["missing_premise"],1)
        tests = [q["route"] for q in r["steps"]]
        self.assertEqual(tests, ["a","d","c","b","g"])
        self.assertEqual(replay(SPEC,r["checkpoint"])["feedback"]["direction"], plan)
        cp = deepcopy(r["checkpoint"])
        cp["events"][0]["via"] = ["g"]
        self.assertFalse(replay(SPEC,cp)["accepted"])
        self.assertEqual(run(SPEC,[idea("x",sign(3),via=["x"])])["status"],"rejected")

    def test_live_chain_survives_many_probes(self):
        chain = [idea("p0", sign(1))]
        for i in range(1,8):
            chain.append(idea("p"+str(i),sign(i+1),via=["p"+str(i-1)]))
        result = run(SPEC,chain)
        self.assertEqual(len(result["steps"]), 8)
        self.assertEqual(result["direction"]["distinct_stalls"],1)
        self.assertEqual(run(SPEC,checkpoint=result["checkpoint"])["work"],0)


class AutonomousResearch(TestCase):
    def test_text_only_erdos_pilot(self):
        q = json.loads((Path(__file__).parents[1]/"examples/inquiry54_erdos60.json").read_text())
        r = invoke("RESEARCH",q)
        self.assertEqual((r["host_calls"],r["text_status"],r["typed_goal_status"]), (0,"open","not_supplied"))
        law = r["direction"]["auxiliary"][0]["law"]
        self.assertEqual(law["copies_multiplier"],2)
        sep = law["separation"]
        self.assertEqual((sep["n"],sep["extremal_edges"],sep["edges"]), (6,7,8))
        self.assertEqual(sorted(sep["copy_counts"]),[2,3])
        self.assertLessEqual(r["work"],10000)
        cp = r["checkpoint"]
        target = cp["events"][0]["test"]
        cert = cp["events"][-1]["certificate"]
        with patch.object(engine, "research", side_effect=AssertionError):
            self.assertTrue(replay(q["spec"],cp)["accepted"])
            self.assertEqual(run(q["spec"],checkpoint=cp)["work"],0)
        self.assertTrue(invoke("VERIFY",dict(prism=target, certificate=cert))["accepted"])
        for key, value in (("remove",[0,1]),("symmetries",4),("experiment",{})):
            bad = deepcopy(cert)
            bad["receipt"][key] = value
            self.assertFalse(engine.verify(target,bad)["accepted"])
        pair = cert["receipt"]["experiment"]["examples"]
        pair[1] = pair[0]
        self.assertFalse(replay(q["spec"],cp)["accepted"])

    def test_other_patterns_and_cutoff(self):
        for name, order, multiplier in (("K_{2,3}",3,1), ("K_{3,3}",3,2), ("C5",1,10)):
            p = related(f"ex(n,{name})")
            r = engine.research(p, budget=2000)
            theory = r["replay"]["theory"]
            self.assertEqual((theory["moment"],theory["copies_multiplier"]), (order,multiplier))
            self.assertLessEqual(r["work"],2000)
            self.assertIsNone(engine.research(p,budget=1)["certificate"])
        self.assertIsNone(related("Find an extremum in an unspecified graph."))

    def test_growth_law_and_exact_replay(self):
        for leaves in range(1,5):
            p = pattern(4+leaves, cycle(4)["edges"]+[(0,4+j) for j in range(leaves)])
            self.assertIsNone(folding.folding_search(p,budget=10000)["certificate"])
            r = run(SPEC | dict(goal=p))
            self.assertEqual((r["host_calls"],r["status"]), (0,"typed_proof"))
            theory = r["direction"]["derived_theory"]
            self.assertEqual(theory["base_edges"], 4+leaves)
            c = r["checkpoint"]["events"][-1]["certificate"]
            self.assertTrue(engine.verify(p,c)["accepted"])
            from frontier.forge.tree_gluing import extend
            with patch.object(engine, "research", side_effect=AssertionError):
                instance = extend(p, c, bag=1, copies=3)
                self.assertTrue(engine.verify(instance["problem"], instance["certificate"])["accepted"])
                self.assertEqual(len(instance["problem"]["edges"]), 4+leaves+6)
            c["receipt"]["bags"][1]["parent"] = 1
            self.assertFalse(engine.verify(p,c)["accepted"])

    def test_incompatible_boundary_and_uncovered_edges(self):
        p = cycle(6)
        r = engine.research(p)
        c = r["certificate"]
        for bags in ([[0,1,2],[2,3,4,5,0]], [[0,1,2],[2,3,4,5]]):
            c["receipt"] = dict(contract=c["problem"],bags=[
                dict(parent=None,vertices=bags[0]), dict(parent=0,vertices=bags[1])])
            self.assertFalse(engine.verify(p,c)["accepted"])


def counter(*rules):
    return dict(kind="uniform_reachability", moves=[dict(guard=[g],delta=[d]) for g,d in rules])


class UnboundedRuns(TestCase):
    def test_compressed_proof_and_two_obstructions(self):
        p = counter((1,6),(2**31,5),(10,-10))
        r = engine.research(p)
        self.assertEqual(r["status"], "verified")
        c = r["certificate"]
        self.assertGreater(c["receipt"]["runs"][0][1],10**8)
        self.assertTrue(invoke("VERIFY",dict(prism=p,certificate=c))["accepted"])
        c["receipt"]["runs"][0][1] = 1
        self.assertFalse(engine.verify(p,c)["accepted"])
        for q in (counter((2,-2)),counter((1,6),(10,-10))):
            r = engine.research(q)
            self.assertEqual(r["status"], "refuted")
            self.assertFalse(engine.verify(p,r["certificate"])["accepted"])

    def test_grid_against_explicit_paths(self):
        for a in range(1,10):
            for b in range(1,10):
                for h in range(0,8):
                    p = counter((1,a),(b,-b),(3,h))
                    r = engine.research(p)
                    self.assertLessEqual(r["work"],10000)
                    reachable = {1}
                    queue = [1]
                    for x in queue:
                        for y in [x+a, x-b, x+h if x>=3 else x]:
                            if 0 <= y <= 250 and y not in reachable:
                                reachable.add(y)
                                queue.append(y)
                    self.assertEqual(0 in reachable, gcd(a,b,h) == 1)
                    self.assertEqual(r["status"],"verified" if 0 in reachable else "refuted")

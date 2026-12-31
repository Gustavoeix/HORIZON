from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from frontier.forge import engine
from frontier.forge.direction import run
from frontier.forge.inquiry54 import replay, step
from frontier.forge.relevance import assess
from horizon.harness import invoke
from horizon.investigation import drive


SPEC = dict(statement="Does every process admit a finite path to the boundary?",
            central="global", gaps=[
                dict(id="local", question="Does the local map preserve adjacency?"),
                dict(id="global", question="Produce a terminating policy for all inputs.")])
PANEL = dict(action="contrast", gap="global", cases=["a", "b", "c", "d"],
             outcomes=[0, 1, 1, 0], observables={"row": [1, 1, 2, 2]})


def finite(name="L", x="x", left=(1,), right=(1,)):
    symbols = {k: dict(kind="predicate", arity=1, table=list(v))
               for k, v in [(name, left), ("R", right)]}
    return dict(kind="structure_sentence", structure=dict(order=len(left), symbols=symbols),
                sentence=f"forall {x}. {name}({x}) -> R({x})")


def idea(name, test=None, **extra):
    p = dict(action="approach", id=name, gap="global", idea="Study " + name,
             discriminator="Test " + name, bridge="A witness should give a policy.")
    if test is not None:
        p.update(test=test)
    return p | extra


def sign(c):
    return dict(kind="global_polynomial_sign", domain="N", coefficients=[c, 1])


class EffectiveInput(TestCase):
    def test_26_renamings_not_26_discoveries(self):
        proposals = [idea("study"+str(i), finite("Left"+str(i), "z"+str(i))) for i in range(26)]
        with patch.object(engine, "research", side_effect=AssertionError("control searched")):
            r = run(SPEC, proposals)
            self.assertEqual(r["duplicates"], 25)
            self.assertEqual(r["direction"]["blocked"], {"constant_true_consequent": 1})
            self.assertEqual(r["direction"]["stage"], "invent")
            self.assertEqual(len(r["checkpoint"]["events"]), 1)
            original = replay(SPEC, r["checkpoint"])["feedback"]
            self.assertEqual(original["next_tests"], [])
            self.assertEqual(original["routes"]["study0"]["relevance"]["effective_implication"], [1, 1])
            z = step(SPEC, dict(action="test", route="study0"), r["checkpoint"])
            self.assertEqual(z["status"], "control_only")
            self.assertEqual(z["feedback"]["text_status"], "open")
            self.assertEqual(run(SPEC | dict(goal=finite()))["direction"]["stage"], "repair")

    def test_finite_question_still_verifiable_and_counterexample_usable(self):
        p = finite()
        result = invoke("RESEARCH", dict(prism=p, evaluation=True))
        self.assertEqual(result["status"], "verified")
        check = invoke("VERIFY", dict(prism=p, certificate=result["certificate"]))
        self.assertEqual(check["relevance"]["effective_implication"], [1, 1])
        self.assertTrue(check["accepted"])
        q = finite(right=(0,))
        self.assertNotIn("control", assess(q))
        self.assertFalse(engine.verify(q, result["certificate"])["accepted"])
        r = run(SPEC, [idea("negative", q)])
        self.assertEqual(r["steps"][0]["status"], "checked_refutation")
        self.assertEqual(r["direction"]["blocked"], {"prediction_refuted": 1})
        self.assertEqual(r["text_status"], "open")

    def test_vacuity_and_nontrivial_variants(self):
        self.assertEqual(assess(finite(left=(0,), right=(0,)))["control"], "empty_antecedent")
        p = finite(left=(0, 1), right=(0, 1))
        self.assertEqual(assess(p)["control"], "identical_interpretations")
        self.assertIn("control", assess(dict(kind="all_of", goals=[p, finite()])))
        q = finite(left=(0, 1), right=(1, 0))
        self.assertNotIn("control", assess(q))
        self.assertNotEqual(assess(p)["effective_key"], assess(q)["effective_key"])
        self.assertIsNone(assess(p | {"prefix": []}))
        self.assertIn("control", assess(dict(kind="first_order_consequence", axioms=["forall z. P(z)"],
                                            goal="forall x. P(x)")))
        self.assertNotIn("control", assess(dict(kind="first_order_consequence", axioms=[],
                                               goal="forall x. L(x) -> R(x)")))


class ResearchPolicy(TestCase):
    def test_diversity_permanent_exclusion_and_controlled_reentry(self):
        candidates = [idea("a", sign(1)), idea("b", sign(2)), idea("c", sign(3)),
                      idea("d", finite(right=(0,))), idea("parked", sign(4), gap="local")]
        r = run(SPEC, candidates)
        self.assertEqual([x["route"] for x in r["steps"]], ["a", "d", "b"])
        self.assertEqual(r["direction"]["suspended_families"], ["global_polynomial_sign"])
        self.assertEqual(r["direction"]["blocked"]["outside_central_gap"], 1)
        self.assertEqual(r["direction"]["stage"], "invent")
        with patch.object(engine, "research", side_effect=AssertionError):
            self.assertEqual(run(SPEC, checkpoint=r["checkpoint"], budget=100000)["work"], 0)
            dup = run(SPEC, [idea("renamed", sign(1))], r["checkpoint"])
            self.assertEqual(dup["checkpoint"], r["checkpoint"])
        # A distinction buys the new question c, never another run of a or b.
        next_round = run(SPEC, [PANEL], r["checkpoint"])
        self.assertEqual([x["route"] for x in next_round["steps"]], ["c"])
        self.assertEqual(next_round["text_status"], "open")

    def test_opposed_predictions_first_only_one_search(self):
        r = run(SPEC, [idea("a", sign(1)), idea("b", sign(-1)),
                       idea("c", sign(-1), expect="refutation")])
        self.assertEqual([x["route"] for x in r["steps"]], ["b", "a"])
        self.assertEqual(r["direction"]["blocked"]["prediction_refuted"], 1)
        self.assertEqual(r["direction"]["distinct_stalls"], 2)

    def test_inconclusive_budget_rename_and_new_evidence(self):
        unknown = dict(kind="unknown")
        r = run(SPEC, [idea("a", unknown), idea("b", sign(-1))], budget=2)
        self.assertEqual(r["work"], 2)
        self.assertEqual(r["status"], "budget_exhausted")
        with patch.object(engine, "research", wraps=engine.research) as search:
            out = run(SPEC, checkpoint=r["checkpoint"])
            y = run(SPEC, [idea("new", unknown)], checkpoint=out["checkpoint"], budget=90000)
            self.assertEqual(search.call_count, 2)
            self.assertEqual(y["duplicates"], 1)
            self.assertEqual(y["direction"]["blocked"]["exhausted_test"], 1)
        good = sign(5)
        x = run(SPEC | dict(goal=good), budget=2)
        self.assertEqual(x["typed_goal_status"], "open")
        cert = engine.research(good)["certificate"]
        z = run(SPEC | dict(goal=good), [dict(action="check_goal", certificate=cert)], x["checkpoint"])
        self.assertEqual(z["status"], "typed_proof")
        self.assertEqual(z["text_status"], "open")

    def test_contrast_requires_new_predictive_content(self):
        r = run(SPEC, [PANEL])
        plan = r["direction"]
        self.assertEqual(plan["stage"], "extend")
        self.assertEqual(plan["contrast"]["collision"], ["a", "b"])
        for invalid in (dict(observables={"renamed": [4, 4, 3, 3]}),
                        dict(cases=["a", "b"], observables={"row": [1, 2]})):
            rejected = run(SPEC, [dict(action="contrast", gap="global", **invalid)], r["checkpoint"])
            self.assertEqual(rejected["status"], "rejected")
            self.assertEqual(rejected["checkpoint"], r["checkpoint"])
        z = run(SPEC, [dict(action="contrast", gap="global", observables={"column": [1, 2, 1, 2]})],
                r["checkpoint"])
        self.assertEqual(z["direction"]["stage"], "lift")
        self.assertEqual(set(z["direction"]["contrast"]["joint_observable"]), {"row", "column"})
        self.assertEqual(z["status"], "open")
        altered = deepcopy(z["checkpoint"])
        altered["events"][-1]["observables"]["column"] = [3, 3, 4, 4]
        self.assertFalse(replay(SPEC, altered)["accepted"])

    def test_automatic_return_after_direct_search_runs_out(self):
        def model(k):
            return dict(matrix=[[2]], initial=[k], observables=[[f"1/{k}"]])

        def eq(a, b):
            return dict(kind="observable_comparison", left=model(a), right=model(b))

        spec = SPEC | dict(goal=eq(1, 3))
        out = run(spec, budget=2)
        self.assertEqual(out["typed_goal_status"], "open")
        rivals = [idea("ab", eq(1, 2)), idea("bc", eq(2, 3))]
        r = run(spec, rivals, out["checkpoint"])
        self.assertEqual(r["steps"][-1]["status"], "composed_proof")
        self.assertEqual(r["text_status"], "open")
        cp = r["checkpoint"]
        self.assertTrue(replay(spec, cp)["accepted"])
        cp["events"][-1]["keys"].pop()
        self.assertFalse(replay(spec, cp)["accepted"])

    def test_direct_failure_then_autonomous_invention_and_replay(self):
        goal = dict(kind="first_order_consequence", axioms=["forall x. f(f(f(f(f(f(x))))))=x"],
                    goal="forall x. exists y. f(y)=x")
        self.assertEqual(engine.research(goal, budget=100000)["status"], "open")
        spec = dict(statement="If f^6 is the identity, is f onto?", goal=goal,
                    gaps=[dict(id="preimage", question="Construct a preimage for every output.")])
        result = invoke("RESEARCH", dict(spec=spec, budget=100000))
        self.assertEqual(result["status"], "typed_proof")
        self.assertLessEqual(result["work"], 100000)
        self.assertEqual(len(result["direction"]["intermediate_claims"]), 2)
        cp = result["checkpoint"]
        with patch.object(engine, "research", side_effect=AssertionError):
            self.assertTrue(replay(spec, cp)["accepted"])
        c = cp["events"][-1]["certificate"]
        self.assertTrue(invoke("VERIFY", dict(prism=goal, certificate=c))["accepted"])
        c["receipt"]["steps"].pop()
        self.assertFalse(replay(spec, cp)["accepted"])


class HostBoundary(TestCase):
    def test_mission_resume_isolation_and_replay(self):
        with TemporaryDirectory() as root:
            query = dict(mission="independent", engine="inquiry")
            r = invoke("RESEARCH", query | dict(spec=SPEC, proposals=[idea("private", sign(1))]), root)
            self.assertNotIn("checkpoint", r)
            with patch.object(engine, "research", side_effect=AssertionError):
                blind = invoke("STATUS", query | dict(blind=True), root)
                self.assertEqual(set(blind), {"statement", "gap", "task"})
                self.assertNotIn("private", str(blind))
            full = invoke("STATUS", query | dict(detail="full"), root)
            self.assertTrue(invoke("PRISM INQUIRY VERIFY", dict(spec=SPEC,checkpoint=full["checkpoint"]),root)["accepted"])
            z = invoke("RESUME", query | dict(budget=99999), root)
            self.assertEqual(z["work"], 0)
            self.assertEqual(r["revision"], z["revision"])
            with self.assertRaises(ValueError):
                invoke("RESEARCH", query | dict(spec=SPEC | dict(statement="New goal")), root)
            with self.assertRaises(ValueError):
                invoke("RESEARCH", query | dict(evaluation=True), root)
            self.assertEqual(invoke("STATUS", dict(engine="prism",mission="independent"),root)["status"], "not_started")

    def test_no_writes_in_evaluation_and_no_implicit_host(self):
        with TemporaryDirectory() as root:
            r = invoke("RESEARCH", dict(spec=SPEC, evaluation=True), root)
            self.assertEqual(r["host_calls"], 0)
            self.assertEqual(list(Path(root).iterdir()), [])
            for bad in (dict(learn=True), dict(budget=True), dict(agents=1),
                        dict(prism=sign(2)), dict(spec=dict(statement="missing gap"))):
                with self.assertRaises((ValueError, PermissionError)):
                    invoke("RESEARCH", dict(spec=SPEC) | bad, root)

    def test_host_diverges_before_observing_prior_answers(self):
        messages = []
        def propose(packet, grant):
            messages.append((packet, grant))
            return [idea("private"), idea("opposition"), PANEL, None][len(messages)-1]
        r = drive(SPEC, propose, budget=1000, turns=4, token_cap=41)
        self.assertEqual(r["host_calls"], 4)
        self.assertNotIn("private", str(messages[1]))
        self.assertNotEqual(messages[0][0]["task"], messages[1][0]["task"])
        self.assertEqual(messages[2][0]["direction"]["stage"], "invent")
        self.assertEqual(messages[3][0]["direction"]["stage"], "extend")
        self.assertEqual(sum(g for _, g in messages), 41)
        self.assertIsNone(r["host_tokens"])
        self.assertEqual(r["stop_reason"], "host_stopped")
        repeat = drive(SPEC, lambda packet, grant: idea("again"), budget=50, turns=10, token_cap=400)
        self.assertEqual(repeat["stop_reason"], "repeated_proposal")
        self.assertEqual(repeat["host_calls"], 3)

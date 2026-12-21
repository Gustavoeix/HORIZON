"""Contract tests for exact PRAXIS routing, composition and replay."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from frontier.backend_portfolio import invoke_portfolio,replay_portfolio

GCD=dict(operation="polynomial_gcd", a=[-1,0,1], b=[1,-2,1])
FOLD=dict(operation="polynomial_common_gcd",polynomials=[[-2,1,1],[-3,2,1],[-4,3,1]],allowed_backends=["sympy"])

class Portfolio(TestCase):
    def test_live_fold_and_original_scope_replay(self):
        r=invoke_portfolio(FOLD)
        self.assertEqual(r["status"],"verified",r)
        self.assertEqual(r["evidence"],{"coefficients":["-1","1"]})
        self.assertEqual(len(r["receipt"]["steps"]),2)
        self.assertTrue(replay_portfolio(FOLD,r["receipt"]))
        self.assertEqual(invoke_portfolio(dict(FOLD,backend="replay",receipt=r["receipt"]))["status"],"verified")
        altered=deepcopy(FOLD); altered["polynomials"][1][0]+=1
        self.assertFalse(replay_portfolio(altered,r["receipt"]))
        bad=deepcopy(r["receipt"]); bad["steps"][0]["checked"][0]["evidence"]["coefficients"]=["2","1"]
        self.assertFalse(replay_portfolio(FOLD,bad))

    def test_compound_attempt_budget_never_counts_prefix_as_solution(self):
        r=invoke_portfolio(dict(FOLD,max_attempts=1))
        self.assertEqual(r["status"],"open")
        self.assertEqual(r["closed_steps"],1)
        self.assertNotIn("evidence",r)

    def test_mathematically_wrong_backend_result_fails_closed(self):
        with patch("frontier.backend_portfolio.invoke_backend",return_value={
            "status":"verified","evidence":{"coefficients":["33","1"]}
        }):
            r=invoke_portfolio(GCD)
        self.assertEqual(r["status"],"conflict")
        self.assertNotIn("receipt",r)

    def test_two_backends_are_needed_instead_of_two_names_for_same_engine(self):
        with self.assertRaises(ValueError):
            invoke_portfolio(dict(GCD,backend="portfolio",allowed_backends=["flint","python-flint"]))
        r=invoke_portfolio(dict(GCD,backend="portfolio",allowed_backends=["sympy"]))
        self.assertEqual(r["status"],"open")
        self.assertNotIn("evidence",r)

    def test_existential_witnesses_may_differ_in_unit_quorum(self):
        d=dict(operation="bounded_linear_witness",lower=[0,0],upper=[2,2],rows=[["eq",[1,1],2]],backend="portfolio")
        with patch("frontier.backend_portfolio.invoke_backend",side_effect=[
            {"status":"verified","evidence":{"assignment":[0,2]}},
            {"status":"verified","evidence":{"assignment":[2,0]}},
        ]):
            r=invoke_portfolio(d)
        self.assertEqual(r["status"],"verified")
        self.assertTrue(replay_portfolio(d,r["receipt"]))
        fake=deepcopy(r["receipt"])
        fake["steps"][0]["checked"][1]["backend"]=fake["steps"][0]["checked"][0]["backend"]
        self.assertFalse(replay_portfolio(d,fake))

    def test_unit_unavailable_first_path_on_native_fallback(self):
        with patch("frontier.backend_portfolio.invoke_backend",side_effect=[
            {"status":"unavailable"},{"status":"verified","evidence":{"coefficients":["-1","1"]}}
        ]):
            r=invoke_portfolio(GCD)
        self.assertEqual(r["status"],"verified")
        self.assertEqual([a["status"] for a in r["attempts"]],["unavailable","verified"])


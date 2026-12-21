import copy
import itertools
import random
import unittest

from logos.premise_minimization import solve, verify


class PremiseAudit(unittest.TestCase):
    def test_positive_and_corruption(self):
        t = {"facts":["a","b","irrelevant"], "rules":[{"if":["a","b"],"then":"c"},
              {"if":["c"],"then":"goal"}], "goal":"goal"}
        r = solve(t)
        self.assertEqual(r["certificate"]["retained"], ["a","b"])
        self.assertEqual(verify(t, r["certificate"]), "proved")
        c = copy.deepcopy(r["certificate"])
        c["deletions"]["a"].append("a")
        self.assertEqual(verify(t,c), "rejected")
        self.assertEqual(solve(t, budget=1)["status"], "open")

    def test_counterfactual_models_against_truth_tables(self):
        a = "abcd"
        rng = random.Random(19)
        for _ in range(65):
            facts = rng.sample(list(a),rng.randrange(5))
            rules = [{"if":rng.sample(list(a),rng.randrange(3)), "then":rng.choice(a)} for _ in range(8)]
            t = dict(facts=facts,rules=rules,goal="d")
            r = solve(t)
            def entails(bases):
                models = ({x for x, yes in zip(a,bits) if yes} for bits in itertools.product([0,1],repeat=4))
                return all("d" in m or not set(bases) <= m or any(set(q["if"]) <= m and q["then"] not in m for q in rules) for m in models)
            self.assertEqual(r["status"]=="proved", entails(facts))
            if r["status"]=="proved":
                kept=r["certificate"]["retained"]
                self.assertTrue(entails(kept))
                self.assertTrue(all(not entails(set(kept)-{x}) for x in kept))

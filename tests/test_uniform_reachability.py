import json
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from frontier.forge import engine
from horizon.harness import invoke


def move(g, d):
    return dict(guard=list(g), delta=list(d))


def problem(*moves):
    return dict(kind="uniform_reachability", moves=list(moves))


P = json.loads((Path(__file__).parents[1] / "examples/prism-reachability.json").read_text())["prism"]


class Reachability(TestCase):
    def test_a_policy_is_sufficient_even_if_one_can_run_forever(self):
        result = engine.research(P, budget=50)
        self.assertEqual(result["status"], "verified")
        c = result["certificate"]
        self.assertEqual(c["receipt"]["macros"], [dict(axis=0, word=[0, 1]), dict(axis=1, word=[2])])
        with patch("frontier.forge.reachability.discover", side_effect=AssertionError):
            self.assertTrue(engine.verify(P, c)["accepted"])
        self.assertTrue(invoke("VERIFY", dict(prism=P, certificate=c))["accepted"])
        # Independent finite controls execute the actual strategy on residuals.
        for start in product(range(6), repeat=2):
            x = list(start)
            for macro in reversed(c["receipt"]["macros"]):
                for _ in range(x[macro["axis"]]):
                    for j in macro["word"]:
                        m = P["moves"][j]
                        self.assertTrue(all(a >= b for a, b in zip(x, m["guard"])))
                        x = [a + b for a, b in zip(x, m["delta"])]
            self.assertEqual(x, [0, 0])

    def test_disabled_non_decreasing_and_corrupted_words(self):
        cert = engine.research(P)["certificate"]
        for word in ([1], [0], [0, 0, 1], [False, 1], [0, -1], [], [0] * 33):
            c = deepcopy(cert)
            c["receipt"]["macros"][0]["word"] = word
            self.assertFalse(engine.verify(P, c)["accepted"])
        for index in (0, False, 2):
            c = deepcopy(cert)
            c["receipt"]["macros"][1]["axis"] = index
            self.assertFalse(engine.verify(P, c)["accepted"])
        changed = deepcopy(P)
        changed["moves"][0]["guard"][0] += 1
        self.assertFalse(engine.verify(changed, cert)["accepted"])

    def test_negative_trap_and_guard_against_unsound_obstructions(self):
        cycle = problem(move([1, 0], [-1, 1]), move([0, 1], [1, -1]))
        r = engine.research(cycle)
        self.assertEqual(r["status"], "refuted")
        self.assertEqual(r["replay"]["counterexample"], [1, 0])
        c = r["certificate"]
        for trap in ([], [0], [1], [False, 1], [0, 0], [0, 2]):
            fake = deepcopy(c)
            fake["receipt"]["trap"] = trap
            self.assertFalse(engine.verify(cycle, fake)["accepted"])

    def test_budget_and_unresolved_are_not_refutations(self):
        for budget in range(15):
            r = engine.research(P, budget=budget)
            self.assertLessEqual(r["work"], budget)
            self.assertIn(r["status"], ("open", "verified"))
        # Losing the positive-support invariant does not prove reachability.
        unresolved = problem(move([2, 0], [-2, 0]), move([0, 1], [0, -1]))
        self.assertEqual(engine.research(unresolved, ablate=["laboratory"])["status"], "open")
        improved = engine.research(unresolved)
        self.assertEqual(improved["status"], "refuted")
        self.assertEqual(engine.verify(unresolved,improved["certificate"])["counterexample"], [1,0])
        for p in (problem(), problem(move([0], [-1])), problem(move([True], [-1])),
                  problem(move([1, 0], [1])), P | {"target": [1, 0]}):
            self.assertEqual(engine.research(p)["status"], "open")

    def test_exhaustive_small_independent_oracle(self):
        # For mass-nonincreasing moves the orbits of the two unit vectors
        # stay inside this three-element set. Compute backwards closure.
        states = [(0, 0), (1, 0), (0, 1)]
        rules = [move(x, [b-a for a,b in zip(x,y)]) for x in states[1:] for y in states if y != x]
        for n in range(1, len(rules)+1):
            for subset in combinations(rules, n):
                reach = {(0, 0)}
                for _ in range(2):
                    reach.update(tuple(m["guard"]) for m in subset if
                                 tuple(a+b for a,b in zip(m["guard"],m["delta"])) in reach)
                p = problem(*subset)
                r = engine.research(p)
                self.assertEqual(r["status"], "verified" if len(reach) == 3 else "refuted")
                self.assertTrue(engine.verify(p, r["certificate"])["accepted"])

    def test_compact_receipt_and_global_direction(self):
        with TemporaryDirectory() as root:
            out = invoke("APEX", dict(prism=P), root)
            self.assertEqual(out["insight"]["decision"], "unit_reductions")
            self.assertTrue(invoke("APEX REPLAY", dict(receipt=out["receipt"],
                            expected_insight=out["insight"]), root)["accepted"])
        spec = dict(statement="Can every state reach zero?", goal=P,
                    gaps=[dict(id="termination", question="Find a terminating strategy.")])
        r = invoke("RESEARCH", dict(spec=spec))
        self.assertEqual(r["status"], "typed_proof")
        self.assertEqual(r["text_status"], "open")
        self.assertEqual(r["direction"]["strategy"]["macros"], out["insight"]["macros"])

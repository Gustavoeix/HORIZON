"""Proof-theoretic controls for the bounded sequent search."""
from itertools import product
import json
import unittest

from logos.aporia import evaluate
from logos.morphe import read
from logos.search import _domain, check, explore, moves


class SearchScope(unittest.TestCase):
    def solve(self, s, limit=100):
        r = explore(s, dict(algorithm="astar"), limit)
        self.assertTrue(check(s, json.loads(json.dumps(r))), r)
        return r

    def test_composes_two_universal_instances(self):
        def implication(p, q):
            return ["forall", "x", "Point", ["implies", [p, "x"], [q, "x"]]]

        s = read(dict(
            objects={"a": "Point"},
            signature={p: ["Point", "Bool"] for p in ("P", "Q", "R")},
            context=[implication("P", "Q"), implication("Q", "R"), ["P", "a"]],
            goal=["R", "a"],
        ))
        r = self.solve(s)
        self.assertEqual(sum(isinstance(rule, list) and rule[0] == "forall_elim"
                             for rule, _ in r["path"]), 2)

    def test_exists_witness_must_be_typed_and_must_not_escape_a_binder(self):
        goal = ["exists", "x", "Point", ["P", "x"]]
        context = [["forall", "b", "Point", ["P", "b"]]]
        d = dict(objects={"b": "Other"}, signature={"P": ["Point", "Bool"]},
                 goal=goal, context=context)
        s = read(d)
        self.assertFalse(check(s, explore(s, {}, 10)))
        self.assertFalse(list(moves(((s.gamma, s.G[0]),), _domain(s))))

        s = read(dict(d, objects={"b": "Point"}))
        r = self.solve(s)
        self.assertTrue(any(isinstance(rule, list) and rule[0] == "exists_intro"
                            for rule, _ in r["path"]))
        forged = json.loads(json.dumps(r))
        next(step for step in forged["path"] if isinstance(step[0], list)
             and step[0][0] == "exists_intro")[0][1] = "undeclared"
        self.assertFalse(check(s, forged))

    def test_universal_substitution_avoids_capture(self):
        s = read(dict(
            objects={"a": "Point"}, signature={"R": ["Point", "Point", "Bool"]},
            context=[["forall", "x", "Point", ["exists", "a", "Point", ["R", "x", "a"]]]],
            goal=["exists", "w", "Point", ["R", "a", "w"]],
        ))
        r = self.solve(s)
        self.assertEqual(len(r["path"]), 2)
        instance = r["path"][0][1][0][0][-1]
        self.assertNotEqual(instance[1], "a")  # free a was not captured

    def test_negation_intro_scope_and_truth_table(self):
        s = read(dict(objects={"p": "Bool", "q": "Bool"},
                      context=[["implies", "p", "q"], ["not", "q"]],
                      goal=["not", "p"]))
        r = self.solve(s)
        self.assertIn("not_intro", [label for label, _ in r["path"]])

        bad = read(dict(objects={"p": "Bool", "q": "Bool"},
                        context=[["implies", "p", "q"]], goal=["not", "p"]))
        self.assertFalse(check(bad, r))
        current = ((s.gamma, s.G[0]),)

        def semantic_success(state, values):
            return all(not all(evaluate(h, values, {}) for h in c)
                       or evaluate(g, values, {}) for c, g in state)

        for _, nxt in r["path"]:
            for p, q in product((False, True), repeat=2):
                v = {"p": p, "q": q}
                self.assertTrue(not semantic_success(nxt, v)
                                or semantic_success(current, v))
            current = nxt

    def test_mcts_exhausts_dead_states_instead_of_resuming_forever(self):
        s = read(dict(objects={"p": "Bool"}, goal="p"))
        r = explore(s, {"algorithm": "mcts"}, 20)
        self.assertNotIn("cursor", r)
        self.assertNotIn("path", r)
        self.assertEqual(r["spent"], 0)

        s = read(dict(objects={"p": "Bool"}, goal=["or", "p", True]))
        r = explore(s, {"algorithm": "mcts"}, 1)
        self.assertIn("cursor", r)
        r = explore(s, {"algorithm": "mcts"}, 4, json.loads(json.dumps(r["cursor"])))
        self.assertTrue(check(s, r))

    def test_malformed_certificate_is_not_a_proof(self):
        s = read(dict(objects={"p": "Bool"}, goal="p"))
        for r in [None, {}, {"path": None}, {"path": [3]},
                  {"path": [["given/refl", [{}]]]}, {"path": [[]]}]:
            self.assertFalse(check(s, r))

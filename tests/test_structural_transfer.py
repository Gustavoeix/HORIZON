import copy
import json
from unittest import TestCase

from logos.transfer import transfer, verify_transfer


def problem():
    # Pipeline C -> 2 B -> 0 in the source.  In term syntax an F node
    # expands into a strictly larger tree, yet the system terminates.
    return {
        "source": {"kind": "multiset_rewrite", "resources": ["C", "B"], "weights": [3, 1],
                   "rules": [[[1, 0], [0, 2]], [[0, 1], [0, 0]]]},
        "target": {"kind": "term_rewrite", "claim": "strong_normalization",
                   "signature": {"F": 1, "P": 2, "B": 1, "E": 0},
                   "rules": [[["F", "?x"], ["P", ["B", "?x"], ["B", ["E"]]]],
                             [["B", "?x"], "?x"]]},
        "budget": 100,
    }


class PreciseTransfer(TestCase):
    def test_discover_and_replay(self):
        d = problem()
        a = transfer(d)
        self.assertEqual(a["status"], "proved")
        self.assertGreater(a["tried"], 1)
        self.assertTrue(verify_transfer(d, json.loads(json.dumps(a["certificate"]))))
        self.assertEqual(transfer(dict(d, certificate=a["certificate"]))["status"], "proved")
        self.assertGreater(a["target_potential"]["F"], 2*a["target_potential"]["B"])

    def test_bounded_search_not_refutation(self):
        d = problem()
        self.assertEqual(transfer(dict(d, budget=1))["status"], "open")
        self.assertEqual(transfer(d)["status"], "proved")

    def test_context_slack(self):
        d = problem()
        d["target"]["rules"][0][0] = ["B", ["F", "?x"]]
        d["target"]["rules"][0][1] = ["B", d["target"]["rules"][0][1]]
        self.assertTrue(verify_transfer(d, transfer(d)["certificate"]))

    def test_false_bridge_and_mutations(self):
        d = problem()
        a = transfer(d)["certificate"]
        for j in [False, -1, 999]:
            b = copy.deepcopy(a)
            b["source_rule_indices"][1] = j
            self.assertFalse(verify_transfer(d, b))
        b = copy.deepcopy(a)
        b["constructor_images"]["B"] = [0, 0]
        self.assertFalse(verify_transfer(d, b))
        self.assertFalse(verify_transfer(dict(d, bridge=b["constructor_images"]), a))

    def test_cannot_inherit_proof_after_domain_changes(self):
        d = problem()
        a = transfer(d)["certificate"]
        d["target"]["rules"][1] = [["B", "?x"], ["B", "?x"]]
        self.assertFalse(verify_transfer(d,a))
        self.assertEqual(transfer(d)["status"], "open")

    def test_reject_source_without_descent(self):
        d = problem()
        d["source"]["weights"] = [2, 1]
        self.assertEqual(transfer(d)["status"], "open")

    def test_duplicate_and_erased_variables(self):
        for rhs in [["P", "?x", "?x"], ["E"]]:
            d = problem()
            d["target"]["rules"][0][1] = rhs
            self.assertEqual(transfer(d)["status"], "open")

    def test_unsupported_or_non_theorem(self):
        for name, value in [("claim","confluence"), ("kind","modulo_equations")]:
            d = problem()
            d["target"][name] = value
            with self.assertRaises(ValueError):
                transfer(d)
        for replacement in [["B"], ["E","?x"], ["Foo"], "?y"]:
            d = problem()
            d["target"]["rules"][0][1] = replacement
            with self.assertRaises(ValueError):
                transfer(d)

    def test_does_not_assume_nonnegative_relaxation(self):
        d = problem()
        d["source"]["weights"] = [3, -1]
        with self.assertRaises(ValueError):
            transfer(d)

    def test_scope_bound_to_exact_source_target_and_interpretation(self):
        d = problem()
        cert = transfer(d)["certificate"]
        altered = copy.deepcopy(d)
        altered["target"]["rules"].reverse()
        self.assertFalse(verify_transfer(altered, cert))
        altered = copy.deepcopy(d)
        altered["source"]["resources"].reverse()
        self.assertFalse(verify_transfer(altered, cert))
        self.assertEqual(transfer(altered)["status"], "proved")  # a new certificate works
        changed = dict(cert, scope_key="other")
        self.assertFalse(verify_transfer(d, changed))
        with self.assertRaises(ValueError):
            transfer(dict(d, goal=False))
        d["target"]["modulo"] = "AC"
        self.assertFalse(verify_transfer(d, cert))

    def test_step_relation_not_just_vector_difference(self):
        # F -> E has the same attempted difference as 2A -> A but the
        # left side has only one A. Rank descent alone cannot certify this bridge.
        d = {"source":{"kind":"multiset_rewrite","resources":["A"],"weights":[1],
                       "rules":[[[2],[1]]]},
             "target":{"kind":"term_rewrite","signature":{"F":0,"E":0},
                       "rules":[[["F"],["E"]]],"claim":"strong_normalization"},
             "bridge":{"F":[1],"E":[0]}}
        self.assertEqual(transfer(d)["status"], "open")



def compositional_problem():
    # Source C -> B -> 0 decreases 2·#C + #B by one per step.
    # Thus no interpretation by single steps can witness all three rules:
    # the first two imply cost(F)=2, and the third would require cost(F)=1.
    return {
        "source": {"kind": "multiset_rewrite", "resources": ["C", "B"], "weights": [2, 1],
                   "rules": [[[1, 0], [0, 1]], [[0, 1], [0, 0]]]},
        "target": {"kind": "term_rewrite", "claim": "strong_normalization",
                   "signature": {"F":1, "G":1, "E":0},
                   "rules": [[["F", "?x"], ["G", "?x"]],
                             [["G", "?x"], "?x"],
                             [["F", ["E"]], ["E"]]]},
        "budget": 128,
    }


class CompositionalTransfer(TestCase):
    def test_new_capability_exact_certificate(self):
        d = compositional_problem()
        self.assertEqual(transfer(d)["status"], "open")
        a = transfer(dict(d, source_depth=2))
        self.assertEqual(a["status"], "proved")
        self.assertEqual(a["certificate"]["source_paths"], [[0], [1], [0,1]])
        self.assertEqual(a["target_potential"]["F"], 2)
        self.assertTrue(verify_transfer(d,a["certificate"]))
        self.assertEqual(transfer(dict(d, certificate=a["certificate"]))["status"], "proved")

    def test_reject_invalid_composition(self):
        d = compositional_problem()
        c = transfer(dict(d,source_depth=2))["certificate"]
        for paths in [[[0],[1],[]], [[0],[1],[0]], [[0],[1],[1,0]], [[0],[1],[0,1,1]],
                      [[0],[1],[False,1]], [[0],[1],[0,999]], [[0],[1],0]]:
            self.assertFalse(verify_transfer(d,dict(c, source_paths=paths)))

    def test_work_budget_global_and_no_false_refutation(self):
        d = compositional_problem()
        b = transfer(dict(d,source_depth=2,path_budget=1))
        self.assertEqual(b["status"], "open")
        self.assertEqual(b["path_work"], 1)
        self.assertEqual(b["obligation"], "source-path work limit")
        a = transfer(dict(d,source_depth=2))
        b = transfer(dict(d,source_depth=2,path_budget=a["path_work"]))
        self.assertEqual(b["certificate"], a["certificate"])
        for x in [0,9,True]:
            with self.assertRaises(ValueError):
                transfer(dict(d,source_depth=x))


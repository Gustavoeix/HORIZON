"""Regression guards for the frozen release audit, independent of search internals."""
import unittest
from benchmarks.generalization51_audit import (dataset, minimum_lower_bound,
                                               pairs_oracle, universal_grid)


class IndependentWitnessOracleTests(unittest.TestCase):
    def test_frozen_invariant_oracles_reject_coordinate_and_accept_separating_curve(self):
        for row in dataset()['invariants']:
            p = row['packet']
            degree = p['degree']
            self.assertTrue(universal_grid(p, [[1,[0,1]],[-1,[degree,0]]])[0])
            self.assertFalse(universal_grid(p, [[1,[1,0]]])[0])

    def test_finite_terms_minimum_and_perturbation(self):
        synthetic, agreement, disagreement = dataset()['finite_terms']
        self.assertEqual(minimum_lower_bound(synthetic['packet']['algebra']), 4)
        for row,wanted in [(agreement,True),(disagreement,False)]:
            p=row['packet']
            self.assertIs(pairs_oracle(p['left'],p['right'])[0], wanted)


if __name__=='__main__':
    unittest.main()

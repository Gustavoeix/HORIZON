import unittest
from itertools import product
from harness.math_operators.induction import solve, EXAMPLE

class InductionTests(unittest.TestCase):
    def test_fixed_sample(self):
        res=solve(EXAMPLE)
        self.assertEqual(res["least_projected_sample_closure"],[0,1,2])
        self.assertEqual(res["smallest_direct_escape"],EXAMPLE["transitions"][0])
        self.assertEqual(res["candidate_strengthening"],"forall n, forall r: 0 <= r <= n, P(n,r)")
        self.assertFalse(res["proof_credit"])

    def test_conflicting_descent(self):
        d={"initial_ranks":[1],"transitions":[{"before":[2,1],"after":[2,0]}]}
        result=solve(d)
        self.assertEqual(result["status"],"sample_refutes_size_descent")
        self.assertTrue(result["smallest_non_descending_sample"])
        self.assertEqual(result["next_move"],"find a different well-founded measure")

    def test_no_escape_and_invalid(self):
        d={"initial_ranks":[1],"transitions":[{"before":[3,1],"after":[2,1]},{"before":[4,2],"after":[5,2]}]}
        self.assertEqual(solve(d)["status"],"no_observed_escape")
        for invalid in ([1,2],[3,True],[1,-1],[]):
            with self.assertRaises(ValueError):
                solve({"initial_ranks":[1],"transitions":[{"before":invalid,"after":[1,1]}]})

    def test_closure_vs_intersection_all_small_rank_relations(self):
        # Enumerate 511 nonempty relations on ranks {0,1,2}; independent oracle:
        # intersect all supersets of {0} closed under that particular relation.
        ar=list(product(range(3),repeat=2))
        for mask in range(1,1<<len(ar)):
            relation=[(a,b) for i,(a,b) in enumerate(ar) if mask>>i&1]
            expected=set(range(3))
            for subset in range(1,8,2):
                A={i for i in range(3) if subset>>i&1}
                if all(a not in A or b in A for a,b in relation):
                    expected.intersection_update(A)
            tr=[{"before":[4,a],"after":[3,b]} for a,b in relation]
            out=solve({"initial_ranks":[0],"transitions":tr})
            self.assertEqual(set(out["least_projected_sample_closure"]),expected)
            self.assertFalse(out["proof_credit"])

"""Independent black-box audit of the exact, conditional finite induction operator."""
import copy
from fractions import Fraction as Q
import itertools
import unittest
from harness.math_operators import reserve


def split(n, r, overhead="0"):
    # r edges of a star, plus isolated parent vertices when n > r+1.
    vertices = [str(i) for i in range(n)]
    edges = [[vertices[0], vertices[i]] for i in range(1, r+1)]
    return {"vertices": vertices, "edges": edges,
            "children": [[e] for e in edges], "overhead": overhead}


def margins(data, x):
    # Do not duplicate coefficient-solver logic: substitute in the original
    # potential bounds and verify each inequality directly.
    x = Q(x)
    def bound(n):
        return Q(data["slope"])*n - x*Q(data["reserve"][str(n)])
    result = [x]
    for item in data["splits"]:
        n = len(item["vertices"])
        child_sizes = [len({u for edge in part for u in edge}) for part in item["children"]]
        result += [bound(n)] + [bound(k) for k in child_sizes]
        result += [bound(n) - sum(bound(k) for k in child_sizes) - Q(item["overhead"])]
    return result


def feasible(data, x):
    return all(m >= 0 for m in margins(data, x))


def min_by_intersections(data):
    # Closed linear inequalities: a feasible minimum is zero or a root of
    # a margin, including the potential nonnegativity constraints.
    roots = {Q(0)}
    for a, b in zip(margins(data, 0), margins(data, 1)):
        if a != b:
            root = -a/(b-a)
            if root >= 0:
                roots.add(root)
    return next((x for x in sorted(roots) if feasible(data, x)), None)


class ReserveOracleTests(unittest.TestCase):
    def test_scope_and_exact_witness(self):
        model = {"splits": [split(3, 2, "1")], "slope": "1", "reserve": {"2": "1", "3": "1"}}
        before = copy.deepcopy(model)
        ans = reserve.solve(model)
        self.assertEqual(model, before)
        self.assertFalse(ans["proof_credit"])
        self.assertEqual(ans["scope"], "finite_supplied_splits")
        self.assertEqual(ans["status"], "feasible")
        self.assertEqual(Q(ans["coefficient"]), Q(2))
        self.assertEqual(Q(ans["interval"]["lower"]), Q(2))
        self.assertEqual(Q(ans["interval"]["upper"]), Q(2))
        # The unique feasible coefficient is an endpoint, not an open interval.
        for q in ["1999999/1000000", "2000001/1000000"]:
            self.assertEqual(reserve.solve(dict(model, coefficient=q))["status"], "infeasible")

    def test_zero_coefficient_conflict_and_isolates(self):
        model = {"splits": [split(3, 2)], "slope": "1", "reserve": {"2": "1", "3": "2"}}
        self.assertEqual(reserve.solve(model)["status"], "infeasible")
        model = {"splits": [split(5, 2)], "slope": "1", "reserve": {"2": "1", "5": "3"}}
        self.assertTrue(feasible(model, 1))
        self.assertFalse(feasible(model, Q(1001, 1000)))
        for q in ["1", "1001/1000"]:
            self.assertEqual(reserve.solve(dict(model, coefficient=q))["status"]=="feasible", feasible(model,q))

    def test_joint_family_exact_rational_oracle(self):
        for r2,r3,r5,overhead in itertools.product(("0", "1/3", "2"), ("0","1"), ("0","2","7/2"), ("0","1/3")):
            model = {"splits": [split(3, 2, overhead), split(5, 2)], "slope": "2/3",
                     "reserve": {"2":r2, "3":r3, "5":r5}}
            true_min=min_by_intersections(model)
            ans=reserve.solve(model)
            self.assertEqual(ans["status"]=="feasible", true_min is not None, model)
            if true_min is not None:
                self.assertEqual(Q(ans["coefficient"]), true_min, model)
                self.assertTrue(feasible(model, true_min))
            for q in ("0","1/7","1/2","1","3/2","3"):
                self.assertEqual(reserve.solve(dict(model, coefficient=q))["status"]=="feasible", feasible(model,q), (model,q))

    def test_invalid_edge_partition_and_strict_descent(self):
        good=split(3,2)
        same=copy.deepcopy(good)
        same["children"]=[same["edges"]]
        duplicate=copy.deepcopy(good)
        duplicate["children"][1]=[list(reversed(duplicate["edges"][0]))]
        missing=copy.deepcopy(good)
        missing["children"].pop()
        for bad in (same,duplicate,missing):
            with self.assertRaises(ValueError):
                reserve.solve({"splits":[bad],"slope":"1","reserve":{"2":"1","3":"1"}})


if __name__ == "__main__":
    unittest.main()

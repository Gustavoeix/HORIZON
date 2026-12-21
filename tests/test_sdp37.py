import copy
import itertools
import random
import unittest
from fractions import Fraction as F

from logos.sdp37 import contract_digest, solve, verify


def exact(pair):
    return F(*pair) if type(pair) is list else F(pair)


def exhaustive_cut(spec):
    n = spec["vertices"]
    return max(sum(exact(e[2]) if len(e) == 3 else F(1) for e in spec["edges"]
                   if coloring[e[0]] != coloring[e[1]]) for coloring in itertools.product((0, 1), repeat=n))


class SDPCertificates(unittest.TestCase):
    def test_weighted_bipartite_and_isolated_components(self):
        task = {"kind": "maxcut", "vertices": 6, "edges": [[0, 2, [5, 4]], [1, 2, 3], [3, 4, [2, 3]]]}
        out = solve(task)
        self.assertEqual(out["status"], "optimal_sdp")
        self.assertEqual(exact(out["dual_value"]), F(59, 12))
        self.assertEqual(out["primal_value"], out["dual_value"])
        self.assertEqual(out["dual_value"], out["cut_weight"])
        self.assertEqual(out["gap"], [0, 1])
        self.assertTrue(out["cut_optimal"])
        self.assertLess(out["slack_rank"], task["vertices"])
        replay = verify(task, out["certificate"])
        for k in replay:
            self.assertEqual(replay[k], out[k])

    def test_triangle_sdp_and_integral_cut_are_distinct(self):
        graph = {"kind": "maxcut", "vertices": 3, "edges": [[0, 1], [1, 2], [0, 2]]}
        r = solve(graph)
        self.assertEqual(r["status"], "optimal_sdp")
        self.assertEqual(r["gap"], [0, 1])
        self.assertEqual(r["primal_value"], [9, 4])
        self.assertEqual(r["cut_weight"], [2, 1])
        self.assertEqual(r["maxcut_upper_bound"], [2, 1])
        self.assertEqual(r["primal_rank"], 2)
        self.assertEqual(r["slack_rank"], 1)
        self.assertTrue(r["cut_optimal"])
        rational = dict(graph, edges=[[*edge, [1, 2]] for edge in graph["edges"]])
        r = solve(rational)
        self.assertEqual(r["primal_value"], [9, 8])
        self.assertEqual(r["maxcut_upper_bound"], [9, 8])
        self.assertEqual(r["cut_weight"], [1, 1])
        self.assertFalse(r["cut_optimal"])

    def test_cycle_has_exact_bounds_and_honest_remaining_gap(self):
        task = {"kind": "maxcut", "vertices": 5, "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]]}
        r = solve(task)
        self.assertEqual(r["status"], "certified_bounds")
        self.assertEqual(r["gap"], [1, 1])
        self.assertEqual(r["cut_weight"], [4, 1])
        self.assertFalse(r["cut_optimal"])
        self.assertEqual(solve(task, 10)["status"], "open")

    def test_generic_validates_negative_multiplier_and_singular_leading_pivot(self):
        spec = {"kind": "equality_sdp",
                "objective": [[-2, 0], [0, -1]],
                "constraints": [{"matrix": [[1, 0], [0, 1]], "rhs": 1}]}
        I = [[1, 0], [0, 1]]
        cert = {"kind": "rational_sdp_ldl_v1", "contract_sha256": contract_digest(spec),
                "primal": [[0, 0], [0, 1]], "dual": [-1],
                "primal_ldl": {"L": I, "D": [0, 1]},
                "slack_ldl": {"L": I, "D": [1, 0]}}
        r = verify(spec, cert)
        self.assertEqual(r["status"], "optimal_sdp")
        self.assertEqual(r["primal_value"], [-1, 1])
        self.assertEqual(r["primal_rank"], 1)
        self.assertNotIn("cut_weight", r)
        self.assertEqual(solve(spec)["status"], "open")
        self.assertEqual(verify(spec, dict(cert, cut=[1, 1]))["status"], "rejected")

    def test_forged_bounds_indefinite_or_mismatched_data_are_rejected(self):
        spec = {"kind": "maxcut", "vertices": 2, "edges": [[0, 1]]}
        cert = solve(spec)["certificate"]
        for field, value in (("dual", [0, 0]), ("primal", [[1, 2], [2, 1]]),
                             ("primal", [[1, 0], [1, 1]]), ("primal", [[2, -2], [-2, 2]]),
                             ("cut", [True, -1]), ("cut", [2, -2]), ("gap", [0, 1])):
            with self.subTest(field=field, value=value):
                self.assertEqual(verify(spec, dict(cert, **{field:value}))["status"], "rejected")
        for factor, value in (("primal_ldl", {"L":[[1, 0], [2, 1]], "D":[1, -3]}),
                              ("slack_ldl", {"L":[[1, 1], [0, 1]], "D":[1, 0]}),
                              ("slack_ldl", {"L":[[1, 0], [0, 1]], "D":[[1, 4], 0]})):
            self.assertEqual(verify(spec, dict(cert, **{factor:value}))["status"], "rejected")
        changed = dict(spec, edges=[[0, 1, 2]])
        self.assertEqual(verify(changed, cert)["status"], "rejected")
        reminted = copy.deepcopy(cert)
        reminted["contract_sha256"] = contract_digest(changed)
        self.assertEqual(verify(changed, reminted)["status"], "rejected")

    def test_strict_input(self):
        for bad in ([[0, 1, 0]], [[0, 1, 0.5]], [[1, 1]], [[0, 1], [1, 0]], [[0, 1, [1, 0]]]):
            s = {"kind": "maxcut", "vertices": 3, "edges": bad}
            with self.assertRaises(ValueError):
                solve(s)
            self.assertEqual(verify(s, {})["status"], "rejected")

    def test_seeded_simple_weighted_graphs_against_exhaustive_cuts(self):
        rng = random.Random(5037)
        for n in range(1, 7):
            for trial in range(12):
                edges = [[u, v, [rng.randrange(1, 6), rng.randrange(1, 4)]]
                         for u, v in itertools.combinations(range(n), 2) if rng.randrange(2)]
                graph = {"kind": "maxcut", "vertices": n, "edges": edges}
                r = solve(graph)
                with self.subTest(n=n, trial=trial):
                    truth = exhaustive_cut(graph)
                    self.assertTrue(r["valid"])
                    self.assertLessEqual(exact(r["cut_weight"]), truth)
                    self.assertLessEqual(truth, exact(r["maxcut_upper_bound"]))
                    self.assertEqual(exact(r["gap"]), exact(r["dual_value"]) - exact(r["primal_value"]))
                    if r["cut_optimal"]:
                        self.assertEqual(truth, exact(r["cut_weight"]))

    def test_random_exact_schur_witness_against_direct_gram_matrix(self):
        # Real rational Gram matrices: exercise independent verification on
        # nonsymmetric L, unsupported zero pivots and genuinely singular X.
        rng = random.Random(37100)
        for n in range(1, 6):
            # X=A A^T with A=L diag(s), and different nonnegative diagonal S.
            L = [[int(i == j) if j >= i else rng.randrange(-2, 3) for j in range(n)] for i in range(n)]
            d = [rng.randrange(3)**2 for _ in range(n)]
            X = [[sum((L[i][k] * L[j][k] * d[k] for k in range(n)), 0)
                  for j in range(n)] for i in range(n)]
            I = [[int(i == j) for i in range(n)] for j in range(n)]
            # A trace equality fixes the primal value at trace X, with S=0.
            spec = {"kind":"equality_sdp", "objective":I,
                    "constraints":[{"matrix":I,"rhs":sum(X[i][i] for i in range(n))}]}
            cert = {"kind":"rational_sdp_ldl_v1", "contract_sha256":contract_digest(spec),
                    "primal": X, "dual": [1], "primal_ldl":{"L":L,"D":d},
                    "slack_ldl":{"L":I,"D":[0]*n}}
            r = verify(spec, cert)
            self.assertEqual(r["status"], "optimal_sdp")
            self.assertEqual(r["primal_rank"], sum(di > 0 for di in d))

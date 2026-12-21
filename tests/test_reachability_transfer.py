import copy
import json
from itertools import product
from unittest import TestCase

from logos.reachability_transfer import solve, verify


def instance(positive=False):
    # 0->1 and 2->4 falsely look like 0->(label 1)->4 because 1 and 2
    # initially look alike. A longer path exists only in the positive control.
    edges = [[0, 1], [2, 4], [1, 0]]
    if positive:
        edges += [[0, 3], [3, 2]]
    return dict(kind="finite_graph_reachability", vertices=5, edges=edges,
                observation=[0, 1, 1, 3, 4], start=0, target=4)


def baseline(n, edges, start, end):
    reached = {start}
    for _ in range(n):
        reached |= {v for u, v in edges if u in reached}
    return end in reached


class ReachabilityTransfer(TestCase):
    def test_spurious_path_refines_to_inductive_certificate(self):
        d = instance()
        a = solve(d)
        self.assertEqual(a["status"], "refuted")
        self.assertEqual(len(a["obstructions"]), 1)
        o = a["obstructions"][0]
        self.assertEqual(o["abstract_path"], [0, 1, 3])
        self.assertEqual(o["reached"], [1])
        self.assertEqual(o["other_representatives"], [2])
        self.assertEqual(verify(d, json.loads(json.dumps(a["certificate"]))), "refuted")

    def test_spurious_path_does_not_hide_real_longer_path(self):
        d = instance(True)
        a = solve(d)
        self.assertEqual(a["status"], "proved")
        self.assertEqual(a["certificate"]["path"], [0, 3, 2, 4])
        self.assertEqual(a["obstructions"][0]["reason"], "missing concrete edge")
        self.assertEqual(verify(d, a["certificate"]), "proved")

    def test_same_initial_observation_can_be_split(self):
        d = dict(instance(), observation=[0]*5, start=0, target=1)
        a = solve(d)
        self.assertEqual(a["status"], "proved")
        self.assertEqual(a["obstructions"][0]["failed_prefix_end"], 0)
        self.assertEqual(a["certificate"]["path"], [0,1])
        d["target"] = 0
        self.assertEqual(solve(d)["certificate"]["path"], [0])

    def test_budget_unknown_and_deterministic(self):
        d = instance()
        a = solve(d)
        b = solve(d, a["work"]-1)
        self.assertEqual(b["status"], "open")
        self.assertTrue(b["obligations"])
        self.assertNotIn("certificate", b)
        self.assertEqual(a, solve(d, a["work"]))

    def test_adversarial_missing_vertex_or_bad_edge(self):
        d = instance()
        c = solve(d)["certificate"]
        altered = copy.deepcopy(d)
        altered["edges"].append([0,4])
        self.assertEqual(verify(altered, c), "rejected")
        wrong = dict(c, inductive_blocks=[c["fiber"][0]])
        self.assertEqual(verify(d, wrong), "rejected")  # drops reachable vertex 1
        self.assertEqual(verify(d, dict(c, fiber=c["fiber"][:-1])), "rejected")
        self.assertEqual(verify(d, dict(c, inductive_blocks=[True])), "rejected")
        with self.assertRaises(ValueError):
            solve(dict(d, observation=[0]*4))
        with self.assertRaises(ValueError):
            solve(dict(d, edges=[[0,True]]))

    def test_bad_witness_cannot_convert_observation_into_path(self):
        d = instance(True)
        c = solve(d)["certificate"]
        self.assertEqual(verify(d, dict(c, path=[0,1,4])), "rejected")
        self.assertEqual(verify(d, dict(c, path=[0,False,4])), "rejected")
        self.assertEqual(verify(d, dict(c, path=[4,2,3,0])), "rejected")

    def test_exhaustive_three_vertex_observation_partitions(self):
        universe = [(i,j) for i in range(3) for j in range(3) if i!=j]
        obs = ([0,0,0], [0,0,1], [0,1,0], [0,1,1], [0,1,2])
        for flags in product((0,1), repeat=len(universe)):
            edges = [list(edge) for take,edge in zip(flags,universe,strict=True) if take]
            for seen in obs:
                for u,v in product(range(3), repeat=2):
                    d = dict(kind="finite_graph_reachability", vertices=3,
                             edges=edges, observation=seen, start=u, target=v)
                    r = solve(d)
                    expected = "proved" if baseline(3, edges, u, v) else "refuted"
                    self.assertEqual(r["status"], expected, (edges,seen,u,v))
                    self.assertEqual(verify(d, r["certificate"]), expected)


"""Acceptance tests for the frozen graph-action benchmark."""
from copy import deepcopy
from unittest import TestCase

from benchmarks.research35_controls import (
    BUDGETS, PROTOCOL_SHA256, REPEATS, _digest, direct_orbits, fixtures, protocol, report
)


class Research35Controls(TestCase):
    def test_frozen_protocol_and_independent_oracle(self):
        self.assertEqual(_digest(protocol()), PROTOCOL_SHA256)
        cases = fixtures()
        self.assertEqual(len(cases), 11)
        self.assertEqual(len({_digest(x["spec"]) for x in cases}), len(cases))
        counts = {}
        for c in cases:
            result = direct_orbits(c["spec"], 1_000_000)
            counts[c["id"]] = result.get("orbit_count")
        self.assertEqual(counts, {
            "dihedral_odd_cycle_independent_quota": 3,
            "dihedral_even_cycle_proper_quota": 5,
            "wreath_three_edges_proper": 10,
            "octahedral_cube_independent": 6,
            "dihedral_square_grid_independent_quota": 3,
            "bipartite_color_orbits_part_permutations": 18,
            "odd_wheel_zero_three_colorings": 0,
            "reflected_path_three_proper": 192,
            "ladder_independent_quota": 5,
            "asymmetric_action_rejected": None,
            "bounded_engine_group_cap": 6,
        })

    def test_orbit_relabeling_and_budget_bound(self):
        d = deepcopy(fixtures()[0]["spec"])
        n = d["vertices"]
        p = [0,2,4,6,8,1,3,5,7]
        inverse = [p.index(v) for v in range(n)]
        d["edges"] = sorted(sorted([p[u],p[v]]) for u,v in d["edges"])
        d["generators"] = [[p[g[inverse[i]]] for i in range(n)] for g in d["generators"]]
        self.assertEqual(direct_orbits(d, 4096)["orbit_count"], 3)
        self.assertEqual(direct_orbits(d,1), {"status":"open","work":1})

    def test_paired_run_checks_real_public_proofs_and_never_fakes_host_usage(self):
        r = report()
        self.assertEqual(len(r["rows"]), len(fixtures())*len(BUDGETS)*REPEATS*2)
        self.assertEqual(r["host_use"]["provider_calls"], 0)
        self.assertIsNone(r["host_use"]["provider_tokens"])
        self.assertTrue(all(r["controls"].values()))
        self.assertFalse(any(x["false_verdict"] for x in r["rows"]))
        self.assertFalse(any(x["status"] == "timeout" for x in r["rows"]))
        larger = [x for x in r["summary"] if x["budget"] == BUDGETS[-1]]
        self.assertEqual([x["accepted"] for x in larger], [18,18])
        cap = [x for x in r["rows"] if x["role"] == "engine_bound"
               and x["arm"]=="frontier_fixed_point_quotient"]
        self.assertTrue(cap)
        self.assertTrue(all(x["status"]=="open" and x["count"] is None for x in cap))

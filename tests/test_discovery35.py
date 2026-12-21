import copy
from itertools import combinations, permutations
from random import Random
import unittest

from logos.discovery35 import (
    repair_separator_cycles, solve, verify,
    verify_separator_cycles, verify_separator_repair,
)


def pairing_fixture():
    return {
        "vertices":8, "separator":[0,1,2,3], "left":[4,5],
        "edges":[[a,b] for a in range(4) for b in (4,5)]
                + [[0,6],[1,6],[2,7],[3,7]],
    }


def repair_fixture():
    return {
        "vertices":6,"separator":[0,3],"left":[1,2],
        "edges":[[0,1],[1,2],[3,4],[4,5],[5,0]],
    }


def plain_count(s):
    """Independent whole-graph cycle enumeration, with no separators."""
    n=s["vertices"]; edges={tuple(sorted(e)) for e in s["edges"]}
    total=0
    for order in permutations(range(1,n)):
        if order[0]>order[-1]:
            continue
        prefix=(0,)+order; suffix=order+(0,)
        if all(tuple(sorted((a,b))) in edges for a,b in zip(prefix,suffix)):
            total+=1
    return total


class SeparatorCycleTests(unittest.TestCase):
    def test_same_degrees_different_pairings(self):
        s=pairing_fixture()
        r=solve(s)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(r["count"],4)
        self.assertEqual(verify(s,r["certificate"]),"proved")
        profiles=[p for p in r["certificate"]["left_profiles"] if p["degrees"]==[1]*4]
        self.assertEqual(len(profiles),3)
        self.assertEqual([p["count"] for p in profiles],[2,2,2])
        x=r["obstructions"]["example"]
        self.assertEqual(x["premature_components"],[[0,1],[2,3]])

    def test_degree_compatible_but_globally_impossible(self):
        s=pairing_fixture()
        s["edges"]=[[0,4],[1,4],[2,5],[3,5]]+s["edges"][-4:]
        r=solve(s)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(r["count"],0)
        self.assertEqual(r["obstructions"]["degree_conflicts"],0)
        self.assertEqual(r["obstructions"]["connectivity_conflicts"],1)
        self.assertIsNone(r["construction"])

    def test_certificate_scope_and_complete_tables(self):
        s=pairing_fixture(); c=solve(s)["certificate"]
        self.assertEqual(verify(s,c|{"count":2}),"open")
        self.assertFalse(verify_separator_cycles(s,c|{"left_profiles":[]})["valid"])
        self.assertFalse(verify_separator_cycles(s|{"edges":s["edges"][:-1]},c)["valid"])
        bad=copy.deepcopy(c)
        bad["left_profiles"][6]["pairs"]=[[0,2],[1,3]]
        self.assertFalse(verify_separator_cycles(s,bad)["valid"])
        bad=copy.deepcopy(c)
        bad["left_profiles"][0]["count"]+=1
        self.assertFalse(verify_separator_cycles(s,bad)["valid"])

    def test_counterfactual_requires_original_obstruction_and_new_cycle(self):
        s=repair_fixture()
        r=repair_separator_cycles(s,max_trials=8)
        e=r["evidence"]
        self.assertEqual(r["minimum_added_edges"],1)
        self.assertEqual(e["added"],[2,3])
        self.assertTrue(verify_separator_repair(s,e)["valid"])
        self.assertFalse(verify_separator_repair(s,e|{"added":[1,2]})["valid"])
        self.assertFalse(verify_separator_repair(s,e|{"added":[2,4]})["valid"])
        self.assertFalse(verify_separator_repair(s,e|{"base":e["repair"]})["valid"])

    def test_separator_edges_are_assigned_once(self):
        s={"vertices":5,"separator":[0,2],"left":[1],
           "edges":[[0,1],[1,2],[2,3],[3,4],[4,0],[0,2]]}
        self.assertEqual(solve(s)["count"],1)

    def test_work_bound_and_bad_input_are_not_obstructions(self):
        s=pairing_fixture()
        r=solve(s,budget=1)
        self.assertEqual(r["status"],"open")
        self.assertNotIn("certificate",r)
        with self.assertRaises(ValueError):
            solve(s|{"edges":s["edges"]+[[4,6]]})
        with self.assertRaises(ValueError):
            solve(s|{"left":[4,4]})
        with self.assertRaises(ValueError):
            solve(s|{"vertices":True})

    def test_independent_global_oracle(self):
        rng=Random(3463117)
        graphs=0
        for n in range(4,9):
            for trial in range(18):
                S=list(range(1+trial%min(4,n-2)))
                L=[len(S)]
                R=set(range(len(S)+1,n))
                s={"vertices":n,"separator":S,"left":L,
                   "edges":[[a,b] for a,b in combinations(range(n),2)
                            if not (a in L and b in R) and rng.randrange(4)<=trial%4]}
                r=solve(s)
                expected=plain_count(s)
                self.assertEqual(r["status"],"proved")
                self.assertEqual(r["count"],expected,(s,r,expected))
                graphs+=1
        self.assertEqual(graphs,90)

class InferredSeparatorTests(unittest.TestCase):
    def test_graph_only_cycle_and_checked_candidate(self):
        from logos.discovery35 import infer_separator_cycles, verify_inferred_separator
        g={"vertices":6,"edges":[[i,(i+1)%6] for i in range(6)]}
        r=infer_separator_cycles(g)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(r["count"],plain_count(g))
        self.assertEqual(len(r["proposed_separator"]),2)
        cert=r["certificate"]
        self.assertTrue(verify_inferred_separator(g,cert)["valid"])
        forged=copy.deepcopy(cert)
        forged["specification"]["edges"].pop()
        self.assertFalse(verify_inferred_separator(g,forged)["valid"])

    def test_explicit_caps_keep_dense_graph_open(self):
        from logos.discovery35 import infer_separator_cycles
        g={"vertices":6,"edges":[list(e) for e in combinations(range(6),2)]}
        r=infer_separator_cycles(g,max_probes=2)
        self.assertEqual(r["status"],"open")
        self.assertEqual(r["probes"],2)
        self.assertNotIn("certificate",r)
        self.assertGreater(plain_count(g),0)
        self.assertEqual(infer_separator_cycles(g,budget=0)["status"],"open")

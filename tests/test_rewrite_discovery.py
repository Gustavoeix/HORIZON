import copy
import unittest

from logos.rewrite_discovery import analyze_rewrite, execute_normalizer, verify_rewrite


def spec(*pairs):
    return {
        "dimension":len(pairs[0][0]),
        "rules":[dict(consume=list(a),produce=list(b)) for a,b in pairs]
    }


def resource_rewrite():
    return spec(
        ((1,0,0),(0,2,0)),
        ((0,2,0),(0,0,1)),
        ((1,0,0),(0,0,1)),
    )


class RewriteDiscovery(unittest.TestCase):
    def test_confluent_recursive_normalizer_with_decreasing_potential(self):
        d=resource_rewrite()
        result=analyze_rewrite(d)
        cert=result["certificate"]
        self.assertEqual(result["audit"]["termination"],"proved")
        self.assertEqual(result["audit"]["confluence"],"proved")
        self.assertEqual(result["audit"]["linear_invariants"],"basis")
        self.assertIn([2,1,2], cert["invariants"])
        self.assertEqual(len(cert["joins"]),3)
        self.assertTrue(result["rank_refinements"])
        for row in result["rank_refinements"]:
            r=d["rules"][row["rule"]]
            self.assertEqual(row["change"],
                sum(q*(p-c) for q,p,c in zip(row["weights"],r["produce"],r["consume"])))
            self.assertGreaterEqual(row["change"],0)
        executed=execute_normalizer(d,cert,[9,1,2])
        self.assertEqual(executed["status"],"normal_form")
        self.assertEqual(executed["state"],[0,1,11])

    def test_terminal_counterexample(self):
        d=spec(((1,0,0),(0,1,0)),((1,0,0),(0,0,1)))
        out=analyze_rewrite(d)
        a=out["audit"]
        self.assertTrue(a["valid"])
        self.assertEqual(a["termination"],"proved")
        self.assertEqual(a["confluence"],"refuted")
        cert=copy.deepcopy(out["certificate"])
        # Incorrectly declaring the two normal forms a join cannot pass.
        cert["joins"].append(cert["counterexample"])
        cert["counterexample"]=None
        self.assertFalse(verify_rewrite(d,cert)["valid"])

    def test_false_counterexample_ranking_and_law_fail(self):
        d=resource_rewrite()
        cert=analyze_rewrite(d)["certificate"]
        for patch in ({"ranking":[1,1,1]}, {"invariants":[[1,1,1]]},
                      {"program":None}, {"counterexample":[0,1,[],[]]}):
            with self.subTest(patch=patch):
                self.assertFalse(verify_rewrite(d,cert|patch)["valid"])
        bad=copy.deepcopy(cert)
        bad["joins"][0][2].append(666)
        self.assertFalse(verify_rewrite(d,bad)["valid"])
        self.assertFalse(verify_rewrite(spec(((1,0,0),(0,0,1))),cert)["valid"])
        with self.assertRaises(ValueError):
            execute_normalizer(d,cert|{"ranking":[1,1,1]},[1,0,0])

    def test_omitted_joins_do_not_prove_order_independence(self):
        d=resource_rewrite()
        cert=analyze_rewrite(d)["certificate"]
        a=verify_rewrite(d, cert|{"joins":[]})
        self.assertTrue(a["valid"])
        self.assertEqual(a["termination"],"proved")
        self.assertEqual(a["confluence"],"open")
        self.assertEqual(verify_rewrite(d,cert,budget=1)["reason"],"replay budget")

    def test_bound_not_a_refutation(self):
        d=resource_rewrite()
        result=analyze_rewrite(d,max_weight=1)
        self.assertEqual(result["audit"]["termination"],"open")
        self.assertEqual(result["audit"]["confluence"],"open")
        self.assertIsNone(result["certificate"]["program"])
        self.assertIsNone(result["certificate"]["counterexample"])
        self.assertEqual(result["audit"]["linear_invariants"],"basis")
        r=analyze_rewrite(d,budget=1)
        self.assertEqual(r["audit"]["termination"],"open")
        self.assertEqual(r["obstruction"],"search budget")

    def test_prefix_and_resume(self):
        d=resource_rewrite()
        c=analyze_rewrite(d)["certificate"]
        a=execute_normalizer(d,c,[2,0,0],max_steps=1)
        self.assertEqual(a["status"],"suspended")
        b=execute_normalizer(d,c,a["state"])
        t=execute_normalizer(d,c,[2,0,0])
        self.assertEqual(a["trace"]+b["trace"],t["trace"])
        self.assertEqual(b["state"],[0,0,2])
        self.assertEqual(b["status"],"normal_form")

    def test_cannot_silently_widen_rule_language(self):
        d=resource_rewrite()
        with self.assertRaises(ValueError):
            analyze_rewrite(d|{"guards":[]})
        with self.assertRaises(ValueError):
            analyze_rewrite(spec(((True,0),(0,1))))
        with self.assertRaises(ValueError):
            analyze_rewrite(d,max_weight=True)
        with self.assertRaises(ValueError):
            execute_normalizer(d,analyze_rewrite(d)["certificate"],[-1,0,0])

    def test_every_path_has_same_terminal_in_finite_controls(self):
        from itertools import product
        from functools import lru_cache
        d=resource_rewrite()
        c=analyze_rewrite(d)["certificate"]

        @lru_cache(None)
        def terminals(marking):
            result=set()
            for r in d["rules"]:
                if all(m >= v for m,v in zip(marking,r["consume"])):
                    end=tuple(m-v+w for m,v,w in zip(marking,r["consume"],r["produce"]))
                    result.update(terminals(end))
            return frozenset(result or [marking])

        for m in product(range(5),repeat=3):
            executed=execute_normalizer(d,c,list(m))
            self.assertEqual(terminals(m),{tuple(executed["state"])})

class ConservationObstruction(unittest.TestCase):
    def test_direct_checked_lemma_without_a_termination_claim(self):
        from logos.rewrite_discovery import (
            find_conservation_obstruction, verify_conservation_obstruction,
        )
        # Reversible swap has an infinite firing path; total mass still separates.
        d=spec(((1,0),(0,1)),((0,1),(1,0)))
        result=find_conservation_obstruction(d,[3,4],[1,3])
        self.assertEqual(result["status"],"unreachable")
        ev=result["evidence"]
        self.assertTrue(verify_conservation_obstruction(d,[3,4],[1,3],ev))
        self.assertFalse(verify_conservation_obstruction(d,[3,4],[1,6],ev))
        self.assertFalse(verify_conservation_obstruction(d,[3,4],[1,3],ev|{"law":[1,0]}))
        self.assertFalse(verify_conservation_obstruction(d,[3,4],[1,3],ev|{"values":[7,5]}))
        self.assertFalse(verify_conservation_obstruction(
            spec(((1,0),(0,1)),((0,1),(1,1))),[3,4],[1,3],ev))

    def test_equal_values_are_not_evidence_of_reachability(self):
        from logos.rewrite_discovery import find_conservation_obstruction
        d=resource_rewrite()
        # Reverse direction from an irreducible marking is genuinely impossible,
        # but a mass invariant alone sees no difference and must not decide it.
        self.assertEqual(find_conservation_obstruction(d,[0,0,1],[1,0,0])["status"],"open")
        self.assertEqual(find_conservation_obstruction(d,[0,0,1],[2,0,0],budget=0)["status"],"open")

class RewriteHarnessIntegration(unittest.TestCase):
    def test_user_entry_point(self):
        from frontier.harness import invoke
        d=resource_rewrite()
        r=invoke("FRONTIER HEURESIS", {"rewrite_spec":d})
        c=r["certificate"]
        a=invoke("FRONTIER VERIFY", {"rewrite_spec":d,"certificate":c})
        self.assertEqual(a["confluence"],"proved")
        q=invoke("FRONTIER NORMALIZE", {"rewrite_spec":d,"certificate":c,"initial":[9,1,2]})
        self.assertEqual(q["state"],[0,1,11])
        self.assertEqual(q["status"],"normal_form")

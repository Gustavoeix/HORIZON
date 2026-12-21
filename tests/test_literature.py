from unittest import TestCase

from frontier.harness import invoke
from logos.literature import root_balance, screen


def four_cycles(orders="all",conclusion="sqrt_order",**fields):
    return dict(family="c4_supersaturation",
                scope={**dict(orders=orders,quantifier="asymptotic",excess=[1,1]),**fields},
                conclusion=conclusion)


def two_power(**fields):
    return dict(family="power_two_cycles",conclusion="power_of_two_cycle",
                scope={**dict(min_degree=3,max_order=None,forbidden_induced_path_order=None),**fields})


def roles(result):
    return {r["card_id"]:r["role"] for r in result["matches"]}


class Literature(TestCase):
    def test_reported_refutation_is_not_a_verdict(self):
        direct=four_cycles()
        r=invoke("FRONTIER LITERATURE",dict(claim=direct))
        self.assertEqual(r["status"],"screened")
        self.assertEqual(r["priority"],"audit_versioned_preprint_before_new_research")
        self.assertEqual(r["matches"][0]["role"],"reported_counterexample_targets_request")
        self.assertEqual(r["matches"][0]["references"][0]["version"],"Hexagon 2611.00751v1")
        self.assertEqual(r["novelty"],"not_assessed")
        self.assertFalse(r["proof_imported"])
        self.assertEqual(r,screen(direct))

    def test_old_result_is_scoped_and_monotonicity_is_explicit(self):
        a=screen(four_cycles("all"))
        self.assertEqual(roles(a)["hmy21-dyadic-actual-threshold"],"restricted_subfamily")
        for orders in ("dyadic_plane","power_four_successor"):
            z=screen(four_cycles(orders,excess=[2,None]))
            self.assertEqual(roles(z)["hhkk26-claimed-subsequence"],
                    "disjoint_order_family" if orders=="dyadic_plane" else "threshold_mismatch")
        b=screen(four_cycles("dyadic_plane",excess=[2,None]))
        self.assertEqual(roles(b)["hmy21-dyadic-actual-threshold"],"prior_result_covers_request")
        self.assertTrue(any("delete excess" in t for t in b["matches"][0]["reasons"]))
        c=screen(four_cycles("dyadic_plane",quantifier="all"))
        self.assertEqual(roles(c)["hmy21-dyadic-actual-threshold"],"restricted_subfamily")
        d=screen(four_cycles("all",conclusion="at_least_two"))
        self.assertEqual(roles(d)["hhkk26-claimed-subsequence"],"different_conclusion")

    def test_threshold_and_induced_semantics_not_interchangeable(self):
        u=screen(four_cycles("even_q_plane",baseline="polarity"))
        self.assertEqual(roles(u)["hmy21-polarity-baseline"],"prior_result_covers_request")
        self.assertEqual(roles(u)["hmy21-dyadic-actual-threshold"],"threshold_mismatch")
        v=screen(four_cycles("dyadic_plane",cycles="induced"))
        self.assertEqual(set(roles(v).values()),{"different_semantics"})

    def test_power_cycle_finite_reproduction_and_path_scope(self):
        g=screen(two_power(max_order=23))
        self.assertEqual(roles(g)["garcia26-finite-23"],"reported_same_conclusion")
        self.assertEqual(roles(screen(two_power(max_order=24)))["garcia26-finite-23"],"restricted_subfamily")
        self.assertEqual(roles(screen(two_power(forbidden_induced_path_order=8)))["hu-shen-p10"],"prior_result_covers_request")
        self.assertEqual(roles(screen(two_power(forbidden_induced_path_order=11)))["hu-shen-p10"],"restricted_subfamily")
        self.assertEqual(roles(screen(two_power()))["hu-shen-p10"],"restricted_subfamily")
        self.assertEqual(roles(screen(two_power(max_order=40)))["dd26-finite-40"],"reported_same_conclusion")
        self.assertEqual(roles(screen(two_power(max_order=41)))["dd26-finite-40"],"restricted_subfamily")
        self.assertEqual(roles(screen(two_power(forbidden_induced_path_order=17)))["uyar26-p17"],"reported_same_conclusion")
        self.assertEqual(roles(screen(two_power(forbidden_induced_path_order=18)))["uyar26-p17"],"restricted_subfamily")
        t=two_power(forbidden_induced_path_order=13)
        t["conclusion"]="four_or_eight"
        self.assertEqual(roles(screen(t))["hss25-p13"],"different_conclusion")
        self.assertEqual(roles(screen(t))["hss25-p12-four-eight"],"restricted_subfamily")
        self.assertEqual(roles(screen(two_power(max_diameter=3)))["uyar26-diameter-three"],"reported_same_conclusion")

    def test_map_hypotheses_and_distinct_constructions(self):
        q=dict(family="topological_map", conclusion="continuous",
               scope=dict(maps="binary_product",space="arbitrary",
                          premises=["f_continuous","g_continuous_at_point"]))
        self.assertEqual(screen(q)["matches"][0]["role"],"missing_hypotheses")
        q["scope"]["premises"][1]="g_homeomorphism"
        self.assertEqual(screen(q)["matches"][0]["role"],"prior_result_covers_request")
        q["conclusion"]="homeomorphism"
        self.assertEqual(screen(q)["matches"][0]["role"],"different_conclusion")
        q["scope"]["maps"]="composition"
        self.assertEqual(screen(q)["matches"][0]["role"],"different_semantics")

    def test_logic_and_input_boundary(self):
        q=dict(family="propositional_logic",conclusion="and_commutativity",
               scope=dict(calculus="intuitionistic",form="forward_implication"))
        self.assertEqual(screen(q)["matches"][0]["role"],"prior_result_covers_request")
        q["conclusion"]="excluded_middle"
        self.assertEqual(screen(q)["matches"][0]["role"],"different_conclusion")
        with self.assertRaises(ValueError):
            invoke("LITERATURE",dict(claim=q,goal=True))
        bad=four_cycles(excess=[True,1])
        with self.assertRaises(ValueError):
            screen(bad)

    def test_barnette_lemma_application_and_provenance(self):
        q=dict(family="rooted_forest",conclusion="one_root_per_component",
               scope=dict(setting="arbitrary_finite_orientation",acyclic=True,
                          outdegree="zero_roots_one_nonroots"))
        r=screen(q)
        self.assertEqual(r["matches"][0]["role"],"strategy_transfer_with_explicit_obligations")
        q["scope"]["acyclic"]=False
        self.assertEqual(screen(q)["matches"][0]["role"],"missing_hypotheses")
        x=root_balance(dict(vertices=6,edges=[[0,1],[1,2],[3,4]],roots=[2,4,5]))
        self.assertEqual(x["status"],"computed")
        self.assertEqual([i["roots"] for i in x["components"]],[[2],[4],[5]])
        self.assertIn("no NOUS individual-trace link",x["provenance"]["extraction"])
        self.assertEqual(root_balance(dict(vertices=3,edges=[[0,1],[1,2],[2,0]],roots=[]))["status"],"premises_not_satisfied")
        self.assertEqual(root_balance(dict(vertices=2,edges=[[0,1]],roots=[0]))["status"],"premises_not_satisfied")
        with self.assertRaises(ValueError):
            root_balance(dict(vertices=2,edges=[[0,1],[1,0]],roots=[]))

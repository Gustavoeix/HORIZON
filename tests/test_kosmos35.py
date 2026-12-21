from copy import deepcopy
from datetime import datetime, timedelta, timezone
from unittest import TestCase

from logos.kosmos35 import RECORDS, _match, _normalize, grant_monitor, invoke


def and_query(action="retrieve"):
    return dict(action=action,source_ids=["LeanAndComm"],
                request=dict(objects={"a":"Bool","b":"Bool"},context=[["and","a","b"]],
                             goal=["and","b","a"]))


def record_query(index):
    z=deepcopy(RECORDS[index])
    return dict(action="retrieve",request=z["mir"],source_ids=list(z["source_ids"]),
                semantic_ids=z["semantic_ids"])


class KosmosScope(TestCase):
    def test_exact_compatible_requires_every_premise(self):
        q=and_query()
        a=invoke(q)
        self.assertEqual(a["status"],"screened")
        accepted=a["results"][0]
        self.assertEqual(accepted["outcome"],"scope_compatible")
        self.assertFalse(accepted["locally_verified"])
        self.assertFalse(accepted["proof_imported"])
        self.assertEqual(accepted["premise_positions"],[0])
        q["request"]["context"]=[["and","b","a"]]
        r=invoke(q)["results"][0]
        self.assertEqual(r["outcome"],"missing_hypotheses")
        self.assertNotIn("scope_receipt",r)
        q["request"]["goal"]=["or","b","a"]
        self.assertFalse(invoke(q)["results"])

    def test_backtracks_parameters_not_in_conclusion_without_assuming_them(self):
        q=dict(action="retrieve",source_ids=["M432"],
               request=dict(objects={"a":"Z","b":"Z","n":"Z","e":"Z"},
                            goal=["eq","a",1],
                            context=[["le",1,"b"],["le",1,"n"],["le",0,"a"],
                                     ["le","a","n"],["eq",["add","a","e"],"n"],
                                     ["eq",["add",1,"e"],"n"]]))
        r=invoke(q)["results"][0]
        self.assertEqual(r["outcome"],"scope_compatible")
        self.assertEqual(r["premise_positions"],[1,2,3,4,5])
        q["request"]["context"][-1][-1]="b"
        self.assertEqual(invoke(q)["results"][0]["outcome"],"missing_hypotheses")

    def test_alpha_equivalence_but_not_bound_capture(self):
        s,_=_normalize(dict(objects={"v":"Bool"},goal=["forall","x","Bool",["eq","v","x"]]))
        good,_=_normalize(dict(objects={"free":"Bool"},goal=["forall","y","Bool",["eq","free","y"]]))
        bad,_=_normalize(dict(goal=["forall","y","Bool",["eq","y","y"]]))
        self.assertTrue(_match(s,good,{}))
        self.assertFalse(_match(s,bad,{}))

    def test_opaque_predicate_names_are_not_their_meanings(self):
        q=record_query(2)
        self.assertEqual(invoke(q)["results"][0]["outcome"],"scope_compatible")
        bad=deepcopy(q)
        bad["semantic_ids"]["symbol:above_ex"]="graph:fixed-polarity-baseline:v1"
        self.assertEqual(invoke(bad)["results"][0]["outcome"],"semantic_context_mismatch")
        bad=deepcopy(q)
        bad["request"]["domains"]={"Graph":["g"]}
        self.assertEqual(invoke(bad)["results"][0]["domain_conflicts"],["Graph"])
        bad=deepcopy(q)
        bad["source_ids"]=["HMY21"]
        self.assertFalse(invoke(bad)["results"])
        bad=deepcopy(q)
        bad["request"]["context"]=bad["request"]["context"][1:]
        self.assertEqual(invoke(bad)["results"][0]["outcome"],"missing_hypotheses")
        self.assertEqual(invoke(record_query(3))["results"][0]["outcome"],"scope_compatible")

    def test_scope_receipt_replays_exact_query_and_source_selection(self):
        q=and_query()
        r=invoke(q)["results"][0]["scope_receipt"]
        d=dict(q,action="recheck_scope",receipt=r)
        self.assertEqual(invoke(d)["status"],"scope_rechecked")
        mutated=deepcopy(d)
        mutated["receipt"]["premise_positions"]=[]
        self.assertEqual(invoke(mutated)["status"],"rejected")
        mutated=deepcopy(d)
        mutated["request"]["context"]=[]
        self.assertEqual(invoke(mutated)["status"],"rejected")
        mutated=dict(d,source_ids=["LeanAndComm","M432"])
        self.assertEqual(invoke(mutated)["status"],"rejected")
        with self.assertRaises(ValueError):
            invoke(dict(d,receipt=None))

    def test_novelty_never_asserted_from_empty_index(self):
        d=and_query(action="novelty_audit")
        known=invoke(d)
        self.assertEqual(known["finding"],"covering_prior_scope_in_reviewed_records")
        self.assertEqual(known["novelty"],"not_established")
        none=invoke(dict(d,source_ids=[]))
        self.assertEqual(none["finding"],"no_covering_record_in_authorized_selection")
        self.assertEqual(none["novelty"],"not_established")
        self.assertEqual(none["inspected_records"],0)

    def test_citation_graph_distinguishes_omission_and_depth(self):
        d=dict(action="citation_graph",roots=["Uyar26"],source_ids=["Uyar26","HSS25","HuShen"])
        closed=invoke(d)
        self.assertEqual({s["id"] for s in closed["sources"]},{"Uyar26","HSS25","HuShen"})
        self.assertEqual(len(closed["cited_edges"]),3)
        restricted=invoke(dict(d,source_ids=["Uyar26"]))
        self.assertEqual(len(restricted["sources"]),1)
        self.assertEqual(restricted["authorization_omissions"],2)
        self.assertEqual(invoke(dict(d,depth=0))["depth_omissions"],2)
        with self.assertRaises(PermissionError):
            invoke(dict(d,roots=["HMY21"]))

    def test_monitor_requires_trusted_exact_unexpired_grant_and_never_runs(self):
        d=and_query("monitor")
        now=datetime(2026,12,21,tzinfo=timezone.utc)
        self.assertEqual(invoke(d)["status"],"authorization_required")
        with self.assertRaises(ValueError):
            invoke(dict(d,approved=True))
        with self.assertRaises(PermissionError):
            grant_monitor(d,user_authorized=False,expiration=now+timedelta(days=1))
        fake=dict(scope="fake",source_ids=d["source_ids"],expiration_utc=now.isoformat())
        self.assertEqual(invoke(d,grant=fake,now=now)["status"],"authorization_required")
        real=grant_monitor(d,user_authorized=True,expiration=now+timedelta(days=1))
        plan=invoke(d,grant=real,now=now)
        self.assertEqual(plan["status"],"offline_plan")
        self.assertFalse(plan["network_access"])
        self.assertFalse(plan["scheduled"])
        self.assertEqual(invoke(d,grant=real,now=now+timedelta(days=1))["status"],"authorization_required")
        other=deepcopy(d)
        other["request"]["context"]=[]
        self.assertEqual(invoke(other,grant=real,now=now)["status"],"authorization_required")
        self.assertEqual(invoke(dict(d,source_ids=["LeanAndComm","M432"]),grant=real,now=now)["status"],"authorization_required")

import copy
import unittest
from unittest.mock import patch
from frontier.forge import macros55 as M


def sample(n=5, traces=False):
    p = {"kind":M.KIND, "hypotheses":["data"+str(i) for i in range(n)] + ["fixed"],
         "rules":[], "goals":["done"+str(i) for i in range(n)]}
    all_traces = []
    for i in range(n):
        s = str(i)
        rows = [(("data"+s, "fixed"), "local"+s), (("local"+s,), "bound"+s),
                (("bound"+s, "fixed"), "done"+s)]
        ids = []
        for k,(b,h) in enumerate(rows):
            rid = "rule"+s+"."+str(k); ids.append(rid)
            p["rules"].append({"id":rid, "premises":list(b), "conclusion":h, "cost":k+2})
        all_traces.append({"goal":"done"+s,"steps":ids})
    if traces:
        p["traces"] = all_traces
    return p


class AlphaMacroTest(unittest.TestCase):
    def test_automatic_mining_then_original_cost_replay(self):
        p = sample()
        d = M.discover(p)
        self.assertEqual(d["status"], "verified", d)
        c = d["certificate"]
        with patch.object(M, "discover", side_effect=AssertionError("verifier must not mine")):
            v = M.verify(p,c)
        self.assertTrue(v["accepted"], v)
        self.assertEqual(v["macro_calls"], 5)
        self.assertEqual(v["presentation_steps"], 5)
        self.assertEqual(v["one_time_definition_steps"], 3)
        self.assertEqual(v["net_presentation_steps_saved"], 7)
        self.assertEqual(v["primitive_steps_replayed"], 15)
        self.assertEqual(v["primitive_cost_replayed"], 45)
        self.assertIsNone(v["host_tokens"])
        self.assertGreater(v["macro_plus_tapes_json_bytes"], 0)

    def test_genuine_reuse_on_unseen_renamed_problem(self):
        p=sample(3)
        op=M.discover(p)["certificate"]["operator"]
        q = {"kind":M.KIND, "goal":"Z", "hypotheses":["input","guard"],
             "rules":[{"id":"newAlpha","premises":["guard","input"],"conclusion":"Y"},
                      {"id":"newBeta","premises":["Y"],"conclusion":"W"},
                      {"id":"newGamma","premises":["guard","W"],"conclusion":"Z"}]}
        binding=["input","guard","Y","W","Z"]
        v=M.instantiate(q,op,binding,["guard","input"])
        self.assertEqual(v["steps"],["newAlpha","newBeta","newGamma"])
        self.assertCountEqual(v["conditional_on"],["guard","input"])
        for facts in (["input"], ["input","guard","Y"]):
            self.assertFalse(M.instantiate(q,op,binding,facts)["accepted"])
        q["rules"].pop()
        self.assertFalse(M.instantiate(q,op,binding,["input","guard"])["accepted"])

    def test_ambiguous_rule_addresses_and_noninjective_renaming(self):
        p = sample(3)
        c = M.discover(p)["certificate"]; op = c["operator"]; b = c["tapes"][0][0]["apply"]
        dup = dict(p["rules"][0], id="duplicate", cost=400); p["rules"].append(dup)
        self.assertFalse(M.instantiate(p,op,b,p["hypotheses"])["accepted"])
        bad=b[:]; bad[1]=bad[0]
        self.assertFalse(M.instantiate(p,op,bad,p["hypotheses"])["accepted"])

    def test_tampering_and_scope(self):
        p=sample(3,True); c=M.discover(p)["certificate"]
        def rejected(change):
            f=copy.deepcopy(c); change(f); self.assertFalse(M.verify(p,f)["accepted"])
        rejected(lambda x:x["operator"].update(arguments=[0]))
        rejected(lambda x:x["operator"].update(result=True))
        rejected(lambda x:x["operator"]["steps"].pop())
        rejected(lambda x:x["tapes"][0][0]["apply"].reverse())
        rejected(lambda x:x.update(metrics={"net_savings":99999}))
        p["hypotheses"].remove("fixed")
        self.assertFalse(M.verify(p,c)["accepted"])
        self.assertEqual(M.discover(p)["status"],"open")

    def test_must_export_values_needed_later(self):
        p=sample(3,True)
        # Attach a consumer of each final value which also uses the first hidden node.
        for i,(g,t) in enumerate(zip(list(p["goals"]),p["traces"])):
            s=str(i); pp="end"+s; rid="tail"+s
            p["rules"].append({"id":rid,"premises":[g,"local"+s],"conclusion":pp})
            p["goals"][i] = t["goal"] = pp; t["steps"].append(rid)
        d=M.discover(p); self.assertEqual(d["status"],"verified",d)
        q=sample(3,True); old=M.discover(q)["certificate"]
        # An old macro hides local_i. Mutating the binding hash alone must not
        # let the unexported fact support the new tail.
        old["problem"]=M.digest(p)
        for i,t in enumerate(old["tapes"]):
            t.append("tail"+str(i))
        self.assertFalse(M.verify(p,old)["accepted"])

    def test_budget_and_unproved_and_padded_traces(self):
        p=sample(2,True)
        for cap in (0,1,4):
            r=M.discover(p,budget=cap)
            self.assertEqual(r["status"],"open"); self.assertLessEqual(r["work"],cap)
        cap=M.discover(p)["work"]
        self.assertEqual(M.discover(p,budget=cap)["status"],"verified")
        self.assertEqual(M.discover(p,budget=cap-1)["status"],"open")
        q=copy.deepcopy(p); q["traces"][0]["steps"].insert(0,"rule1.0")
        self.assertEqual(M.discover(q)["status"],"open")
        q=sample(2); q["rules"] = q["rules"][1:]
        self.assertEqual(M.discover(q)["status"],"open")
        # An isolated proof is not a reusable cross-instance motif.
        self.assertEqual(M.discover(sample(1))["status"],"open")

    def test_one_goal_two_branches_with_renamed_motifs_and_shared_premise(self):
        q=sample(2,True)
        a,b=q.pop("goals"); ta,tb=q.pop("traces")
        q.update(goal="joint",traces=[{"goal":"joint","steps":ta["steps"]+tb["steps"]+["assemble"]}])
        q["rules"].append({"id":"assemble","premises":[a,b],"conclusion":"joint"})
        v=M.discover(q)
        self.assertEqual(v["status"],"verified",v)
        self.assertEqual(v["metrics"]["primitive_steps_replayed"],7)
        self.assertEqual(v["metrics"]["presentation_steps"],3)
        self.assertEqual(v["metrics"]["net_presentation_steps_saved"],1)

    def test_automatic_backward_binding_without_target_witness(self):
        source=sample(3); op=M.discover(source)["certificate"]["operator"]
        target={"kind":M.APPLY_KIND, "hypotheses":["h","x"], "goal":"z", "operator":op,
                "rules":[{"id":"dead","premises":["not","known"],"conclusion":"z"},
                         {"id":"1","premises":["h","x"],"conclusion":"y"},
                         {"id":"2","premises":["y"],"conclusion":"r"},
                         {"id":"3","premises":["h","r"],"conclusion":"z"}]}
        result=M.discover(target)
        self.assertEqual(result["status"],"verified",result)
        self.assertEqual(result["steps"],["1","2","3"])
        cert=result["certificate"]
        self.assertTrue(M.verify(target,cert)["accepted"])
        t=copy.deepcopy(target); t["rules"].pop(2)
        self.assertEqual(M.discover(t)["status"],"open")
        t=copy.deepcopy(target); t["hypotheses"].pop()
        self.assertEqual(M.discover(t)["status"],"open")
        c=copy.deepcopy(cert); c["binding"][0]=c["binding"][1]
        self.assertFalse(M.verify(target,c)["accepted"])
        need=result["work"]
        self.assertEqual(M.discover(target,budget=need)["status"],"verified")
        self.assertEqual(M.discover(target,budget=need-1)["status"],"open")

    def test_guarded_backward_transfer_rejects_wrong_operator_or_ambiguous_ground_rule(self):
        source=sample(3); op=M.discover(source)["certificate"]["operator"]
        target={"kind":M.APPLY_KIND,"operator":op,"hypotheses":source["hypotheses"],
                "rules":source["rules"],"goal":"done0"}
        cert=M.discover(target)["certificate"]
        target["operator"]=dict(op, arguments=[])
        self.assertFalse(M.verify(target,cert)["accepted"])
        target["operator"]=op
        target["rules"].append(dict(source["rules"][0], id="costly",cost=124))
        self.assertEqual(M.discover(target)["status"],"open")

"""Long-horizon proof DAG and scheduler regression controls."""
import copy
import json
import unittest

from logos.deep_search import run,verify
from logos.morphe import read

def shared():
    return dict(objects={a:"Bool" for a in "pqr"},context=list("pqr"),
                goal=["and",["and","p","q"],["and","q","r"]])

class DeepSearch35(unittest.TestCase):
    def test_shared_sublemmas_are_compiled_once(self):
        d=shared(); s=read(d)
        r=run(s,d,200)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(len(r["certificate"]["steps"]),6)
        self.assertGreaterEqual(r["metrics"]["shared_hits"],1)
        self.assertTrue(verify(s,json.loads(json.dumps(r["certificate"]))))
        counts={}
        for row in r["certificate"]["steps"]:
            for h in row["requires"]: counts[h]=counts.get(h,0)+1
        self.assertIn(2,counts.values())

    def test_adaptive_backtracks_and_orders_legal_choices(self):
        d=dict(objects={a:"Bool" for a in "pq"},context=["q"],goal=["or","p","q"])
        s=read(d)
        slow=run(s,dict(d,deep_policy="chronological"),30)
        smart=run(s,d,30)
        self.assertTrue(verify(s,slow["certificate"]))
        self.assertTrue(verify(s,smart["certificate"]))
        self.assertLess(smart["spent"],slow["spent"])
        self.assertGreater(slow["metrics"]["backtracks"],0)
        open_problem=read(dict(d,goal="p"))
        failed=run(open_problem,d,10)
        self.assertEqual(failed["status"],"open")
        self.assertNotIn("certificate",failed)

    def test_resume_and_malformed_dependency_artifacts(self):
        d=shared();s=read(d)
        r=run(s,d,1)
        self.assertEqual(r["status"],"suspended")
        other=read(dict(d,goal="p"))
        with self.assertRaisesRegex(ValueError,"cursor"):
            run(other,d,80,r["cursor"])
        resumed=run(s,d,80,json.loads(json.dumps(r["cursor"])))
        c=resumed["certificate"]
        self.assertTrue(verify(s,c))
        for mutate in (
            lambda v:v["steps"].pop(0),
            lambda v:v["steps"][-1]["requires"].append(v["root"]),
            lambda v:v["steps"][0].update(rule=["horn",[]]),
        ):
            wrong=copy.deepcopy(json.loads(json.dumps(c)))
            mutate(wrong)
            self.assertFalse(verify(s,wrong))

    def test_bidirectional_horn_is_replayed_without_search(self):
        d=dict(objects={f"p{i}":"Bool" for i in range(11)},
               context=["p0"]+[["implies",f"p{i}",f"p{i+1}"] for i in range(10)],
               goal="p10",deep_bidirectional=True)
        s=read(d)
        r=run(s,d,30)
        self.assertTrue(verify(s,r["certificate"]))
        self.assertEqual(r["certificate"]["steps"][-1]["rule"][0],"horn")
        self.assertGreaterEqual(r["metrics"]["horn_work"],1)
        self.assertLessEqual(r["spent"],30)

    def test_long_overlapping_dependency_chain_and_public_api(self):
        from frontier.harness import invoke
        names=[f"q{i}" for i in range(33)]
        d=dict(objects={a:"Bool" for a in names},context=names[:2]+[
            ["implies",["and",names[i-2],names[i-1]],names[i]]
            for i in range(2,33)],goal=names[-1])
        r=invoke("FRONTIER DEEP SEARCH",dict(problem=d,budget=20))
        self.assertEqual(r["status"],"suspended")
        resumed=invoke("FRONTIER DEEP SEARCH",dict(problem=d,budget=60,
                       cursor=json.loads(json.dumps(r["cursor"]))))
        self.assertEqual(resumed["status"],"proved")
        self.assertEqual(len(resumed["certificate"]["steps"]),64)
        self.assertEqual(resumed["metrics"]["shared_hits"],30)
        self.assertEqual(r["spent"]+resumed["spent"],64)
        verified=invoke("FRONTIER DEEP VERIFY",dict(problem=d,
                        certificate=resumed["certificate"]))
        self.assertEqual(verified["status"],"proved")

    def test_cyclic_dependencies_remain_open(self):
        d=dict(objects={a:"Bool" for a in "pq"},
               context=[["implies","p","q"],["implies","q","p"]],goal="p")
        result=run(read(d),d,30)
        self.assertEqual(result["status"],"open")
        self.assertNotIn("certificate",result)

    def test_nested_induction_with_exact_scope(self):
        d=dict(signature={"P":["N","Bool"]},objects={"q":"Bool"},
               context=["q",["P",["nat",0]],
                        ["forall","i","N",["implies",["P","i"],["P",["add","i",["nat",1]]]]]],
               goal=["and","q",["implies","q",["forall","n","N",["P","n"]]]])
        s=read(d)
        r=run(s,d,300)
        self.assertEqual(r["status"],"proved",r.get("reason"))
        self.assertTrue(verify(s,r["certificate"]))
        self.assertIn("induction",[row["rule"][0] for row in r["certificate"]["steps"]])
        self.assertFalse(verify(read(dict(d,context=d["context"][:-1])),r["certificate"]))

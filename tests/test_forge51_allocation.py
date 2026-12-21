"""Resource accounting, portable cache, polarity, ambient hypotheses and search."""
import copy
import json
import unittest
from pathlib import Path
from frontier.forge.allocation51 import run
from frontier.forge.ir import digest

EX=Path(__file__).resolve().parents[1]/"examples"
def sample(name):
    return json.loads((EX/("forge51_"+name+".json")).read_text())["forge"]

def job(name,p): return {"id":name,"packet":p}
class Allocation(unittest.TestCase):
    def test_aliases_are_not_extra_distinct_successes(self):
        p=sample("nested_termination"); jobs=[job(str(i),p) for i in range(6)]
        r=run({"jobs":jobs,"budget":200});m=r["metrics"]
        self.assertEqual((m["distinct_contracts"],m["search_calls"]),(1,1))
        self.assertLess(m["packed_catalog_bytes"],m["flat_job_bytes"])
        self.assertTrue(all(x["status"]=="verified" for x in r["results"].values()))
        self.assertIsNone(m["host_tokens"])
        b=run({"jobs":jobs,"budget":200,"reuse":False});self.assertEqual(b["metrics"]["search_calls"],6)
        self.assertGreater(b["metrics"]["logical_charged"],m["logical_charged"])
        saved=run({"resume":r["checkpoint"],"budget":1})
        self.assertEqual(saved["results"],r["results"]); self.assertEqual(saved["metrics"]["search_calls"],0)
        self.assertEqual(saved["metrics"]["boundary_replays"],1)
    def test_checkpoint_is_not_a_theorem(self):
        p=sample("nested_termination"); q=run({"jobs":[job("x",p)],"budget":40})["checkpoint"]
        k=next(iter(q["certificates"]));q["certificates"][k]={"kind":"proven","accepted":True}
        r=run({"resume":q,"budget":1})
        self.assertEqual(r["results"]["x"]["status"],"open");self.assertEqual(r["metrics"]["rejected_receipts"],1)
        self.assertFalse(r["checkpoint"]["certificates"])
    def test_ambient_change_is_cache_miss_and_replays_reject_change(self):
        p={"objects":{"A":{"type":"finite_set"},"B":{"type":"finite_set"}},"relations":[],
           "assumptions":[{"type":"subset","on":"A","other":"B"}],"target":{"type":"subset","on":"A","other":"B"}}
        r=run({"jobs":[job("x",p)],"budget":50}); self.assertEqual(r["status"],"completed")
        changed=dict(p,assumptions=[]);q=r["checkpoint"]
        q["certificates"][digest(changed)]=q["certificates"][digest(p)]
        s=run({"resume":q,"jobs":[job("x",changed)],"budget":1})
        self.assertEqual(s["results"]["x"]["status"],"open");self.assertEqual(s["metrics"]["rejected_receipts"],1)
    def test_refutation_keeps_its_polarity(self):
        p=sample("erdos60_polynomial");p["target"]["value"]="1"
        r=run({"jobs":[job("x",p)],"budget":64})
        self.assertEqual(r["results"]["x"]["status"],"refuted")
        self.assertEqual(run({"resume":r["checkpoint"],"budget":1})["results"]["x"]["status"],"refuted")
    def test_budget_recomputed_and_input_ordered(self):
        rows=[job(n,sample(n)) for n in ("incidence_walk","nested_termination","contextual_rewrite","erdos60_polynomial")]
        for b in [1,8,24,48,128]:
            for p in ("adaptive","fifo"):
                out=run({"jobs":rows,"policy":p,"quantum":4,"budget":b})
                m=out["metrics"]
                self.assertEqual(m["logical_charged"],m["search_calls"]+m["provider_work"])
                self.assertLessEqual(m["logical_charged"],b)
                self.assertTrue(all(t["used"]<=t["grant"] for t in out["trace"]))
                self.assertEqual(list(out["results"]),[x["id"] for x in rows])
    def test_partial_bound_never_becomes_completed(self):
        # The polynomial degree witness bounds, but need not count, this image.
        p={"kind":"restricted_linear_image","domains":[[0,2,5]],"weights":[1],"avoid":[]}
        r=run({"jobs":[job("x",p)],"budget":4})
        self.assertEqual(r["results"]["x"]["status"],"partial")
        self.assertEqual(run({"resume":r["checkpoint"],"budget":1})["results"]["x"]["status"],"partial")
    def test_inconsistent_premises_not_counted_as_proof(self):
        p={"kind":"research_hypergraph","facts":["A"],"atoms":["A","B","D"],"goal":"D",
           "edges":[{"relation":"implies","premises":["A"],"conclusion":"B"},{"relation":"incompatible","premises":["A","B"]}]}
        r=run({"jobs":[job("x",p)],"budget":50})
        self.assertEqual(r["results"]["x"]["status"],"inconsistent_premises")
        self.assertEqual(r["status"],"open")
        self.assertEqual(run({"resume":r["checkpoint"],"budget":1})["results"]["x"]["status"],"inconsistent_premises")
    def test_invalid_context_or_resource_rejected(self):
        rows=[job("x",sample("incidence_walk"))]
        q=run({"jobs":rows,"budget":2})["checkpoint"];q["catalog_key"]="modified"
        for request in ({"resume":q},{"jobs":rows,"budget":True},{"jobs":rows+rows},{"jobs":rows,"input_bytes_limit":128},{"jobs":rows,"backend":"shell"}):
            with self.assertRaises(ValueError):run(request)
    def test_mutating_report_does_not_modify_source(self):
        rows=[job("x",sample("nested_termination"))]; original=copy.deepcopy(rows)
        r=run({"jobs":rows,"budget":30}); r["checkpoint"]["catalog"].clear()
        self.assertEqual(original,rows)

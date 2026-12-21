import copy
import unittest
class SemanticPaideia(unittest.TestCase):
    def test_bounded_train_and_family_disjoint_comparison(self):
        from benchmarks.semantic_paideia import report,cases
        from logos.semantic_paideia import compare,train,route
        r=report()
        self.assertEqual(r["sizes"],{"base":21,"support":14,"holdout":28})
        self.assertNotEqual(r["baseline_checkpoint"],r["warm_checkpoint"])
        self.assertEqual(r["origins"]["base"],{"synthetic_exact":21})
        rows=list(cases("base",[4]))
        m=train(rows)
        x={k:rows[0][k] for k in ("domain","goal","structure","tags","instance")}
        self.assertEqual(route(m,x)["status"],"advisory")
        with self.assertRaisesRegex(ValueError,"leakage"):
            compare(rows,list(cases("base",[5])),list(cases("hold",[9])))

    def test_reject_alternate_name_for_same_typed_graph(self):
        from benchmarks.semantic_paideia import cases
        from logos.semantic_paideia import compare
        a=list(cases("base",[4]))
        b=list(cases("supp",[7]))
        c=copy.deepcopy(a)
        for r in c:
            r["id"]="held-"+r["id"]
            r["family"]="held-"+r["family"]
            n=r["instance"]["n"]
            r["instance"]["edges"]=[[n-1-x,n-1-y] for x,y in r["instance"]["edges"]]
            if "left" in r["instance"]:
                r["instance"]["left"]=[n-1-x for x in r["instance"]["left"]]
            for field,s in r["evidence"].items():
                if field=="colors":
                    r["evidence"][field]=s[::-1]
                elif field in ("matching","tree"):
                    r["evidence"][field]=[[n-1-x,n-1-y] for x,y in s]
                else:
                    r["evidence"][field]=[n-1-x for x in s]
        with self.assertRaisesRegex(ValueError,"leakage"):
            compare(a,b,c)

    def test_reject_malformed_witness_and_false_historical_provenance(self):
        from benchmarks.semantic_paideia import cases
        from logos.semantic_paideia import audit
        a=list(cases("base",[4]))
        v=copy.deepcopy(a[0]);v["evidence"]={"order":[3,2,1,0]}
        with self.assertRaisesRegex(ValueError,"certificate"):
            audit([v])
        v=copy.deepcopy(a[0]);v["provenance"]["origin"]="historical_reviewed"
        with self.assertRaisesRegex(ValueError,"pinned"):
            audit([v])
        v=copy.deepcopy(a[0]);v["domain"]="unreviewed"
        with self.assertRaisesRegex(ValueError,"domain"):
            audit([v])

    def test_reviewed_source_manifest_is_pinned_not_trace_ingestion(self):
        from frontier.harness import invoke
        from logos.semantic_paideia import audit,_labels
        rows=list(_labels().values())
        self.assertEqual(len(rows),2)
        status=invoke("FRONTIER SEMANTIC STATUS",{})
        self.assertEqual((status["reviewed_source"],status["reviewed_historical"]),(2,0))
        model=invoke("FRONTIER SEMANTIC TRAIN",{"records":rows})
        self.assertEqual(model["origins"],{"source_reviewed":2})
        v=copy.deepcopy(rows[0]);v["evidence"]["observation"]="not audited"
        with self.assertRaisesRegex(ValueError,"pinned"):
            audit([v])

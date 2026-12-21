from tempfile import TemporaryDirectory
from unittest import TestCase
from frontier.harness import invoke


class CompletedRoutes(TestCase):
    def test_integrated_discover_and_verify(self):
        spec={"alphabet":["a","b"],"components":[{"initial":0,"transitions":[[1,0],[1,1]],"accepting":[1]}],"accept":0}
        row={"automata_spec":spec}
        r=invoke("DISCOVER",row)
        self.assertEqual(r["status"],"proved")
        self.assertTrue(invoke("VERIFY",dict(row,certificate=r["certificate"]))["valid"])
        self.assertTrue(invoke("RECOGNIZE",dict(row,certificate=r["certificate"],word=["b","a"]))["accepted"])
        with self.assertRaises(ValueError):
            invoke("DISCOVER",dict(row,goal=True))
        with self.assertRaises(ValueError):
            invoke("VERIFY",row)

    def test_candidate_policy_needs_proof(self):
        with TemporaryDirectory() as root:
            a=invoke("LEARN ROUTE",dict(goal=True,policy={},operators=["search"],apply=True),root)
            self.assertEqual(a["status"],"proved")
            b=invoke("LEARN ROUTE",dict(goal=False,policy={},operators=["search"],apply=True),root)
            self.assertEqual(b["status"],"open")
            self.assertNotIn("certificate",b)

    def test_all_offline_learning_methods_are_callable(self):
        import importlib.util
        if not importlib.util.find_spec("torch"):
            self.skipTest("optional CPU PyTorch unavailable")
        from benchmarks.graph_advanced_learning import corpus
        triplets,_,s1,s2,s3,queries=corpus()
        i=invoke("LEARN METHODS",dict(method="contrastive",triplets=triplets,epochs=1))
        self.assertEqual(i["status"],"trained")
        j=invoke("LEARN METHODS",dict(method="meta",seed_policy=i["policy"],
                                       episodes=[s1,s2],epochs=1))
        k=invoke("LEARN METHODS",dict(method="adapt",seed_policy=j["policy"],
                                       support=s3,epochs=1))
        m=invoke("LEARN METHODS",dict(method="distill",teacher=k["policy"],
                                       rows=s3+s2,teacher_support=s1,epochs=1))
        self.assertEqual(m["policy"]["schema"],"logos-student-v1")
        with TemporaryDirectory() as root:
            a=invoke("LEARN ROUTE",dict(queries[0],policy=m["policy"],apply=True,
                                        operators=["deduce","finite"],budget=24),root)
            self.assertIn(a["status"],("proved","refuted"))
            self.assertIn("certificate",a)
        with self.assertRaises(PermissionError):
            invoke("LEARN METHODS",dict(method="adapt",support=s3,evaluation=True))

    def test_certificate_and_routing_scope_guards(self):
        structure={"carriers":{"P":["a"]},"orders":{"order":{"sort":"P","pairs":[["a","a"]]}},
                   "query":{"kind":"partial_order","order":"order"}}
        with self.assertRaises(ValueError):
            invoke("VERIFY",{"structure_spec":structure,"certificate":None})
        with self.assertRaises(ValueError):
            invoke("DISCOVER",{"structure_spec":structure,"certificate":{}})
        with TemporaryDirectory() as root:
            original=invoke("INIT",{},root)
            with self.assertRaises(ValueError):
                invoke("LEARN ROUTE",dict(goal=True,structure_spec=structure,policy={},apply=True),root)
            r=invoke("LEARN ROUTE",dict(goal=True,policy={},operators=["search"],apply=True),root)
            self.assertTrue(r["isolated"])
            self.assertEqual(invoke("STATUS",{},root),original)

    def test_external_and_formal_claims_cannot_ignore_other_goals(self):
        with self.assertRaises(ValueError):
            invoke("PRAXIS",dict(backend="sympy",operation="polynomial_gcd",
                                 a=[1,1],b=[1,1],goal=False))
        with self.assertRaises(ValueError):
            invoke("FORMAL",dict(goal=True,graph={"vertices":3,"edges":[]}))

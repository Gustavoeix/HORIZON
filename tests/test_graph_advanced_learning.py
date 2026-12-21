import copy
import importlib.util
import unittest

from benchmarks.graph_advanced_learning import corpus, report
from logos.graph_learning import adapt,contrastive,meta_init,distill,student_scores,verify_twins
from logos.graph_policy import KEY
from logos.morphe import key


class AdvancedGraph(unittest.TestCase):
    def test_equivalence_not_merely_expected_label(self):
        extras,_,_,_,_,_=corpus()
        a,a1,n=verify_twins(extras[0])
        self.assertIsNotNone(a)
        self.assertNotEqual(a1,n)
        wrong=copy.deepcopy(extras[0])
        wrong[2]=wrong[1]
        with self.assertRaisesRegex(ValueError,"negative"):
            verify_twins(wrong)
        # Two distinct countermodels still have the same status; a shared
        # status alone is not sufficient to form a positive semantic pair.
        x=dict(objects={"p":"Bool","q":"Bool"},goal="p")
        y=dict(objects={"p":"Bool","q":"Bool"},goal="q")
        z=dict(objects={"p":"Bool","q":"Bool"},goal=True)
        with self.assertRaisesRegex(ValueError,"equivalent"):
            verify_twins([x,y,z])

    def test_reserved_case_settings_rejected(self):
        from logos.graph_learning import feedback
        for field in ("evaluation","certificate","command","agents","_library","_search_policy"):
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"typed learning case"):
                feedback([(dict(goal=True,**{field:True}),"deduce")],16)


@unittest.skipUnless(importlib.util.find_spec("torch"),"optional CPU PyTorch unavailable")
class TensorTraining(unittest.TestCase):
    def test_actual_end_to_end_training_and_frozen_query(self):
        r=report()
        self.assertTrue(all(r["changed_parameters"].values()))
        self.assertLess(r["contrastive"]["loss_after"],r["contrastive"]["loss_before"])
        self.assertLess(r["distillation"]["loss_after"],r["distillation"]["loss_before"])
        self.assertTrue(r["policy_immutable_during_queries"])
        self.assertEqual(set(r["verified_queries"]),
                         {"meta_initialization","adapted_support_only","student"})
        self.assertTrue(all(v["verified"] <= 6 for v in r["verified_queries"].values()))

    def test_meta_clones_and_distilled_student(self):
        extras,_,s1,s2,s3,queries=corpus()
        seed,stats=contrastive({},extras,epochs=2)
        meta=meta_init(seed,[s1,s2],inner=2)
        before=key(meta)
        a=adapt(meta,s3,epochs=2)
        self.assertEqual(key(a),key(adapt(meta,s3,epochs=2)))
        self.assertNotEqual(key(a),before)
        self.assertEqual(key(meta),before)
        self.assertNotEqual(seed[KEY]["emb"],a[KEY]["emb"])
        student,stats=distill(a,s3+s2,s1,epochs=4)
        self.assertEqual(set(student["heads"]),{"deduce","finite"})
        self.assertTrue(all(len(row)==10 for row in student["heads"].values()))
        self.assertTrue(any(w>0 for w in stats["teacher_mix"]))
        self.assertGreater(max(stats["teacher_mix"]),min(stats["teacher_mix"]))
        self.assertTrue(all(0<p<1 for p in student_scores(student,queries[0],16).values()))

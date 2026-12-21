import unittest
from frontier.kriterion import freeze, local


class BenchmarkIntegrity(unittest.TestCase):
    def test_relabeling_reordering_and_duplicate_premises_do_not_create_new_cases(self):
        case = dict(family="basic", goal="p", objects={"p":"Bool", "q":"Bool"}, context=["p","q"])
        d = dict(case, family="different", context=["q","q","p"], budget=2, notes="new label")
        with self.assertRaises(ValueError):
            freeze([case,d], [])
        self.assertIsInstance(freeze([case,dict(d, goal="q")], []),str)

    def test_variants_cannot_change_the_question_or_learn(self):
        case = dict(family="basic", goal=True)
        for arm in (dict(goal=False), dict(mode="LEARNING"), dict(certificate={"status":"proved"})):
            with self.assertRaises(ValueError):
                list(local([case],[],{"bad":arm}))
        rows = list(local([case],[],{"baseline":dict(unlearned=True,operators=["deduce"])}))
        self.assertEqual(rows[0][2]["status"], "proved")

import unittest
from logos.guard_synthesis import guarded_fit
from logos.aporia import evaluate


class GuardSynthesis(unittest.TestCase):
    def test_abs_without_templates(self):
        ex = [[i,abs(i)] for i in range(-3,4)]
        cert = guarded_fit(ex[::-1] + ex, 256)
        self.assertEqual(cert["pieces"],2)
        self.assertEqual(cert["scope"],"sample_fit_only")
        for x,y in ex:
            self.assertEqual(evaluate(cert["program"],{"x":x},{}),y)
        # Another target agrees on every example: a fit cannot distinguish them.
        self.assertNotEqual(evaluate(cert["program"],{"x":100},{}),101)

    def test_adaptive_segments_and_budget(self):
        data = [[i, i if i<0 else 5 if i<4 else 2*i+1] for i in range(-4,9)]
        out = guarded_fit(data, 256)
        self.assertEqual(out["pieces"],3)
        self.assertNotIn("program",guarded_fit(data,256,max_pieces=2))
        self.assertNotIn("program",guarded_fit(data,1))
        self.assertEqual(guarded_fit(data,1)["spent"],1)
        for x,y in data:
            self.assertEqual(evaluate(out["program"],{"x":x},{}),y)

    def test_no_memorized_singletons(self):
        self.assertNotIn("program", guarded_fit([[0,0],[0,1]],16))
        self.assertNotIn("program", guarded_fit([[0,0]],16))
        self.assertNotIn("program", guarded_fit([[0,0],[2,1]],16))
        with self.assertRaises(ValueError):
            guarded_fit([[True,0],[2,1]],16)

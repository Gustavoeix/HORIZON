"""Independent differential controls for the exact fast path and replay budgets."""
import unittest
from fractions import Fraction as F
from random import Random
from unittest.mock import patch
from frontier.forge import invent52 as m


def reference_dot(a,b):
    return m.bound(sum((m.bound(x*y) for x,y in zip(a,b)), F(0)))


class ExactKernelTests(unittest.TestCase):
    def test_random_signs_integral_fractional_and_empty(self):
        rng=Random(31871)
        for length in range(25):
            for _ in range(6):
                a,b=([F(rng.randrange(-12,13),rng.randrange(1,8)) for i in range(length)] for j in range(2))
                self.assertEqual(m.dot(a,b),reference_dot(a,b))
                self.assertIs(type(m.dot(a,b)), F)

    def test_width_checked_on_products_and_final_sum_not_partial_sums(self):
        high=F(2**(m.MAX_BITS-1))
        for a,b in (([high,high,-high],[1,1,1]),([high,-high,F(1,3)],[1,1,1]),
                    ([F(3,2),F(2,3)],[F(2,3),F(3,2)]),([high],[0])):
            self.assertEqual(m.dot(a,b),reference_dot(a,b))
        for a,b in (([high,-high],[2,2]),([high,high],[1,1]),
                    ([F(1,high.numerator)]*2,[F(1,high.numerator),-F(1,high.numerator)])):
            for f in (m.dot,reference_dot):
                with self.assertRaisesRegex(ValueError,"width"): f(a,b)

    def test_shared_paths_do_not_free_logical_budget_or_change_action_order(self):
        A={"u":((1,1),(0,1)),"v":((1,0),(1,1))}
        paths=[("u","v"),("u","u"),("u","v","u"),("u","v")]
        direct=m.Meter(36);x=(F(0),F(1))
        expected=[m._path(A,x,w,direct,3) for w in paths]
        meter=m.Meter(36);trie=m._ReplayPaths(A,x,meter)
        with patch.object(m,"mv",wraps=m.mv) as calls:
            self.assertEqual([trie.read(w,3) for w in paths],expected)
            self.assertEqual(calls.call_count,4)
        self.assertEqual(meter.work,direct.work)
        with self.assertRaisesRegex(ValueError,"budget"):trie.read(("u",),3)
        with self.assertRaisesRegex(ValueError,"unknown action"):trie.read((object(),),3)

    def test_prefix_cache_is_scoped_to_source_and_seed(self):
        A={"u":((1,1),(0,1))}
        p=m._ReplayPaths(A,(1,0),m.Meter(4))
        q=m._ReplayPaths(A,(0,1),m.Meter(4))
        self.assertNotEqual(p.read(["u"],1),q.read(["u"],1))


if __name__=="__main__":unittest.main()

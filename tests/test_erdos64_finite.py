"""Exact local controls, not a claim about the open asymptotic problem."""
import importlib.util
from pathlib import Path
from unittest import TestCase
p=Path(__file__).resolve().parents[1]/"benchmarks"/"erdos64_finite.py"
sp=importlib.util.spec_from_file_location("erdos64_controls",p)
core=importlib.util.module_from_spec(sp);sp.loader.exec_module(core)

class FiniteErdos64(TestCase):
    def test_independent_order_eight_count(self):
        a=core.by_paths(8); b=core.by_codegrees(8)
        self.assertEqual((a["c4_free"],a["c4_c8_free"]),(0,0))
        self.assertEqual((b["c4_free"],b["c4_c8_free"]),(0,0))

    def test_petersen_exact_witness_and_wrong_length(self):
        A,_=core.petersen()
        c=core.cyclic_order(A,8)
        self.assertTrue(core.check_witness(A,c,8))
        self.assertFalse(core.check_witness(A,[*c[:-1],c[0]],8))
        self.assertFalse(core.check_witness(A,c,4))
        self.assertFalse(core.has_cycle_path(A,4))
        self.assertTrue(core.has_cycle_path(A,8))


"""Independent mathematical oracles for novel MRA contracts; no constructor import."""
import unittest
from benchmarks.adaptive56_independent import packets, columns, horns, models, eval_program


class FrozenOracles(unittest.TestCase):
    def test_palette_membership_and_shortcut(self):
        ps=packets()
        nodes=[{"var":0}]
        for i in range(3): nodes.append({"op":"step","args":[i]})
        nodes.append({"op":"read","args":[3]})
        self.assertEqual(eval_program(ps["op+"],dict(nodes=nodes,root=4)),ps["op+"]["target"])
        self.assertTrue(columns(ps["op+"])["realizable"])
        self.assertFalse(columns(ps["op-"])["realizable"])

    def test_equational_law_is_essential(self):
        good,bad=models(True),models(False)
        self.assertEqual((good["models_checked"],good["admissible"],good["failing_assignments"]),(256,8,0))
        self.assertEqual(bad["failing_assignments"],24)
        self.assertNotEqual(bad["first_countermodel"]["left"],bad["first_countermodel"]["right"])

    def test_cut_and_repair_families_differ(self):
        g=horns(packets()["gaps"])
        self.assertEqual(g["evaluated"],32)
        self.assertEqual(g["repairs"],[["map","parity"],["balance","closure","map"]])
        self.assertEqual(g["cuts"],[["map"],["balance","parity"],["closure","parity"]])


if __name__=="__main__": unittest.main()

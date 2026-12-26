"""The public check must fail closed without modifying the manifest."""
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from frontier.praxis import ROOT, integrity
from horizon.harness import invoke


class SourceIntegrity(unittest.TestCase):
    def test_checked_checkout(self):
        self.assertEqual(invoke("HORIZON CHECK")["sources"], len(integrity()))

    def test_digest_scope(self):
        expected = integrity()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in expected:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            self.assertEqual(integrity(root), expected)
            target = root / "horizon/prism/structural.py"
            target.write_bytes(target.read_bytes() + b"\n")
            self.assertNotEqual(integrity(root), expected)
            target.rename(target.with_name("unreviewed.py"))
            changed = integrity(root)
            self.assertIn("horizon/prism/structural.py", expected.keys() - changed.keys())
            self.assertIn("horizon/prism/unreviewed.py", changed.keys() - expected.keys())

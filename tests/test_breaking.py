import subprocess
import tempfile
import unittest
from pathlib import Path

from devpro import breaking, risk


class BreakingTest(unittest.TestCase):
    def test_python_changes(self):
        before = "from os import path\ndef a(x): pass\ndef b(x, y=1): pass\ndef c(x): pass\ndef _d(): pass\nclass K:\n    def m(self, v): pass\n"
        after = "def b(x, y=1, z=2): pass\ndef c(x, y): pass\nclass K:\n    def m(self, w): pass\n"
        self.assertEqual(list(breaking.python_changes(before, after)),
                         ["a foi removido", "c passou a exigir y", "K.m mudou o nome ou a ordem dos parâmetros"])

    def test_compatible_changes_are_quiet(self):
        before = "def a(x, y): pass\ndef moved(): pass\n"
        after = "from other import moved\ndef a(x, y=2, *, z=3): pass\n"
        self.assertEqual(list(breaking.python_changes(before, after)), [])

    def test_javascript_exports(self):
        before = "export function a(x, y) {}\nexport const b = 1;\nmodule.exports.c = f;\n"
        after = "export function a(x) {}\nmodule.exports.c = f;\n"
        self.assertEqual(list(breaking.js_changes(before, after)),
                         ["a passou a receber menos parâmetros", "b deixou de ser exportado"])

    def test_reaches_the_risk_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)

            def git(*args):
                subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                               check=True, capture_output=True)

            git("init", "-q")
            (root / "lib.py").write_text("def a(): pass\n", encoding="utf-8")
            (root / "gone.py").write_text("def b(): pass\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "x")
            (root / "lib.py").write_text("x = 1\n", encoding="utf-8")
            (root / "gone.py").unlink()
            level, reasons, _ = risk.assess(root)
            self.assertEqual(level, "médio")
            self.assertIn("gone.py: b foi removido; lib.py: a foi removido", " ".join(reasons))


if __name__ == "__main__":
    unittest.main()

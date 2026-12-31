import tempfile
import unittest
from pathlib import Path

from devpro import big

BLOCK = "".join(f"value_{i} = compute({i})\n" for i in range(14))


class BigTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_large_file_and_copy(self):
        self.write("a.py", BLOCK)
        self.write("b.py", "x = 1\n\n# note\n" + BLOCK)
        self.write("long.py", "".join(f"n{i} = {i}\n" for i in range(501)))
        problems = [f[3] for f in big.check(self.root)[0]]
        self.assertEqual(problems, ["Arquivo grande: 501 linhas", "14 linhas iguais às de a.py:1"])

    def test_copy_inside_one_file_and_backups_left_out(self):
        self.write("a.py", BLOCK + "def f():\n    pass_value = 1\n" + BLOCK)
        self.write("_backup/a.py", BLOCK)
        self.write("libs/x-1.0.dist-info/METADATA", "x")
        self.write("libs/x/y.py", BLOCK)
        findings, read, _ = big.check(self.root)
        self.assertEqual((read, len(findings)), (1, 1))


if __name__ == "__main__":
    unittest.main()
